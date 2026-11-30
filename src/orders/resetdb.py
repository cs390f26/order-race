"""Create the database and tables, then set stock to one row and delete every order.

Usage: resetdb <available>
"""

import os
import sys
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

from orders.db import DATABASE, HOST, PORT, USER, OrderStorage

SCHEMA = Path(__file__).resolve().parents[2] / "schema.sql"


def main() -> None:
    try:
        if len(sys.argv) != 2:
            print("Usage: resetdb <available>", file=sys.stderr)
            sys.exit(1)
        try:
            available = int(sys.argv[1])
        except ValueError:
            print("available must be an integer", file=sys.stderr)
            sys.exit(1)
        if available < 0:
            print("available must be >= 0", file=sys.stderr)
            sys.exit(1)

        load_dotenv()
        if "MYSQL_PASSWORD" not in os.environ:
            raise RuntimeError("Missing MYSQL_PASSWORD in the environment / .env")
        password = os.environ["MYSQL_PASSWORD"]

        server = mysql.connector.connect(
            host=HOST,
            port=PORT,
            user=USER,
            password=password,
            connection_timeout=5,
        )
        cursor = server.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DATABASE}`")
        server.close()

        connection = mysql.connector.connect(
            host=HOST,
            port=PORT,
            user=USER,
            password=password,
            database=DATABASE,
            connection_timeout=5,
        )
        cursor = connection.cursor()
        for statement in SCHEMA.read_text().split(";"):
            statement = statement.strip()
            if statement:
                cursor.execute(statement)
        connection.commit()
        connection.close()

        OrderStorage().reset(available)
        print(f"available={available} orders=0")
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
