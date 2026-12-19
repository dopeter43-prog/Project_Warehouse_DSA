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

