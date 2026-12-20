import os
import sys
import time
import random
import statistics
from datetime import datetime, timedelta

sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

from dsa_core.engine import WarehouseEngine
from dsa_core.models import Order

# Cấu hình benchmark
DATASET_SIZES = [10_000, 100_000]
POP_COUNT = 200      # Số lần lấy "đơn khẩn cấp nhất" mỗi lượt đo
REPEAT_COUNT = 5
BASE_TIME = datetime(2026, 12, 20, 8, 0)
PENDING = "Đang chờ xử lý"

# Tạo tập đơn hàng ngẫu nhiên (cố định seed để lần nào chạy cũng giống nhau)
def generate_orders(size):
    rng = random.Random(42)
    orders = []
    for i in range(size):
        orders.append(
            Order(
                f"DH{i:06d}",
                [("SP01", 1)],
                BASE_TIME + timedelta(minutes=rng.randrange(10_000)),
                BASE_TIME + timedelta(hours=rng.randrange(1, 721)),
                rng.randint(1, 3)
            )
        )
    return orders


# Đưa lại trạng thái "Đang chờ xử lý" cho mọi đơn
# (vì heap đổi trạng thái đơn thành "Đã xử lý" khi lấy ra)
def reset_orders(orders):
    for order in orders:
        order.status = PENDING

# Dựng kho mới, nạp đơn thẳng vào heap của engine.
# Không đi qua add_order để không tính thời gian của hash table tra cứu mã đơn.
def build_engine(orders):
    reset_orders(orders)
    engine = WarehouseEngine()
    for order in orders:
        engine.order_queue.push(order)
    return engine

# Cách 1: Linear Search
# Quét cả danh sách để tìm đơn ưu tiên cao nhất rồi lấy nó ra khỏi danh sách.
# Dùng cùng luật so sánh has_higher_priority_than với heap.
# Lưu ý: không đổi trạng thái đơn, vì các đối tượng Order được dùng chung với heap.
def linear_pop_highest(pending):
    if not pending:
        return None
    best_index = 0
    for i in range(1, len(pending)):
        if pending[i].has_higher_priority_than(pending[best_index]):
            best_index = i
    return pending.pop(best_index)

# Đo thời gian Heap (qua đúng hàm MC2 của engine)
def benchmark_heap(engine):
    start = time.perf_counter()
    for _ in range(POP_COUNT):
        engine.get_next_urgent_order()
    return time.perf_counter() - start

# Đo thời gian Linear Search
def benchmark_linear(pending):
    start = time.perf_counter()
    for _ in range(POP_COUNT):
        linear_pop_highest(pending)
    return time.perf_counter() - start

# Kiểm tra hai phương pháp lấy ra cùng một chuỗi đơn
def verify_correctness(orders):
    engine = build_engine(orders)
    pending = list(orders)
    for i in range(POP_COUNT):
        heap_order, message = engine.get_next_urgent_order()
        linear_order = linear_pop_highest(pending)
        if heap_order is not linear_order:
            raise AssertionError(
                f"Kết quả không khớp ở lần lấy thứ {i + 1}: "
                f"heap = {heap_order.order_id}, "
                f"linear = {linear_order.order_id}"
            )

def run_benchmark(size):
    print(f"\n===== DATASET: {size:,} ORDERS =====")

    # 1. Khởi tạo dữ liệu
    print("Đang tạo dữ liệu...")
    orders = generate_orders(size)

    # 2. Kiểm tra kết quả trước khi đo
    verify_correctness(orders)
    print("Kiểm tra tính chính xác: PASS")

    # 3. Đo thời gian nhiều lần
    heap_times = []
    linear_times = []
    for run in range(REPEAT_COUNT):
        # Mỗi lượt dựng lại dữ liệu mới (không tính vào thời gian đo)
        engine = build_engine(orders)
        pending = list(orders)
        
        # Đổi thứ tự đo giữa các lượt để giảm ảnh hưởng
        # do thứ tự thực thi.
        if run % 2 == 0:
            heap_time = benchmark_heap(engine)
            linear_time = benchmark_linear(pending)
        else:
            linear_time = benchmark_linear(pending)
            heap_time = benchmark_heap(engine)
        heap_times.append(heap_time)
        linear_times.append(linear_time)
        print(
            f"Run {run + 1}: "
            f"Heap = {heap_time * 1000:.3f} ms | "
            f"Linear Search = {linear_time * 1000:.3f} ms"
        )

    # 4. Tính thời gian trung vị
    heap_median = statistics.median(heap_times)
    linear_median = statistics.median(linear_times)
    speedup = linear_median / heap_median
    print("\n--- KẾT QUẢ ---")
    print(f"Heap:          {heap_median * 1000:.3f} ms")
    print(f"Linear Search: {linear_median * 1000:.3f} ms")
    print(f"Speedup:       {speedup:.2f}x")
    return heap_median, linear_median

def main():
    print("===== MC2 PERFORMANCE BENCHMARK =====")
    print(f"Số lần lấy đơn mỗi lượt: {POP_COUNT}")
    print(f"Số lần đo: {REPEAT_COUNT}")
    results = []
    for size in DATASET_SIZES:
        heap_time, linear_time = run_benchmark(size)
        results.append((size, heap_time, linear_time))

    print("\n===== TỔNG KẾT MC2 =====")
    print(
        f"{'Orders':>12} | "
        f"{'Heap (ms)':>12} | "
        f"{'Linear (ms)':>12} | "
        f"{'Speedup':>10}"
    )
    for size, heap_time, linear_time in results:
        print(
            f"{size:>12,} | "
            f"{heap_time * 1000:>12.3f} | "
            f"{linear_time * 1000:>12.3f} | "
            f"{linear_time / heap_time:>9.2f}x"
        )

if __name__ == "__main__":
    main()
