import os
import time
from flask import Flask, jsonify, render_template, request

from dsa_core.engine import WarehouseEngine
from dsa_core.models import Order
from dsa_core.recent_and_undo import RecentProductTracker, StockUndoManager
from persistence.csv_storage import CsvStorage

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.csv")
BATCHES_FILE = os.path.join(BASE_DIR, "batches.csv")

engine = WarehouseEngine(recent_limit=20)


def init_data():
    if os.path.exists(PRODUCTS_FILE) or os.path.exists(BATCHES_FILE):
        CsvStorage.load_products_and_batches(PRODUCTS_FILE, BATCHES_FILE, engine)
        # Đặt lại SC2/SC3 sau khi nạp dữ liệu cũ từ CSV
        engine.recent_tracker = RecentProductTracker(20)
        engine.undo_manager = StockUndoManager()
    else:
        engine.register_product("SP01", "Nước tẩy trang Bioderma 500ml", "Dược mỹ phẩm")
        engine.import_batch("LO-01", "SP01", 1001, 10)
        engine.import_batch("LO-02", "SP01", 1002, 20)

    engine.add_order(
        Order("DH01", [("SP01", 5)], created_time=10, deadline_time=60, priority_level=3)
    )
    sample_orders = [
        Order("DH01", [("SP01", 5)], created_time=10, deadline_time=60, priority_level=3),
        Order("DH02", [("SP02", 4), ("SP05", 2)], created_time=12, deadline_time=45, priority_level=3),
        Order("DH03", [("SP03", 3)], created_time=8, deadline_time=60, priority_level=3),
        Order("DH04", [("SP04", 2)], created_time=10, deadline_time=60, priority_level=3),
        Order("DH05", [("SP06", 3), ("SP10", 1)], created_time=5, deadline_time=90, priority_level=2),
        Order("DH06", [("SP07", 2)], created_time=20, deadline_time=80, priority_level=2),
        Order("DH07", [("SP08", 5), ("SP09", 2)], created_time=15, deadline_time=90, priority_level=2),
        Order("DH08", [("SP11", 4)], created_time=1, deadline_time=120, priority_level=1),
        Order("DH09", [("SP14", 2), ("SP15", 2)], created_time=30, deadline_time=110, priority_level=1),
        Order("DH10", [("SP24", 1)], created_time=1, deadline_time=120, priority_level=1),
    ]
    for order in sample_orders:
        engine.add_order(order)
    


def serialize_product(prod):
    batches = []
    curr = prod.batches.head if prod.batches else None
    while curr:
        b = curr.batch
        batches.append({
            "batch_id": b.batch_id,
            "import_time": b.import_time,
            "qty": b.qty,
        })
        curr = curr.next
    return {
        "product_id": prod.product_id,
        "name": prod.name,
        "description": prod.description,
        "total_stock": prod.total_stock,
        "batches": batches,
    }


def serialize_order(order):
    return {
        "order_id": order.order_id,
        "items": order.items,
        "created_time": order.created_time,
        "deadline_time": order.deadline_time,
        "priority_level": order.priority_level,
        "status": order.status,
    }


init_data()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/overview", methods=["GET"])
def api_overview():
    products = sorted(
        (serialize_product(p) for p in engine.products.values()),
        key=lambda x: x["product_id"],
    )
    orders = sorted(
        engine.orders_by_id.values(),
        key=lambda o: (
            0 if o.status == "Đang chờ xử lý" else 1,
            -o.priority_level,
            o.deadline_time,
            o.created_time,
            o.order_id,
        ),
    )

    last_action = engine.undo_manager.last_action
    undo_info = None
    if last_action is not None:
        undo_info = {
            "type": last_action.action_type,
            "product_id": last_action.product_id,
            "qty": last_action.quantity_changed,
        }

    return jsonify({
        "products": products,
        "orders": [serialize_order(o) for o in orders],
        "recent": engine.get_recent_products(),
        "undo": undo_info,
    })


