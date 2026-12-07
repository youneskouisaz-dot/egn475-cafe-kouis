import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


DEVELOPMENT_STAFF_USERNAME = "staff"
DEVELOPMENT_STAFF_PASSWORD = "dev-staff-password"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    database = g.pop("db", None)

    if database is not None:
        database.close()


def init_db():
    with current_app.open_resource("schema.sql") as schema_file:
        get_db().executescript(schema_file.read().decode("utf8"))
    database = get_db()
    database.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        (
            DEVELOPMENT_STAFF_USERNAME,
            generate_password_hash(DEVELOPMENT_STAFF_PASSWORD, method="scrypt"),
            "staff",
        ),
    )
    database.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("Initialized the database.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
