class Batch:
    def __init__(self, batch_id, product_id, import_time, qty):
        self.batch_id = str(batch_id).strip().upper()
        self.product_id = str(product_id).strip().upper()
        # import_time dạng số nguyên timestamp hoặc chuỗi ISO YYYY-MM-DD HH:MM:SS để so sánh trực tiếp
        self.import_time = import_time
        self.qty = int(qty)

    def __repr__(self):
        return f"Batch(id={self.batch_id}, time={self.import_time}, remain={self.qty})"


class Product:
    def __init__(self, product_id, name, description=""):
        # Ràng buộc MC1: chuẩn hóa mã thống nhất (strip + upper)
        self.product_id = str(product_id).strip().upper()
        self.name = name
        self.description = description
        # Hàng đợi các lô thuộc sản phẩm này (tự cài đặt bằng LinkedQueue ở fifo_queue.py)
        self.batches = None

    @property
    def total_stock(self):
        # Ghi chú D2: Tồn kho tổng luôn tính từ tổng số lượng còn lại của các lô, không lưu biến độc lập
        if self.batches is None:
            return 0
        return self.batches.total_quantity()

    def __repr__(self):
        return f"Product(id={self.product_id}, name={self.name}, total_stock={self.total_stock})"


class Order:
    def __init__(self, order_id, items, created_time, deadline_time, priority_level, status="Đang chờ xử lý"):
        self.order_id = str(order_id).strip().upper()
        # items: danh sách tuple [(product_id, qty), ...]
        self.items = [(str(pid).strip().upper(), int(q)) for pid, q in items]
        self.created_time = created_time
        self.deadline_time = deadline_time
        # Ràng buộc MC2: 3 = hỏa tốc (cao nhất), 2 = giao trong ngày, 1 = thông thường
        self.priority_level = int(priority_level)
        self.status = status

    def has_higher_priority_than(self, other):
        # 1. priorityLevel cao hơn (3 > 2 > 1)
        if self.priority_level != other.priority_level:
            return self.priority_level > other.priority_level
        # 2. Hạn bàn giao dự kiến sớm hơn (nhỏ hơn)
        if self.deadline_time != other.deadline_time:
            return self.deadline_time < other.deadline_time
        # 3. Thời điểm tạo sớm hơn (nhỏ hơn)
        if self.created_time != other.created_time:
            return self.created_time < other.created_time
        # 4. Order ID theo thứ tự từ điển tăng dần
        return self.order_id < other.order_id

    def __repr__(self):
        return (f"Order(id={self.order_id}, prio={self.priority_level}, "
                f"deadline={self.deadline_time}, created={self.created_time}, status={self.status})")
