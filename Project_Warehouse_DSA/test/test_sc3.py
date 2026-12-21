import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.engine import WarehouseEngine


def run_sc3_tests():
    print("=== KIỂM THỬ RIÊNG SC3: LỊCH SỬ GẦN ĐÂY & UNDO CẬP NHẬT KHO ===")
    engine = WarehouseEngine(recent_limit=20)

    # 0. Edge case: Chưa có thao tác nhập/xuất nào để hoàn tác
    undo_empty, msg_empty = engine.undo_last_stock_update()
    assert undo_empty is False and "Chưa có" in msg_empty
    print("[PASS] Case 0: Undo khi stack rỗng")

    # Chuẩn bị sản phẩm để kiểm thử cập nhật tồn kho
    # (Chỉnh lại tham số register_product cho khớp với dsa_core/engine.py)
    assert engine.register_product("SP01", "Sữa tươi tiệt trùng", 100)

    # 1. Test nhập/xuất kho liên tiếp và hoàn tác theo thứ tự LIFO (Stack)
    # THAY TÊN HÀM cập nhật tồn kho (update_stock) cho khớp với dsa_core/engine.py
    assert engine.update_stock("SP01", 50)     # Tồn: 150
    assert engine.update_stock("SP01", -20)    # Tồn: 130

    ok_undo1, msg_undo1 = engine.undo_last_stock_update()
    assert ok_undo1 is True
    # Tồn kho sau khi hoàn tác -20 phải quay về 150
    assert engine.get_product("SP01").quantity == 150
    print("[PASS] Case 1: Hoàn tác thao tác xuất kho (-20 -> 150)")

    ok_undo2, msg_undo2 = engine.undo_last_stock_update()
    assert ok_undo2 is True
    # Tồn kho sau khi hoàn tác +50 phải quay về 100
    assert engine.get_product("SP01").quantity == 100
    print("[PASS] Case 2: Hoàn tác thao tác nhập kho (+50 -> 100)")

    # 2. Edge case: Hoàn tác tiếp khi đã hết lịch sử
    undo_again, msg_again = engine.undo_last_stock_update()
    assert undo_again is False and "Chưa có" in msg_again
    print("[PASS] Case 3: Chặn undo khi đã hoàn tác hết")

    # 3. Test giới hạn recent_limit = 20
    for i in range(25):
        engine.update_stock("SP01", 1)

    # THAY TÊN HÀM lấy danh sách lịch sử gần đây cho khớp với engine.py
    recent_items = engine.get_recent_actions()
    assert len(recent_items) == 20
    print("[PASS] Case 4: Danh sách lịch sử gần đây không vượt quá recent_limit=20")

    print("=== TẤT CẢ TEST SC3 ĐỀU ĐẠT ===")


if __name__ == "__main__":
    run_sc3_tests()