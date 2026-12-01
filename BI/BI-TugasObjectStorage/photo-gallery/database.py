
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "photos.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                tags TEXT,
                category TEXT,
                timestamp TEXT NOT NULL,
                object_key TEXT NOT NULL UNIQUE,
                original_filename TEXT,
                content_type TEXT,
                file_size INTEGER
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_photos_category
            ON photos(category)
        """)

        conn.commit()


def insert_photo(
    title,
    description,
    tags,
    category,
    timestamp,
    object_key,
    original_filename,
    content_type,
    file_size
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO photos (
                title,
                description,
                tags,
                category,
                timestamp,
                object_key,
                original_filename,
                content_type,
                file_size
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title,
            description,
            tags,
            category,
            timestamp,
            object_key,
            original_filename,
            content_type,
            file_size
        ))

        conn.commit()


def search_photos(query="", category="All"):
    sql = """
        SELECT *
        FROM photos
        WHERE (
            title LIKE ?
            OR description LIKE ?
            OR tags LIKE ?
            OR category LIKE ?
        )
    """

    search_term = f"%{query}%"
    params = [search_term] * 4

    if category != "All":
        sql += " AND category = ?"
        params.append(category)

    sql += " ORDER BY timestamp DESC"

    with get_connection() as conn:
        return conn.execute(sql, params).fetchall()


def get_categories():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT DISTINCT category
            FROM photos
            WHERE category IS NOT NULL
            AND category != ''
            ORDER BY category
        """).fetchall()

    return [row["category"] for row in rows]
