
import sqlite3
import os


# Database file location
DATABASE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "database",
    "file_explorer.db"
)


def connect_db():
    """Connect to the SQLite database."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Create or update the required database tables."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        # Files table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                size INTEGER DEFAULT 0,
                file_type TEXT,
                file_hash TEXT,
                date_scanned TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Folders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS folders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT NOT NULL UNIQUE,
                parent_path TEXT
            )
        """)

        # Update older databases if file_hash column is missing
        cursor.execute("PRAGMA table_info(files)")
        columns = [row["name"] for row in cursor.fetchall()]

        if "file_hash" not in columns:
            cursor.execute(
                "ALTER TABLE files ADD COLUMN file_hash TEXT"
            )

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def save_scan_results(scan_results):
    """Save scanned files and folders into the database."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        # Save folders
        for folder in scan_results["folders"]:
            parent_path = os.path.dirname(folder["path"])

            cursor.execute("""
                INSERT INTO folders (name, path, parent_path)
                VALUES (?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    name = excluded.name,
                    parent_path = excluded.parent_path
            """, (
                folder["name"],
                folder["path"],
                parent_path
            ))

        # Save files
        for file in scan_results["files"]:
            cursor.execute("""
                INSERT INTO files (
                    name, path, size, file_type, file_hash
                )
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(path) DO UPDATE SET
                    name = excluded.name,
                    size = excluded.size,
                    file_type = excluded.file_type,
                    file_hash = excluded.file_hash,
                    date_scanned = CURRENT_TIMESTAMP
            """, (
                file["name"],
                file["path"],
                file["size"],
                file["type"],
                file.get("hash")
            ))

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_all_files():
    """Retrieve all saved files."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM files ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def get_all_folders():
    """Retrieve all saved folders."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT * FROM folders ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


def get_duplicate_files():
    """Retrieve files that share the same SHA-256 hash."""

    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT file_hash, COUNT(*) AS total_copies
            FROM files
            WHERE file_hash IS NOT NULL
            GROUP BY file_hash
            HAVING COUNT(*) > 1
        """)

        duplicate_groups = []

        for group in cursor.fetchall():
            cursor.execute("""
                SELECT * FROM files
                WHERE file_hash = ?
                ORDER BY name
            """, (group["file_hash"],))

            duplicate_groups.append({
                "hash": group["file_hash"],
                "count": group["total_copies"],
                "files": [
                    dict(row) for row in cursor.fetchall()
                ]
            })

        return duplicate_groups

    finally:
        connection.close()
