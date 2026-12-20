import sys
import os
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from dsa_core.fifo_queue import FifoBatchQueue
from dsa_core.models import Batch


class TestSC1(unittest.TestCase):
    def setUp(self):
        self.q = FifoBatchQueue()

    def test_empty_queue(self):
        self.assertEqual(self.q.total_quantity(), 0)
        self.assertIsNone(self.q.export_fifo(5))

    def test_invalid_export_quantity(self):
        self.q.enqueue_in_order(Batch("LO-01", "SP01", import_time=100, qty=10))
        with self.assertRaises(ValueError):
            self.q.export_fifo(0)
        with self.assertRaises(ValueError):
            self.q.export_fifo(-3)

    def test_export_exceeds_stock(self):
        self.q.enqueue_in_order(Batch("LO-01", "SP01", import_time=100, qty=10))
        self.q.enqueue_in_order(Batch("LO-02", "SP01", import_time=200, qty=15))
        result = self.q.export_fifo(40)
        self.assertIsNone(result)
        self.assertEqual(self.q.total_quantity(), 25)

    def test_export_fifo_multiple_batches(self):
        self.q.enqueue_in_order(Batch("LO-01", "SP01", import_time=100, qty=10))
        self.q.enqueue_in_order(Batch("LO-02", "SP01", import_time=200, qty=15))
        self.q.enqueue_in_order(Batch("LO-03", "SP01", import_time=200, qty=5))

        records = self.q.export_fifo(18)
        self.assertIsNotNone(records)
        picked = [(b.batch_id, taken) for b, taken, _ in records]
        self.assertEqual(picked, [("LO-01", 10), ("LO-02", 8)])
        self.assertEqual(self.q.total_quantity(), 12)
        self.assertEqual(self.q.head.batch.batch_id, "LO-02")
        self.assertEqual(self.q.head.batch.qty, 7)

    def test_export_exact_head_batch(self):
        self.q.enqueue_in_order(Batch("LO-01", "SP01", import_time=100, qty=10))
        self.q.enqueue_in_order(Batch("LO-02", "SP01", import_time=200, qty=5))

        records = self.q.export_fifo(10)
        picked = [(b.batch_id, taken) for b, taken, _ in records]
        self.assertEqual(picked, [("LO-01", 10)])
        self.assertEqual(self.q.head.batch.batch_id, "LO-02")
        self.assertEqual(self.q.total_quantity(), 5)

    def test_remove_last_batch(self):
        self.q.enqueue_in_order(Batch("LO-01", "SP01", import_time=100, qty=5))
        self.assertTrue(self.q.remove_batch_by_id("LO-01"))
        self.assertEqual(self.q.total_quantity(), 0)
        self.assertIsNone(self.q.head)
        self.assertIsNone(self.q.tail)


if __name__ == "__main__":
    unittest.main(verbosity=2)