from app.database.connection import get_connection


def test_connection():

    with get_connection() as connection:

        result = connection.execute(
            """
            SELECT
                current_database() AS database,
                extversion AS pgvector_version
            FROM pg_extension
            WHERE extname = 'vector'
            """
        ).fetchone()

        print("Database connected successfully!")
        print(result)


if __name__ == "__main__":
    test_connection()