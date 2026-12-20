
import unittest
import os
import sys

sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

from dsa_core.engine import WarehouseEngine


class TestMC1(unittest.TestCase):

    def setUp(self):
        # Tạo kho mới cho mỗi ca kiểm thử
        self.engine = WarehouseEngine()

        self.engine.register_product(
            "SP01",
            "Sữa tươi",
            "Thực phẩm"
        )

    # Test 1: Tìm sản phẩm tồn tại
    def test_find_existing_product(self):
        product, message = self.engine.lookup_product("SP01")

        self.assertIsNotNone(product)
        self.assertEqual(product.product_id, "SP01")

    # Test 2: Tìm sản phẩm không tồn tại
    def test_find_non_existing_product(self):
        product, message = self.engine.lookup_product("SP999")

        self.assertIsNone(product)
        self.assertEqual(message, "Không tìm thấy sản phẩm")

    # Test 3: Không phân biệt chữ hoa và chữ thường
    def test_case_insensitive(self):
        product, message = self.engine.lookup_product("sp01")

        self.assertIsNotNone(product)
        self.assertEqual(product.product_id, "SP01")

    # Test 4: Tự loại bỏ khoảng trắng đầu và cuối
    def test_trim_spaces(self):
        product, message = self.engine.lookup_product("  SP01  ")

        self.assertIsNotNone(product)
        self.assertEqual(product.product_id, "SP01")

    # Test 5: Không cho phép mã sản phẩm rỗng
    def test_empty_product_id(self):
        product, message = self.engine.lookup_product("")

        self.assertIsNone(product)
        self.assertEqual(message, "Mã sản phẩm không được rỗng.")

    # Test 6: Không cho đăng ký mã sản phẩm trùng
    def test_duplicate_product_id(self):
        result = self.engine.register_product(
            " sp01 ",
            "Sản phẩm trùng",
            "Thực phẩm"
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main(verbosity=2)
