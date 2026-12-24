import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.models import Order
from dsa_core.engine import WarehouseEngine
from dsa_core.recent_and_undo import RecentProductTracker, StockUndoManager
from persistence.csv_storage import CsvStorage, PRODUCTS_FILE, BATCHES_FILE



def main():
    engine = WarehouseEngine(recent_limit=20)
    if os.path.exists(PRODUCTS_FILE) or os.path.exists(BATCHES_FILE):
        CsvStorage.load_products_and_batches(PRODUCTS_FILE, BATCHES_FILE, engine)
        engine.recent_tracker = RecentProductTracker(20)
        engine.undo_manager = StockUndoManager()
    else:
        engine.register_product("SP01", "Nước tẩy trang Bioderma 500ml", "Dược mỹ phẩm")
        engine.import_batch("LO-01", "SP01", 1001, 10)
        engine.import_batch("LO-02", "SP01", 1002, 20)
    sample_orders = [
        # --- Nhóm 1: DH01 - DH15 (dùng SP01 - SP24 sẵn có trong file CSV gốc) ---
        ("DH01", [("SP01", 5)], 10, 60, 3, False),
        ("DH02", [("SP03", 2), ("SP10", 3)], 15, 45, 3, False),
        ("DH03", [("SP08", 4)], 12, 45, 3, False),
        ("DH04", [("SP14", 3)], 10, 60, 3, False),
        ("DH05", [("SP05", 6), ("SP09", 5)], 8, 120, 2, False),
        ("DH06", [("SP18", 2)], 5, 120, 2, False),
        ("DH07", [("SP15", 3), ("SP16", 2)], 20, 90, 2, False),
        ("DH08", [("SP22", 4)], 11, 80, 2, True),
        ("DH09", [("SP13", 2)], 2, 30, 1, False),
        ("DH10", [("SP23", 12)], 25, 180, 1, False),
        ("DH11", [("SP24", 5)], 25, 180, 1, False),
        ("DH12", [("SP04", 2), ("SP21", 3)], 30, 240, 1, False),
        ("DH13", [("SP12", 2), ("SP17", 1)], 18, 200, 1, False),
        ("DH14", [("SP19", 3), ("SP20", 2)], 40, 300, 1, False),
        ("DH15", [("SP09", 10)], 22, 75, 3, False),

        # --- Nhóm 2: DH16 - DH30 (dùng SP26 - SP40) ---
        ("DH16", [("SP26", 4), ("SP27", 2)], 14, 50, 3, False),
        ("DH17", [("SP28", 3)], 16, 40, 3, False),
        ("DH18", [("SP29", 5), ("SP30", 3)], 19, 100, 2, False),
        ("DH19", [("SP31", 4)], 7, 35, 3, True),
        ("DH20", [("SP32", 6)], 21, 110, 2, False),
        ("DH21", [("SP33", 2), ("SP34", 4)], 9, 150, 2, False),
        ("DH22", [("SP35", 2)], 35, 210, 1, False),
        ("DH23", [("SP36", 5)], 35, 210, 1, False),
        ("DH24", [("SP37", 3), ("SP38", 2)], 28, 190, 1, False),
        ("DH25", [("SP39", 2)], 45, 260, 1, False),
        ("DH26", [("SP40", 3)], 17, 65, 3, False),
        ("DH27", [("SP26", 3), ("SP33", 2)], 13, 95, 2, False),
        ("DH28", [("SP28", 2), ("SP36", 4)], 32, 220, 1, False),
        ("DH29", [("SP29", 4)], 24, 130, 2, False),
        ("DH30", [("SP30", 4), ("SP32", 5)], 38, 250, 1, False),

        # --- Nhóm 3: DH31 - DH40 (dùng SP41 - SP65) ---
        ("DH31", [("SP41", 3), ("SP42", 2)], 20, 55, 3, False),
        ("DH32", [("SP44", 4), ("SP45", 2)], 11, 85, 2, False),
        ("DH33", [("SP46", 10), ("SP47", 2)], 6, 45, 3, False),
        ("DH34", [("SP48", 5)], 15, 70, 2, True),
        ("DH35", [("SP49", 2), ("SP50", 4)], 27, 160, 2, False),
        ("DH36", [("SP51", 3), ("SP52", 2)], 31, 230, 1, False),
        ("DH37", [("SP53", 3), ("SP54", 2), ("SP55", 4)], 29, 175, 1, False),
        ("DH38", [("SP56", 4), ("SP57", 1)], 18, 60, 3, False),
        ("DH39", [("SP58", 2), ("SP59", 3), ("SP60", 5)], 33, 140, 2, False),
        ("DH40", [("SP61", 6), ("SP62", 4), ("SP63", 5), ("SP65", 4)], 42, 280, 1, False),
    ]

    for oid, items, cr, dl, prio, is_cancelled in sample_orders:
        order = Order(oid, items, created_time=cr, deadline_time=dl, priority_level=prio)
        engine.add_order(order)
        if is_cancelled:
            # Đổi trạng thái sau khi push để test lazy deletion trên heap
            order.status = "Đã hủy"
    while True:
        print("\n=== HỆ THỐNG KHO HÀNG & ĐƠN HÀNG TMĐT ===")
        print("1. Tra cứu sản phẩm theo Product ID (MC1)")
        print("2. Lấy đơn hàng ưu tiên cao nhất (MC2)")
        print("3. Nhập lô hàng mới (SC1)")
        print("4. Xuất kho theo FIFO (SC1)")
        print("5. Xem danh sách tối đa 20 sản phẩm vừa thao tác (SC2)")
        print("6. Hoàn tác thao tác cập nhật tồn kho gần nhất - Undo (SC3)")
        print("7. Lưu dữ liệu ra CSV & Thoát")

        c = input("Chọn chức năng (1-7): ").strip()
        if c == "1":
            pid = input("Nhập Product ID: ")
            prod, msg = engine.lookup_product(pid)
            print(msg, prod if prod else "")
        elif c == "2":
            order, msg = engine.get_next_urgent_order()
            print(msg, order if order else "")
        elif c == "3":
            bid = input("Mã lô: ")
            pid = input("Product ID: ")
            t = int(input("Thời điểm nhập (số nguyên): "))
            q = int(input("Số lượng nhập: "))
            _, msg = engine.import_batch(bid, pid, t, q)
            print(msg)
        elif c == "4":
            pid = input("Product ID cần xuất: ")
            q = int(input("Số lượng xuất: "))
            _, _, msg = engine.export_product_fifo(pid, q)
            print(msg)
        elif c == "5":
            print("Danh sách gần nhất (K=20):", engine.get_recent_products())
        elif c == "6":
            _, msg = engine.undo_last_stock_update()
            print(msg)
        elif c == "7":
            CsvStorage.save_products_and_batches(PRODUCTS_FILE, BATCHES_FILE, engine)
            print("Đã lưu products.csv và batches.csv.")
            break


if __name__ == "__main__":
    main()