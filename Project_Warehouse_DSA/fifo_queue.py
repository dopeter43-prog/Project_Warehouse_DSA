class BatchNode:
    def __init__(self, batch):
        self.batch = batch
        self.next = None


class FifoBatchQueue:
    """
    SC1: Hàng đợi FIFO tự cài đặt bằng Singly Linked List (head, tail).
    Hỗ trợ chèn đúng thứ tự thời gian nhập (import_time tăng dần, batch_id tăng dần)
    và hoàn tác (Undo SC3) trả hàng về đúng đầu hàng đợi mà không phá vỡ thứ tự FIFO.
    """
    def __init__(self):
        self.head = None
        self.tail = None

    def enqueue_in_order(self, batch):
        new_node = BatchNode(batch)
        if not self.head:
            self.head = self.tail = new_node
            return

        # Nếu nhập đúng thứ tự thời gian >= tail (trường hợp phổ biến nhất): O(1)
        tail_b = self.tail.batch
        if (batch.import_time, batch.batch_id) >= (tail_b.import_time, tail_b.batch_id):
            self.tail.next = new_node
            self.tail = new_node
            return

        # Nếu nạp dữ liệu lịch sử hoặc khôi phục lô cũ hơn head: chèn đúng vị trí
        if (batch.import_time, batch.batch_id) < (self.head.batch.import_time, self.head.batch.batch_id):
            new_node.next = self.head
            self.head = new_node
            return

        curr = self.head
        while curr.next and (curr.next.batch.import_time, curr.next.batch.batch_id) <= (batch.import_time, batch.batch_id):
            curr = curr.next
        new_node.next = curr.next
        curr.next = new_node
        if new_node.next is None:
            self.tail = new_node

    def total_quantity(self):
        total = 0
        curr = self.head
        while curr:
            total += curr.batch.qty
            curr = curr.next
        return total

    def export_fifo(self, needed_qty):
        if needed_qty <= 0:
            raise ValueError("Số lượng xuất phải là số nguyên dương.")
        if self.total_quantity() < needed_qty:
            return None  # Edge case SC1: Thiếu hàng -> từ chối toàn bộ, không đổi lô nào

        remain = needed_qty
        # Lưu chi tiết [(batch_object, taken_qty, was_depleted)] để phục vụ Undo SC3
        export_records = []

        while remain > 0 and self.head:
            oldest_batch = self.head.batch
            if oldest_batch.qty <= remain:
                taken = oldest_batch.qty
                remain -= taken
                oldest_batch.qty = 0
                export_records.append((oldest_batch, taken, True))
                self.head = self.head.next
                if self.head is None:
                    self.tail = None
            else:
                taken = remain
                oldest_batch.qty -= taken
                remain = 0
                export_records.append((oldest_batch, taken, False))

        return export_records
    
    def _unlink_node(self, prev, curr):
        if prev:
            prev.next = curr.next
        else:
            self.head = curr.next
        if curr == self.tail:
            self.tail = prev
        curr.next = None

    def remove_batch(self, target_batch):
        curr = self.head
        prev = None
        while curr:
            if curr.batch is target_batch:
                self._unlink_node(prev, curr)
                return True
            prev = curr
            curr = curr.next
        return False

    def remove_batch_by_id(self, batch_id):
        curr = self.head
        prev = None
        while curr:
            if curr.batch.batch_id == batch_id:
                self._unlink_node(prev, curr)
                return True
            prev = curr
            curr = curr.next
        return False