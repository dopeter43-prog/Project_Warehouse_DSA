import unittest
import os
import sys
from datetime import datetime, timedelta
sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)
from dsa_core.engine import WarehouseEngine
from dsa_core.models import Order

BASE_TIME = datetime(2026, 12, 20, 8, 0)

def make_order(order_id, priority=1, deadline_hours=24,
               created_minutes=0, status="Đang chờ xử lý"):
    """Tạo nhanh một đơn hàng mẫu để dùng trong các ca kiểm thử."""
    return Order(
        order_id,
        [("SP01", 1)],
        BASE_TIME + timedelta(minutes=created_minutes),
        BASE_TIME + timedelta(hours=deadline_hours),
        priority,
        status
    )

class TestMC2(unittest.TestCase):
    def setUp(self):
        # Tạo kho mới cho mỗi ca kiểm thử
        self.engine = WarehouseEngine()

    # Hàm phụ: lấy lần lượt tất cả đơn ra khỏi hàng đợi, trả về danh sách mã đơn
    def pop_all_ids(self):
        result = []
        while True:
            order, message = self.engine.get_next_urgent_order()
            if order is None:
                break
            result.append(order.order_id)
        return result

    # Test 1: Lấy đơn khi danh sách rỗng
    def test_empty_queue(self):
        order, message = self.engine.get_next_urgent_order()
        self.assertIsNone(order)
        self.assertEqual(message, "Danh sách đơn hàng đang chờ xử lý đang rỗng.")

    # Test 2: Không cho thêm mã đơn hàng trùng (không phân biệt hoa thường, bỏ khoảng trắng)
    def test_duplicate_order_id(self):
        ok, message = self.engine.add_order(make_order("DH01"))
        self.assertTrue(ok)
        ok, message = self.engine.add_order(make_order(" dh01 ", priority=3))
        self.assertFalse(ok)
        self.assertEqual(message, "Mã đơn hàng đã tồn tại.")
        self.assertEqual(len(self.engine.order_queue), 1)

    # Test 3: Mức ưu tiên cao hơn được lấy trước (3 > 2 > 1), kể cả khi hạn bàn giao muộn hơn
    def test_highest_priority_first(self):
        self.engine.add_order(make_order("DH01", priority=1, deadline_hours=1))
        self.engine.add_order(make_order("DH02", priority=3, deadline_hours=48))
        self.engine.add_order(make_order("DH03", priority=2, deadline_hours=5))
        self.assertEqual(self.pop_all_ids(), ["DH02", "DH03", "DH01"])

    # Test 4: Cùng mức ưu tiên thì hạn bàn giao sớm hơn được lấy trước,
    # cùng hạn thì thời điểm tạo sớm hơn được lấy trước
    def test_deadline_then_created_time(self):
        self.engine.add_order(make_order("DH01", priority=2, deadline_hours=10, created_minutes=30))
        self.engine.add_order(make_order("DH02", priority=2, deadline_hours=5, created_minutes=60))
        self.engine.add_order(make_order("DH03", priority=2, deadline_hours=10, created_minutes=5))
        self.engine.add_order(make_order("DH04", priority=2, deadline_hours=10, created_minutes=15))
        self.assertEqual(self.pop_all_ids(), ["DH02", "DH03", "DH04", "DH01"])

    # Test 5: Đơn đã hủy bị bỏ qua; đơn được lấy thì thành "Đã xử lý" và không bị lấy lại
    def test_status_and_cancelled_order(self):
        cancelled = make_order("DH01", priority=3)
        pending = make_order("DH02", priority=1)
        self.engine.add_order(cancelled)
        self.engine.add_order(pending)
        cancelled.status = "Đã hủy"
        popped, message = self.engine.get_next_urgent_order()
        self.assertIs(popped, pending)
        self.assertEqual(popped.status, "Đã xử lý")
        self.assertIn("DH02", message)
        self.assertEqual(cancelled.status, "Đã hủy")
        popped, message = self.engine.get_next_urgent_order()
        self.assertIsNone(popped)

    # Test 6: Nhiều đơn (có cả đơn trùng mọi tiêu chí, phân biệt bằng mã đơn),
    # thứ tự lấy ra phải đúng với thứ tự sắp xếp chuẩn
    def test_many_orders_full_order(self):
        orders = []
        for i in range(30):
            order = make_order(
                f"DH{i:02d}",
                priority=i % 3 + 1,
                deadline_hours=(i // 3) % 3,
                created_minutes=(i // 9) % 2
            )
            orders.append(order)

        # Thứ tự chuẩn: ưu tiên giảm dần -> hạn sớm -> tạo sớm -> mã đơn tăng dần
        sorted_orders = sorted(
            orders,
            key=lambda o: (-o.priority_level, o.deadline_time,
                           o.created_time, o.order_id)
        )
        expected_ids = []
        for o in sorted_orders:
            expected_ids.append(o.order_id)

        # Thêm theo thứ tự ngược để chắc chắn heap tự sắp xếp, không dựa vào thứ tự nhập
        for o in reversed(orders):
            self.engine.add_order(o)
        self.assertEqual(self.pop_all_ids(), expected_ids)

if __name__ == "__main__":
    unittest.main(verbosity=2)
