"""Order rules. The check, the decrement, and the insert are three separate calls."""

import time

from orders.db import DatabaseUnavailableError, OrderStorage

def _log(line: str) -> None:
    with open("orders.log", "a") as handle:
        handle.write(line + "\n")


class ValidationError(Exception):
    """Raised when the name or quantity is not usable."""


class SoldOutError(Exception):
    """Raised when the stock check says the quantity is not available."""

    def __init__(self, available: int):
        self.available = available
        super().__init__(f"Only {available} available")


class ServiceUnavailableError(Exception):
    """Raised when the database cannot be reached."""


class OrderApp:
    # Seconds between the stock check and the decrement.
    # 0 for the undelayed class click. 1 for the overlapping click.
    # Restart gunicorn after changing this.
    ORDER_DELAY_SECONDS = 5

    def __init__(self, storage: OrderStorage):
        self._storage = storage

    def available(self) -> int:
        try:
            return self._storage.get_available()
        except DatabaseUnavailableError as exc:
            raise ServiceUnavailableError("database not reachable") from exc

    def orders(self) -> list[dict]:
        try:
            return self._storage.list_orders()
        except DatabaseUnavailableError as exc:
            raise ServiceUnavailableError("database not reachable") from exc

    def place_order(self, name: object, qty: object) -> dict:
        """Check the count, pause, decrement it, and insert the order."""
        try:
            name = _clean_name(name)
            qty = _clean_qty(qty)
            _log(f"{name}: ordering {qty}")
            available = self._storage.get_available()
            _log(f"{name}: {available} available")
            if qty > available:
                _log(f"{name}: rejected")
                raise SoldOutError(available)
            _log(f"{name}: accepted")
            time.sleep(self.ORDER_DELAY_SECONDS)
            available_after = self._storage.decrement(qty)
            _log(f"{name}: decremented, {available_after} available")
            order_id = self._storage.insert_order(name, qty)
            _log(f"{name}: inserted order {order_id}")
            return {"id": order_id, "name": name, "qty": qty}
        except DatabaseUnavailableError as exc:
            raise ServiceUnavailableError("database not reachable") from exc


def _clean_name(name: object) -> str:
    if not isinstance(name, str) or not name.strip():
        raise ValidationError("name is required")
    cleaned = name.strip()
    if len(cleaned) > 64:
        raise ValidationError("name must be at most 64 characters")
    return cleaned


def _clean_qty(qty: object) -> int:
    if isinstance(qty, bool) or not isinstance(qty, int) or qty < 1:
        raise ValidationError("qty must be a positive integer")
    return qty
