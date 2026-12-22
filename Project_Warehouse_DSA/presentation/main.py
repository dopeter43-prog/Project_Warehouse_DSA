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
    engine.add_order(Order("DH01", [("SP01", 5)], created_time=10, deadline_time=60, priority_level=3))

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