"""HTTP API and the one order page. Both are served by this process."""

import sys

from flask import Flask, jsonify, request

from orders.db import OrderStorage
from orders.store import (
    OrderApp,
    ServiceUnavailableError,
    SoldOutError,
    ValidationError,
)

def _error(code: str, message: str, status: int):
    return jsonify({"error": {"code": code, "message": message}}), status


def create_app(order_app: OrderApp) -> Flask:
    app = Flask(__name__)

    @app.get("/available")
    def available():
        try:
            count = order_app.available()
        except ServiceUnavailableError:
            return jsonify({"status": "unavailable"}), 503
        return jsonify({"available": count}), 200

    @app.get("/orders")
    def list_orders():
        try:
            orders = order_app.orders()
        except ServiceUnavailableError:
            return jsonify({"status": "unavailable"}), 503
        return jsonify({"orders": orders}), 200

    @app.post("/order")
    def place_order():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return _error("BAD_REQUEST", "JSON body required", 400)
        try:
            order = order_app.place_order(body.get("name"), body.get("qty"))
        except ValidationError as exc:
            return _error("BAD_REQUEST", str(exc), 400)
        except SoldOutError as exc:
            return _error("NOT_AVAILABLE", str(exc), 409)
        except ServiceUnavailableError:
            return jsonify({"status": "unavailable"}), 503
        return jsonify(order), 201

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    return app


def launch() -> Flask:
    """Build storage and the Flask app. Gunicorn calls this."""
    return create_app(OrderApp(OrderStorage()))


if __name__ == "__main__":
    try:
        app = launch()
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
    app.run(host="0.0.0.0", port=8000)
