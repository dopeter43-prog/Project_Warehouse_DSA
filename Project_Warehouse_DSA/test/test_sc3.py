import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.engine import WarehouseEngine


def run_sc3_tests():
    print("=== KIỂM THỬ SC3: HOÀN TÁC 1 THAO TÁC NHẬP/XUẤT KHO GẦN NHẤT ===")
    engine = WarehouseEngine(recent_limit=20)

    # 0. Edge case: Chưa có thao tác nhập/xuất nào để hoàn tác
    ok, msg = engine.undo_last_stock_update()
    assert ok is False and "Chưa có" in msg
    print("[PASS] Case 0: Undo khi chưa có thao tác nào")

    # Chuẩn bị sản phẩm (register_product trả về bool)
    assert engine.register_product("SP01", "Sữa tươi tiệt trùng", "Hộp 1L") is True

    # 1. Hoàn tác thao tác NHẬP kho (IMPORT)
    ok_imp, _ = engine.import_batch("L01", "SP01", "2026-12-01 08:00", 100)
    assert ok_imp is True
    prod, _ = engine.lookup_product("SP01")
    assert prod.total_stock == 100

    ok_undo_imp, msg_undo_imp = engine.undo_last_stock_update()
    assert ok_undo_imp is True and "NHẬP" in msg_undo_imp
    assert prod.total_stock == 0
    assert prod.batches.head is None
    print("[PASS] Case 1: Hoàn tác thao tác NHẬP lô L01 (100 -> 0)")

    # 2. Edge case: Gọi Undo lần 2 liên tiếp (SC3 chỉ hỗ trợ hoàn tác 1 bước)
    ok_again, msg_again = engine.undo_last_stock_update()
    assert ok_again is False and "đã được hoàn tác" in msg_again
    print("[PASS] Case 2: Chặn hoàn tác lần 2 liên tiếp")

    # 3. Hoàn tác thao tác XUẤT kho nhiều lô (bao gồm lô đầu bị rút cạn) & giữ thứ tự FIFO
    engine.import_batch("L01", "SP01", "2026-12-01 08:00", 50)
    engine.import_batch("L02", "SP01", "2026-12-02 08:00", 80)
    assert prod.total_stock == 130

    # Xuất 70 -> rút cạn L01 (50) và lấy 20 từ L02 (còn 60)
    ok_exp, summary, _ = engine.export_product_fifo("SP01", 70)
    assert ok_exp is True and summary == [("L01", 50), ("L02", 20)]
    assert prod.total_stock == 60
    assert prod.batches.head.batch.batch_id == "L02"

    # Hoàn tác -> phải trả lại đúng L01 (50) ở đầu và L02 (80) phía sau
    ok_undo_exp, msg_undo_exp = engine.undo_last_stock_update()
    assert ok_undo_exp is True and "XUẤT" in msg_undo_exp
    assert prod.total_stock == 130
    assert prod.batches.head.batch.batch_id == "L01"
    assert prod.batches.head.batch.qty == 50
    assert prod.batches.head.next.batch.batch_id == "L02"
    assert prod.batches.head.next.batch.qty == 80
    print("[PASS] Case 3: Hoàn tác XUẤT rút cạn lô đầu và khôi phục đúng thứ tự FIFO")

    # 4. Edge case: Xuất thất bại (thiếu hàng) KHÔNG được ghi đè thao tác Undo trước đó
    ok_imp2, _ = engine.import_batch("L03", "SP01", "2026-12-03 08:00", 20)
    assert ok_imp2 is True and prod.total_stock == 150

    ok_fail_exp, summary_fail, _ = engine.export_product_fifo("SP01", 999)
    assert ok_fail_exp is False and summary_fail is None

    # Undo vẫn phải hoàn tác thao tác NHẬP L03 gần nhất thành công
    ok_undo_l03, msg_undo_l03 = engine.undo_last_stock_update()
    assert ok_undo_l03 is True and "L03" in msg_undo_l03
    assert prod.total_stock == 130
    print("[PASS] Case 4: Xuất thất bại không ghi đè trạng thái Undo trước đó")

    # 5. Ghi đè lịch sử Undo: chỉ hoàn tác đúng thao tác thành công cuối cùng
    engine.export_product_fifo("SP01", 10)  # L01 còn 40
    engine.import_batch("L04", "SP01", "2026-12-04 08:00", 15)  # Tồn: 135
    ok_undo_last, msg_last = engine.undo_last_stock_update()
    assert ok_undo_last is True and "L04" in msg_last
    assert prod.total_stock == 120  # Chỉ hoàn tác L04, không hoàn tác lần xuất 10 trước đó
    ok_no_more, _ = engine.undo_last_stock_update()
    assert ok_no_more is False
    print("[PASS] Case 5: Chỉ hoàn tác đúng 1 thao tác thành công gần nhất (L04)")

    print("=== TẤT CẢ 5 CASE TEST SC3 ĐỀU ĐẠT ===")


if __name__ == "__main__":
    run_sc3_tests()