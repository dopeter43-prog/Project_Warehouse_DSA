import csv
import os
from dsa_core.models import Order
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.csv")
BATCHES_FILE = os.path.join(DATA_DIR, "batches.csv")


class CsvStorage:
    """Tầng Persistence: Chỉ load và save CSV, tuyệt đối không truy vấn thay DSA Core."""
    @staticmethod
    def save_products_and_batches(products_file, batches_file, engine):
        with open(products_file, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["product_id", "name", "description", "total_stock"])
            for p in engine.products.values():
                w.writerow([p.product_id, p.name, p.description, p.total_stock])

        with open(batches_file, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["batch_id", "product_id", "import_time", "qty"])
            for p in engine.products.values():
                curr = p.batches.head
                while curr:
                    b = curr.batch
                    w.writerow([b.batch_id, b.product_id, b.import_time, b.qty])
                    curr = curr.next

    @staticmethod
    def load_products_and_batches(products_file, batches_file, engine):
        if os.path.exists(products_file):
            with open(products_file, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    engine.register_product(row["product_id"], row["name"], row.get("description", ""))
        if os.path.exists(batches_file):
            with open(batches_file, "r", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    engine.import_batch(row["batch_id"], row["product_id"], int(row["import_time"]), int(row["qty"]))