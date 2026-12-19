if __package__:
    from .hash_table import CustomHashTable
else:
    from hash_table import CustomHashTable


class RecentNode:
    def __init__(self, product_id):
        self.product_id = product_id
        self.prev = None
        self.next = None


class RecentProductTracker:
    """
    SC2: Danh sách tối đa K = 20 sản phẩm vừa nhập kho / vừa xem gần nhất.
    Dùng Doubly Linked List kết hợp CustomHashTable để đưa lên đầu và xóa cuối trong O(1).
    """
    def __init__(self, capacity=20):
        self.capacity = capacity
        self.size = 0
        self.node_map = CustomHashTable(capacity=64)
        self.head = None
        self.tail = None

    def _remove_node(self, node):
        if node.prev:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.prev = node.prev
        else:
            self.tail = node.prev
        node.prev = node.next = None
        self.size -= 1

    def _add_to_front(self, node):
        node.prev = None
        node.next = self.head
        if self.head:
            self.head.prev = node
        self.head = node
        if self.tail is None:
            self.tail = node
        self.size += 1

    def touch(self, product_id):
        pid = CustomHashTable.normalize_key(product_id)
        if not pid:
            return
        existing = self.node_map.get(pid)
        if existing:
            self._remove_node(existing)
            self._add_to_front(existing)
            return

        new_node = RecentNode(pid)
        self._add_to_front(new_node)
        self.node_map.put(pid, new_node)

        if self.size > self.capacity and self.tail:
            oldest = self.tail
            self._remove_node(oldest)
            # Xóa khỏi map bằng cách đặt None (hoặc remove)
            self.node_map.put(oldest.product_id, None)

    def get_recent_ids(self):
        res = []
        curr = self.head
        while curr:
            res.append(curr.product_id)
            curr = curr.next
        return res

class UndoAction:
    """
    SC3: Lưu thông tin đúng 1 thao tác nhập hoặc xuất kho thành công gần nhất.
    """
    def __init__(self, action_type, product_id, quantity_changed, batch_details):
        # action_type: "IMPORT" hoặc "EXPORT"
        self.action_type = action_type
        self.product_id = product_id
        self.quantity_changed = quantity_changed
        # Với IMPORT: đối tượng Batch vừa nhập
        # Với EXPORT: danh sách [(batch_object, taken_qty, was_depleted), ...]
        self.batch_details = batch_details


class StockUndoManager:
    """
    SC3: Hoàn tác đúng 1 thao tác cập nhật tồn kho (nhập/xuất) thành công gần nhất.
    Lưu delta trên các lô bị tác động (không sao chép toàn bộ kho) để khôi phục nhanh và nhất quán.
    """
    def __init__(self):
        self.last_action = None
        self.already_undone = False

    def record_import(self, product_id, batch, qty):
        self.last_action = UndoAction("IMPORT", product_id, qty, batch)
        self.already_undone = False

    def record_export(self, product_id, qty, export_records):
        self.last_action = UndoAction("EXPORT", product_id, qty, export_records)
        self.already_undone = False

    def undo(self, products_table):
        if self.last_action is None:
            if self.already_undone:
                return False, "Thao tác cập nhật tồn kho gần nhất đã được hoàn tác; chỉ hỗ trợ hoàn tác 1 bước."
            return False, "Chưa có thao tác nhập/xuất kho nào để hoàn tác."

        action = self.last_action
        prod = products_table.get(action.product_id)
        if prod is None:
            return False, f"Không tìm thấy sản phẩm {action.product_id} để hoàn tác."

        if action.action_type == "IMPORT":
            batch = action.batch_details
            if not prod.batches.remove_batch(batch):
                return False, f"Không tìm thấy lô {batch.batch_id} để hoàn tác thao tác nhập."
            self.last_action = None
            self.already_undone = True
            return (
                True,
                f"Đã hoàn tác NHẬP lô {batch.batch_id} (-{action.quantity_changed}) của {prod.product_id}; "
                f"tồn kho còn {prod.total_stock}.",
            )

        if action.action_type == "EXPORT":
            # Khôi phục đúng số lượng về chính các lô ban đầu và giữ nguyên thứ tự FIFO
            restored_batches = []
            for batch_obj, taken_qty, was_depleted in action.batch_details:
                batch_obj.qty += taken_qty
                if was_depleted:
                    # Lô đã rút cạn và bị pop khỏi head -> chèn lại đúng vị trí theo (import_time, batch_id)
                    prod.batches.enqueue_in_order(batch_obj)
                restored_batches.append((batch_obj.batch_id, batch_obj.qty))
            self.last_action = None
            self.already_undone = True
            return (
                True,
                f"Đã hoàn tác XUẤT {action.quantity_changed} sản phẩm {prod.product_id}; "
                f"số lượng còn lại từng lô: {restored_batches}, tồn kho hiện tại = {prod.total_stock}.",
            )

        return False, "Thao tác hoàn tác không hợp lệ."