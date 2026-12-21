import sys
import os
import random

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.recent_and_undo import RecentProductTracker
from dsa_core.engine import WarehouseEngine


def check_integrity(t):
    """Kiểm tra tính toàn vẹn của danh sách liên kết đôi SC2."""
    forward = []
    curr = t.head
    while curr:
        forward.append(curr.product_id)
        # bảng băm phải trỏ đúng tới nút của mỗi sản phẩm đang trong danh sách
        assert t.node_map.get(curr.product_id) is curr
        curr = curr.next
    backward = []
    curr = t.tail
    while curr:
        backward.append(curr.product_id)
        curr = curr.prev
    assert forward == backward[::-1]          # duyệt xuôi và ngược khớp nhau
    assert len(forward) == t.size             # size đúng số nút thật
    assert len(forward) <= t.capacity         # không vượt K
    assert len(set(forward)) == len(forward)  # mỗi ID chỉ một lần
    if t.head:
        assert t.head.prev is None and t.tail.next is None
    else:
        assert t.tail is None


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


# --- Thứ tự: mới nhất trước, cũ hơn sau ---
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
    cases = [("B", ["B", "C", "A"]),   # đang ở giữa
             ("C", ["C", "B", "A"]),   # đã ở đầu
             ("A", ["A", "C", "B"])]   # đang ở đuôi
    for target, expected in cases:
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


def test_many_distinct_products_keep_only_k():
    t = RecentProductTracker(capacity=20)
    for i in range(1000):
        t.touch(f"SP{i}")
    ids = t.get_recent_ids()
    assert len(ids) == 20
    assert ids[0] == "SP999" and ids[-1] == "SP980"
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


# --- Mức engine: tra cứu / nhập kho ảnh hưởng danh sách thế nào ---
def test_engine_not_found_and_invalid_not_added():
    e = WarehouseEngine(recent_limit=20)
    e.register_product("SP01", "A")
    e.lookup_product("SP999")                  # không tồn tại
    e.lookup_product("   ")                    # mã rỗng
    e.import_batch("LO-0", "SP999", 1, 5)      # nhập vào sản phẩm không tồn tại
    e.import_batch("LO-0", "SP01", 1, 0)       # số lượng không hợp lệ
    assert e.get_recent_products() == []


def test_engine_lookup_and_import_touch_product():
    e = WarehouseEngine(recent_limit=20)
    e.register_product("SP01", "A")
    e.register_product("SP02", "B")
    e.lookup_product("  sp01 ")
    assert e.get_recent_products() == ["SP01"]
    e.import_batch("LO-1", "SP02", 100, 5)
    assert e.get_recent_products() == ["SP02", "SP01"]
    e.lookup_product("SP01")                   # xem lại -> lên đầu, không trùng
    assert e.get_recent_products() == ["SP01", "SP02"]


def test_engine_export_and_undo_do_not_change_recent():
    e = WarehouseEngine(recent_limit=20)
    e.register_product("SP01", "A")
    e.register_product("SP02", "B")
    e.import_batch("LO-1", "SP01", 100, 10)
    e.import_batch("LO-2", "SP02", 200, 5)
    assert e.get_recent_products() == ["SP02", "SP01"]
    ok, _, _ = e.export_product_fifo("SP01", 2)
    assert ok is True
    assert e.get_recent_products() == ["SP02", "SP01"]
    e.undo_last_stock_update()
    assert e.get_recent_products() == ["SP02", "SP01"]


def test_engine_limit_k_20():
    e = WarehouseEngine(recent_limit=20)
    for i in range(1, 26):
        e.register_product(f"SP{i:02d}", f"San pham {i}")
        e.lookup_product(f"SP{i:02d}")
    recent = e.get_recent_products()
    assert len(recent) == 20
    assert recent[0] == "SP25" and recent[-1] == "SP06"
    assert "SP01" not in recent


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in tests:
        fn()
        print("PASS", fn.__name__)
    print("SC2: tất cả test PASS")
