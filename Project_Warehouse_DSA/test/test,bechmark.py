import sys
import os
import time
import random

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.models import Order
from dsa_core.engine import WarehouseEngine


def run_all_tests():
    print("=== KIỂM THỬ TOÀN BỘ MC1, MC2, SC1, SC2, SC3 (THEO ĐẶC TẢ D2) ===")
    engine = WarehouseEngine(recent_limit=20)
    # 0. Edge case SC3: Chưa có thao tác nhập/xuất nào để hoàn tác
    undo_empty, msg_empty = engine.undo_last_stock_update()
    assert undo_empty is False and "Chưa có" in msg_empty

    # 1. Test MC1: Chuẩn hóa mã hoa/thường & khoảng trắng
    assert engine.register_product("sp01", "Sữa tươi tiệt trùng", "Hộp 1L") is True
    assert engine.register_product(" SP01 ", "Trùng mã", "") is False
    prod, _ = engine.lookup_product("  sp01 ")
    assert prod is not None and prod.product_id == "SP01"
    not_found, msg_nf = engine.lookup_product("SP999")
    assert not_found is None and msg_nf == "Không tìm thấy sản phẩm"

    # 2. Test SC1 (FIFO) & Tính nhất quán tồn kho tổng = tổng các lô
    engine.import_batch("LO-01", "SP01", import_time=100, qty=10)
    engine.import_batch("LO-02", "SP01", import_time=200, qty=15)
    assert prod.total_stock == 25

    # Xuất 18 hộp -> lấy hết 10 của LO-01, lấy 8 của LO-02, còn lại 7 ở LO-02
    ok, picked, _ = engine.export_product_fifo("SP01", 18)
    assert ok is True and picked == [("LO-01", 10), ("LO-02", 8)]
    assert prod.total_stock == 7

        # Edge case SC1 & SC3: Xuất vượt tồn (yêu cầu 10 > 7) -> từ chối, giữ nguyên 7 và KHÔNG mất Undo trước đó
    ok_fail, _, _ = engine.export_product_fifo("SP01", 10)
    assert ok_fail is False and prod.total_stock == 7

    # Ràng buộc SC3: Tra cứu/xem sản phẩm không làm thay đổi lịch sử Undo
    engine.lookup_product("SP01")

    # 3. Test SC3 (Undo 1 bước gần nhất cho EXPORT nhiều lô) -> khôi phục lại đúng LO-01 (10) và LO-02 (15)
    undo_ok, msg_undo = engine.undo_last_stock_update()
    assert undo_ok is True and prod.total_stock == 25
    assert "LO-01" in msg_undo and "LO-02" in msg_undo
    assert prod.batches.head.batch.batch_id == "LO-01" and prod.batches.head.batch.qty == 10
    assert prod.batches.tail.batch.batch_id == "LO-02" and prod.batches.tail.batch.qty == 15

    # Edge case SC3: Bấm Undo lần 2 liên tiếp phải báo đã hoàn tác
    undo_again, msg_again = engine.undo_last_stock_update()
    assert undo_again is False and "đã được hoàn tác" in msg_again

    # Test SC3 cho IMPORT (kể cả khi sau đó có tra cứu hoặc xuất thất bại)
    engine.import_batch("LO-03", "SP01", import_time=300, qty=5)
    assert prod.total_stock == 30
    engine.lookup_product("SP01")
    assert engine.export_product_fifo("SP01", 999)[0] is False
    undo_imp_ok, _ = engine.undo_last_stock_update()
    assert undo_imp_ok is True and prod.total_stock == 25
    assert prod.batches.tail.batch.batch_id == "LO-02"

    # 4. Test MC2: Tie-break 4 cấp (priorityLevel 3 > 2 > 1 -> deadline -> created_time -> Order ID)
    engine.add_order(Order("DH-B", [("SP01", 1)], created_time=10, deadline_time=50, priority_level=3))
    engine.add_order(Order("DH-A", [("SP01", 1)], created_time=10, deadline_time=50, priority_level=3))
    engine.add_order(Order("DH-C", [("SP01", 1)], created_time=5, deadline_time=30, priority_level=2))
    first, _ = engine.get_next_urgent_order()
    assert first.order_id == "DH-A" and first.status == "Đang xử lý"

    # 5. Test SC2: Danh sách K=20 sản phẩm vừa xem / vừa nhập gần nhất
    for i in range(2, 26):
        engine.register_product(f"SP{i:02d}", f"Sản phẩm {i}")
        engine.lookup_product(f"SP{i:02d}")
    recent = engine.get_recent_products()
    assert len(recent) == 20 and recent[0] == "SP25" and "SP01" not in recent

    print("-> Tất cả ca kiểm thử đều PASS 100%!\n")
if __name__ == "__main__":
    run_all_tests()