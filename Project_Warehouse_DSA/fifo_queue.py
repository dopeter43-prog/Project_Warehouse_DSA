from .models import Product, Batch
from .hash_table import CustomHashTable
from .priority_heap import OrderPriorityHeap
from .fifo_queue import FifoBatchQueue
from .recent_and_undo import RecentProductTracker, StockUndoManager


class WarehouseEngine:
    def __init__(self, recent_limit=20):
        self.products = CustomHashTable(capacity=2048)          # MC1
        self.orders_by_id = CustomHashTable(capacity=2048)      # Tra cứu / chống trùng mã đơn
        self.order_queue = OrderPriorityHeap()                  # MC2
        self.recent_tracker = RecentProductTracker(recent_limit)  # SC2
        self.undo_manager = StockUndoManager()                  # SC3 (chỉ lưu đúng 1 thao tác gần nhất)                            # SC3 (chỉ lưu đúng 1 thao tác gần nhất)

    def register_product(self, product_id, name, description=""):
        pid = CustomHashTable.normalize_key(product_id)
        if not pid:
            raise ValueError("Product ID không được rỗng.")
        if self.products.get(pid) is not None:
            return False  # Ràng buộc MC1: Product ID duy nhất
        prod = Product(pid, name, description)
        prod.batches = FifoBatchQueue()
        self.products.put(pid, prod)
        return True

    # MC1: Tra cứu chính xác sản phẩm theo Product ID
    def lookup_product(self, product_id):
        pid = CustomHashTable.normalize_key(product_id)
        if not pid:
            return None, "Mã sản phẩm không được rỗng."
        prod = self.products.get(pid)
        if prod is None:
            # Edge case SC2: Không tồn tại thì không thêm vào danh sách gần đây
            return None, "Không tìm thấy sản phẩm"
        self.recent_tracker.touch(pid)
        return prod, "Tìm thấy sản phẩm."

    # Nhập lô hàng mới (hỗ trợ SC1 + SC2 + ghi nhận Undo SC3)
    def import_batch(self, batch_id, product_id, import_time, qty):
        bid = CustomHashTable.normalize_key(batch_id)
        if not bid:
            return False, "Mã lô không được rỗng."
        if qty <= 0:
            return False, "Số lượng nhập phải là số nguyên dương."
        pid = CustomHashTable.normalize_key(product_id)
        prod = self.products.get(pid)
        if prod is None:
            return False, "Không tìm thấy sản phẩm để nhập kho."

        batch = Batch(bid, pid, import_time, qty)
        prod.batches.enqueue_in_order(batch)
        self.recent_tracker.touch(pid)
        self.undo_manager.record_import(pid, batch, qty)
        return True, f"Đã nhập lô {batch.batch_id} (+{qty}) cho sản phẩm {pid}."

    # SC1: Xuất kho theo FIFO (kèm ghi nhận Undo SC3)
    def export_product_fifo(self, product_id, qty):
        if qty <= 0:
            return False, None, "Số lượng xuất phải là số nguyên dương."
        pid = CustomHashTable.normalize_key(product_id)
        prod = self.products.get(pid)
        if prod is None:
            return False, None, "Không tìm thấy sản phẩm."

        export_records = prod.batches.export_fifo(qty)
        if export_records is None:
            # Edge case SC1 & SC3: Thiếu hàng -> từ chối toàn bộ, không tạo Undo mới
            return False, None, f"Không đủ tồn kho (hiện còn {prod.total_stock}, yêu cầu {qty})."

        self.undo_manager.record_export(pid, qty, export_records)
        summary = [(b.batch_id, taken) for b, taken, _ in export_records]
        return True, summary, f"Xuất FIFO thành công từ các lô: {summary}"

    # SC3: Hoàn tác đúng 1 thao tác nhập hoặc xuất kho thành công gần nhất
    def undo_last_stock_update(self):
        return self.undo_manager.undo(self.products)

    # Thêm đơn hàng vào hệ thống
    def add_order(self, order):
        if self.orders_by_id.get(order.order_id) is not None:
            return False, "Mã đơn hàng đã tồn tại."
        self.orders_by_id.put(order.order_id, order)
        self.order_queue.push(order)
        return True, "Đã tiếp nhận đơn hàng."

    # MC2: Lấy đơn hàng có mức độ ưu tiên cao nhất
    def get_next_urgent_order(self):
        order = self.order_queue.pop_highest_priority()
        if order is None:
            return None, "Danh sách đơn hàng đang chờ xử lý đang rỗng."
        return order, f"Đã lấy đơn ưu tiên cao nhất: {order.order_id} (trạng thái -> Đang xử lý)."

    # SC2: Xem danh sách tối đa K = 20 sản phẩm vừa thao tác
    def get_recent_products(self):
        return self.recent_tracker.get_recent_ids()