@app.route("/api/lookup/<path:product_id>", methods=["GET"])
def api_lookup(product_id):
    prod, msg = engine.lookup_product(product_id)
    if prod is None:
        return jsonify({"ok": False, "message": msg, "product": None}), 404
    return jsonify({"ok": True, "message": msg, "product": serialize_product(prod)})


@app.route("/api/products", methods=["POST"])
def api_register_product():
    data = request.get_json(silent=True) or {}
    pid = data.get("product_id", "")
    name = str(data.get("name", "")).strip()
    desc = str(data.get("description", "")).strip()
    if not name:
        return jsonify({"ok": False, "message": "Tên sản phẩm không được rỗng."}), 400
    try:
        created = engine.register_product(pid, name, desc)
    except ValueError as err:
        return jsonify({"ok": False, "message": str(err)}), 400
    if not created:
        return jsonify({"ok": False, "message": "Mã sản phẩm đã tồn tại."}), 409
    return jsonify({"ok": True, "message": f"Đã thêm sản phẩm {pid.strip().upper()}."})


@app.route("/api/import", methods=["POST"])
def api_import():
    data = request.get_json(silent=True) or {}
    try:
        raw_time = data.get("import_time")
        import_time = int(raw_time) if raw_time not in (None, "") else int(time.time())
        qty = int(data.get("qty"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "Thời điểm nhập và số lượng phải là số nguyên."}), 400

    ok, msg = engine.import_batch(
        data.get("batch_id", ""),
        data.get("product_id", ""),
        import_time,
        qty,
    )
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)


@app.route("/api/export", methods=["POST"])
def api_export():
    data = request.get_json(silent=True) or {}
    try:
        qty = int(data.get("qty"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "message": "Số lượng xuất phải là số nguyên."}), 400

    ok, summary, msg = engine.export_product_fifo(data.get("product_id", ""), qty)
    return jsonify({"ok": ok, "summary": summary, "message": msg}), (200 if ok else 400)


@app.route("/api/undo", methods=["POST"])
def api_undo():
    ok, msg = engine.undo_last_stock_update()
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)


@app.route("/api/orders", methods=["POST"])
def api_add_order():
    data = request.get_json(silent=True) or {}
    order_id = str(data.get("order_id", "")).strip()
    raw_items = str(data.get("items", "")).strip()
    if not order_id or not raw_items:
        return jsonify({"ok": False, "message": "Thiếu mã đơn hoặc danh sách sản phẩm."}), 400

    try:
        created_time = int(data.get("created_time"))
        deadline_time = int(data.get("deadline_time"))
        priority_level = int(data.get("priority_level"))
        if priority_level not in (1, 2, 3):
            raise ValueError("Mức ưu tiên phải là 1, 2 hoặc 3.")

        items = []
        for part in raw_items.split(","):
            pid_str, qty_str = part.strip().split(":")
            qty = int(qty_str.strip())
            if qty <= 0:
                raise ValueError("Số lượng trong đơn phải dương.")
            items.append((pid_str.strip(), qty))
    except (TypeError, ValueError):
        return jsonify({
            "ok": False,
            "message": "Dữ liệu đơn chưa hợp lệ (định dạng sản phẩm: SP01:2, SP02:5; các mốc thời gian là số nguyên).",
        }), 400

    order = Order(order_id, items, created_time, deadline_time, priority_level)
    ok, msg = engine.add_order(order)
    return jsonify({"ok": ok, "message": msg}), (200 if ok else 400)


@app.route("/api/orders/next", methods=["POST"])
def api_next_order():
    order, msg = engine.get_next_urgent_order()
    if order is None:
        return jsonify({"ok": False, "message": msg, "order": None}), 404
    return jsonify({"ok": True, "message": msg, "order": serialize_order(order)})


@app.route("/api/save", methods=["POST"])
def api_save():
    CsvStorage.save_products_and_batches(PRODUCTS_FILE, BATCHES_FILE, engine)
    return jsonify({"ok": True, "message": "Đã lưu products.csv và batches.csv."})


if __name__ == "__main__":
    app.run(debug=True, port=5000)