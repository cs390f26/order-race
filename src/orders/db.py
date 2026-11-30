"""MySQL access. The constructor reads the password from .env and connects."""

import os

import mysql.connector
from dotenv import load_dotenv

HOST = "127.0.0.1"
PORT = 3306
USER = "root"
DATABASE = "order_race"


class DatabaseUnavailableError(Exception):
    """Raised when a query fails after the connection was opened."""


class OrderStorage:
    def __init__(self):
        load_dotenv()
        if "MYSQL_PASSWORD" not in os.environ:
            raise RuntimeError("Missing MYSQL_PASSWORD in the environment / .env")
        try:
            self._connection = mysql.connector.connect(
                host=HOST,
                port=PORT,
                user=USER,
                password=os.environ["MYSQL_PASSWORD"],
                database=DATABASE,
                autocommit=False,
                charset="utf8mb4",
                connection_timeout=5,
            )
        except mysql.connector.Error as exc:
            raise RuntimeError(
                "Database not reachable. Is MySQL running, and has "
                "resetdb been run? "
                f"Details: {exc}"
            ) from exc

    def _cursor(self):
        try:
            return self._connection.cursor(buffered=True)
        except mysql.connector.Error as exc:
            raise DatabaseUnavailableError(str(exc)) from exc

    def get_available(self) -> int:
        cursor = self._cursor()
        try:
            cursor.execute("SELECT available FROM stock")
            row = cursor.fetchone()
            self._connection.commit()
        except mysql.connector.Error as exc:
            self._connection.rollback()
            raise DatabaseUnavailableError(str(exc)) from exc
        finally:
            cursor.close()
        if row is None:
            raise DatabaseUnavailableError("stock has no row")
        return int(row[0])

    def decrement(self, qty: int) -> int:
        """Subtract qty from the stock row and return the count after this update."""
        cursor = self._cursor()
        try:
            cursor.execute(
                "UPDATE stock SET available = available - %s",
                (qty,),
            )
            cursor.execute("SELECT available FROM stock")
            row = cursor.fetchone()
            self._connection.commit()
        except mysql.connector.Error as exc:
            self._connection.rollback()
            raise DatabaseUnavailableError(str(exc)) from exc
        finally:
            cursor.close()
        if row is None:
            raise DatabaseUnavailableError("stock has no row")
        return int(row[0])

    def insert_order(self, name: str, qty: int) -> int:
        cursor = self._cursor()
        try:
            cursor.execute(
                "INSERT INTO orders (name, qty) VALUES (%s, %s)",
                (name, qty),
            )
            order_id = int(cursor.lastrowid)
            self._connection.commit()
        except mysql.connector.Error as exc:
            self._connection.rollback()
            raise DatabaseUnavailableError(str(exc)) from exc
        finally:
            cursor.close()
        return order_id

    def list_orders(self) -> list[dict]:
        cursor = self._cursor()
        try:
            cursor.execute("SELECT id, name, qty FROM orders ORDER BY id")
            rows = cursor.fetchall()
            self._connection.commit()
        except mysql.connector.Error as exc:
            self._connection.rollback()
            raise DatabaseUnavailableError(str(exc)) from exc
        finally:
            cursor.close()
        return [
            {"id": int(order_id), "name": name, "qty": int(qty)}
            for order_id, name, qty in rows
        ]

    def reset(self, available: int) -> None:
        """Replace stock with one row and remove every order."""
        cursor = self._cursor()
        try:
            cursor.execute("DELETE FROM orders")
            cursor.execute("ALTER TABLE orders AUTO_INCREMENT = 1")
            cursor.execute("DELETE FROM stock")
            cursor.execute(
                "INSERT INTO stock (available) VALUES (%s)",
                (available,),
            )
            self._connection.commit()
        except mysql.connector.Error as exc:
            self._connection.rollback()
            raise DatabaseUnavailableError(str(exc)) from exc
        finally:
            cursor.close()
