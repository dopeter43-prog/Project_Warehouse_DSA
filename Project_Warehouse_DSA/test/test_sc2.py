import sys
import os
import random

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.recent_and_undo import RecentProductTracker


def check_integrity(t):
    """Duyệt xuôi và ngược phải khớp nhau; size, node_map phải khớp số nút thật."""
    forward = []
    curr = t.head
    while curr:
        forward.append(curr.product_id)
        curr = curr.next
    backward = []
    curr = t.tail
    while curr:
        backward.append(curr.product_id)
        curr = curr.prev
    assert forward == backward[::-1]
    assert len(forward) == t.size == len(t.node_map)
    assert len(forward) <= t.capacity
    assert len(set(forward)) == len(forward)          # không trùng ID
    if t.head:
        assert t.head.prev is None and t.tail.next is None


# --- Edge case D2: danh sách ban đầu rỗng ---
def test_empty():
    t = RecentProductTracker(capacity=3)
    assert t.get_recent_ids() == []
    check_integrity(t)


def test_single_item():
    t = RecentProductTracker(capacity=3)
    t.touch("A")
    assert t.get_recent_ids() == ["A"]
    assert t.head is t.tail
    check_integrity(t)


# --- Thứ tự mới nhất trước ---
def test_newest_first():
    t = RecentProductTracker(capacity=3)
    for p in ["A", "B", "C"]:
        t.touch(p)
    assert t.get_recent_ids() == ["C", "B", "A"]
    check_integrity(t)


# --- Edge case D2: thao tác lặp lại trên cùng một sản phẩm ---
def test_repeat_same_product():
    t = RecentProductTracker(capacity=3)
    for _ in range(5):
        t.touch("A")
    assert t.get_recent_ids() == ["A"]
    check_integrity(t)


def test_move_middle_head_tail_to_front():
    for target, expected in [("B", ["B", "C", "A"]),   # ở giữa
                             ("C", ["C", "B", "A"]),   # đã ở đầu
                             ("A", ["A", "C", "B"])]:  # ở đuôi
        t = RecentProductTracker(capacity=3)
        for p in ["A", "B", "C"]:
            t.touch(p)
        t.touch(target)
        assert t.get_recent_ids() == expected
        check_integrity(t)


# --- Edge case D2: đã đủ K mục và có sản phẩm mới ---
def test_full_then_new_evicts_oldest():
    t = RecentProductTracker(capacity=3)
    for p in ["A", "B", "C", "D"]:
        t.touch(p)
    assert t.get_recent_ids() == ["D", "C", "B"]
    assert "A" not in t.node_map          # bắt lỗi put(None)
    check_integrity(t)


def test_evicted_product_comes_back_as_new():
    t = RecentProductTracker(capacity=3)
    for p in ["A", "B", "C", "A", "D", "B"]:
        t.touch(p)
    assert t.get_recent_ids() == ["B", "D", "A"]
    check_integrity(t)


def test_capacity_one():
    t = RecentProductTracker(capacity=1)
    t.touch("A")
    t.touch("B")
    t.touch("B")
    assert t.get_recent_ids() == ["B"]
    check_integrity(t)


# --- Rò rỉ bộ nhớ: bảng băm không phình theo số sản phẩm đã xem ---
def test_no_memory_leak():
    t = RecentProductTracker(capacity=20)
    for i in range(1000):
        t.touch(f"SP{i}")
    assert len(t.get_recent_ids()) == 20
    assert len(t.node_map) == 20
    check_integrity(t)


# --- Chuẩn hóa mã và mã rỗng ---
def test_normalize_and_empty_id():
    t = RecentProductTracker(capacity=3)
    t.touch("sp01")
    t.touch("  SP01 ")
    assert t.get_recent_ids() == ["SP01"]
    t.touch("")
    t.touch("   ")
    t.touch(None)
    assert t.get_recent_ids() == ["SP01"]
    check_integrity(t)


# --- Kiểm thử ngẫu nhiên so với mô hình tham chiếu đơn giản (dùng list) ---
def test_random_against_reference():
    random.seed(2026)
    k = 5
    t = RecentProductTracker(capacity=k)
    ref = []
    for _ in range(5000):
        p = f"P{random.randint(0, 12)}"
        t.touch(p)
        if p in ref:
            ref.remove(p)
        ref.insert(0, p)
        del ref[k:]
        assert t.get_recent_ids() == ref
    check_integrity(t)


# --- Mức engine (cần fifo_queue.py của nhóm đã có code) ---
def test_engine_level():
    try:
        from dsa_core.engine import WarehouseEngine
    except ImportError:
        print("  (bỏ qua test engine: fifo_queue.py chưa có code)")
        return
    e = WarehouseEngine(recent_limit=20)
    e.register_product("SP01", "A")
    e.register_product("SP02", "B")
    e.lookup_product("SP999")                      # không tồn tại: không thêm
    assert e.get_recent_products() == []
    e.lookup_product("sp01")
    e.import_batch("LO-1", "SP02", 100, 5)
    assert e.get_recent_products() == ["SP02", "SP01"]
    e.export_product_fifo("SP01", 1)               # xuất kho không tính là "xem/nhập"
    assert e.get_recent_products() == ["SP02", "SP01"]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("PASS", fn.__name__)
    print("SC2: tất cả test PASS")
