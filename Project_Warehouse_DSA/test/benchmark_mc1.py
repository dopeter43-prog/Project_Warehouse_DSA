
import os
import sys
import time
import random
import statistics

sys.path.append(
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

from dsa_core.engine import WarehouseEngine
from dsa_core.hash_table import CustomHashTable


# Cấu hình benchmark
DATASET_SIZES = [10_000, 100_000]
QUERY_COUNT = 200
REPEAT_COUNT = 5


# Cách 1: Linear Search
def linear_search(products, product_id):
    key = CustomHashTable.normalize_key(product_id)

    if not key:
        return None

    for product in products:
        if product.product_id == key:
            return product

    return None


# Tạo danh sách truy vấn giống nhau cho cả hai phương pháp
def generate_queries(size):
    rng = random.Random(42)
    queries = []

    for i in range(QUERY_COUNT):
        if i % 5 == 0:
            # 20% truy vấn mã không tồn tại
            queries.append(f"NOT_FOUND_{i}")
        else:
            # 80% truy vấn mã tồn tại
            index = rng.randrange(size)
            queries.append(f"SP{index:06d}")

    return queries


# Đo thời gian Hash Table
def benchmark_hash_table(engine, queries):
    start = time.perf_counter()

    for query in queries:
        engine.products.get(query)

    return time.perf_counter() - start


# Đo thời gian Linear Search
def benchmark_linear(products, queries):
    start = time.perf_counter()

    for query in queries:
        linear_search(products, query)

    return time.perf_counter() - start


# Kiểm tra hai phương pháp trả về cùng kết quả
def verify_correctness(engine, products, queries):
    for query in queries:
        hash_result = engine.products.get(query)
        linear_result = linear_search(products, query)

        if hash_result != linear_result:
            raise AssertionError(
                f"Kết quả không khớp tại mã: {query}"
            )


def run_benchmark(size):
    print(f"\n===== DATASET: {size:,} PRODUCTS =====")

    # 1. Khởi tạo dữ liệu
    engine = WarehouseEngine()
    print("Đang tạo dữ liệu...")

    for i in range(size):
        product_id = f"SP{i:06d}"

        engine.register_product(
            product_id,
            f"Product {i}",
            "Benchmark"
        )

    # Lấy cùng tập sản phẩm để Linear Search sử dụng
    products = engine.products.values()

    # 2. Tạo truy vấn
    queries = generate_queries(size)

    # 3. Kiểm tra kết quả trước khi đo
    verify_correctness(engine, products, queries)
    print("Kiểm tra tính chính xác: PASS")

    # 4. Đo thời gian nhiều lần
    hash_times = []
    linear_times = []

    for run in range(REPEAT_COUNT):
        # Đổi thứ tự đo giữa các lượt để giảm ảnh hưởng
        # do thứ tự thực thi.
        if run % 2 == 0:
            hash_time = benchmark_hash_table(engine, queries)
            linear_time = benchmark_linear(products, queries)
        else:
            linear_time = benchmark_linear(products, queries)
            hash_time = benchmark_hash_table(engine, queries)

        hash_times.append(hash_time)
        linear_times.append(linear_time)

        print(
            f"Run {run + 1}: "
            f"Hash Table = {hash_time * 1000:.3f} ms | "
            f"Linear Search = {linear_time * 1000:.3f} ms"
        )

    # 5. Tính thời gian trung vị
    hash_median = statistics.median(hash_times)
    linear_median = statistics.median(linear_times)

    speedup = linear_median / hash_median

    print("\n--- KẾT QUẢ ---")
    print(f"Hash Table:    {hash_median * 1000:.3f} ms")
    print(f"Linear Search: {linear_median * 1000:.3f} ms")
    print(f"Speedup:       {speedup:.2f}x")

    return hash_median, linear_median


def main():
    print("===== MC1 PERFORMANCE BENCHMARK =====")
    print(f"Số truy vấn mỗi lượt: {QUERY_COUNT}")
    print(f"Số lần đo: {REPEAT_COUNT}")

    results = []

    for size in DATASET_SIZES:
        hash_time, linear_time = run_benchmark(size)
        results.append((size, hash_time, linear_time))

    print("\n===== TỔNG KẾT MC1 =====")
    print(
        f"{'Products':>12} | "
        f"{'Hash (ms)':>12} | "
        f"{'Linear (ms)':>12} | "
        f"{'Speedup':>10}"
    )

    for size, hash_time, linear_time in results:
        print(
            f"{size:>12,} | "
            f"{hash_time * 1000:>12.3f} | "
            f"{linear_time * 1000:>12.3f} | "
            f"{linear_time / hash_time:>9.2f}x"
        )


if __name__ == "__main__":
    main()
