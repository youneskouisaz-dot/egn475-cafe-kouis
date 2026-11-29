import argparse
import sqlite3
from pathlib import Path


STATUS_MAP = {
    "pending": "received",
    "received": "received",
    "preparing": "preparing",
    "ready": "ready",
    "picked up": "picked up",
    "completed": "picked up",
}


def migrate(database_path):
    database_path = Path(database_path)
    if not database_path.is_file():
        raise FileNotFoundError(f"Database does not exist: {database_path}")

    database_uri = f"{database_path.resolve().as_uri()}?mode=rw"
    connection = sqlite3.connect(database_uri, uri=True)
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(orders)")
            }
            if not columns:
                raise RuntimeError("The database does not contain an orders table.")
            if "status" not in columns:
                raise RuntimeError("The orders table does not contain a status column.")

            updates = []
            for order_id, status in connection.execute(
                "SELECT id, status FROM orders"
            ):
                if not isinstance(status, str):
                    raise RuntimeError(
                        f"Order #{order_id} has an unsupported status: {status!r}"
                    )

                normalized_status = " ".join(
                    status.strip()
                    .casefold()
                    .replace("_", " ")
                    .replace("-", " ")
                    .split()
                )
                migrated_status = STATUS_MAP.get(normalized_status)
                if migrated_status is None:
                    raise RuntimeError(
                        f"Order #{order_id} has an unsupported status: {status!r}"
                    )
                if migrated_status != status:
                    updates.append((migrated_status, order_id))

            connection.executemany(
                "UPDATE orders SET status = ? WHERE id = ?",
                updates,
            )
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(
        description="Normalize existing Café Calle Ocho order statuses."
    )
    parser.add_argument(
        "database",
        type=Path,
        help="Path to an existing SQLite database; this script never creates a database.",
    )
    args = parser.parse_args()
    migrate(args.database)
    print("Order statuses are ready.")


if __name__ == "__main__":
    main()
