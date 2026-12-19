class HashNode:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None


class CustomHashTable:
    """
    Cấu trúc tự cài đặt 1: Hash Table (Separate Chaining + Dynamic Rehashing) cho MC1.
    """
    def __init__(self, capacity=1024):
        if  capacity <= 0:
            raise ValueError("Capacity phải lớn hơn 0")
        self.capacity = capacity
        self.size = 0
        self.buckets = [None] * self.capacity


    @staticmethod
    def normalize_key(key):
        if key is None:
            return ""
        return str(key).strip().upper()

    def _hash(self, key):
        h = 0
        for ch in key:
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def _rehash(self):
        old_buckets = self.buckets
        self.capacity *= 2
        self.buckets = [None] * self.capacity
        self.size = 0
        for head in old_buckets:
            curr = head
            while curr:
                self.put(curr.key, curr.value)
                curr = curr.next

    def put(self, raw_key, value):
        key = self.normalize_key(raw_key)
        if not key:
            raise ValueError("Mã định danh không được rỗng.")

        idx = self._hash(key)
        curr = self.buckets[idx]
        while curr:
            if curr.key == key:
                curr.value = value
                return False
            curr = curr.next

        if (self.size+1)/ self.capacity > 0.75:
            self._rehash()

        idx=self._hash(key)
        node = HashNode(key, value)
        node.next = self.buckets[idx]
        self.buckets[idx] = node
        self.size += 1
        return True

    def get(self, raw_key):
        key = self.normalize_key(raw_key)
        if not key:
            return None
        idx = self._hash(key)
        curr = self.buckets[idx]
        while curr:
            if curr.key == key:
                return curr.value
            curr = curr.next
        return None

    def values(self):
        res = []
        for head in self.buckets:
            curr = head
            while curr:
                res.append(curr.value)
                curr = curr.next
        return res
