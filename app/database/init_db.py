"""this is the init py file which runs automatically the first time the package (or anything inside it) is imported,"""
from pathlib import Path

from app.database.connection import get_connection


SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def initialize_database():

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection() as connection:

        connection.execute(schema)

    print("Database schema initialized successfully!")


if __name__ == "__main__":
    initialize_database()