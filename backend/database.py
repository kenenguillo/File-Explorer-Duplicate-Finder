
import sqlite3
import os
import hashlib
from datetime import datetime, timedelta, timezone


DATABASE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "database",
    "file_explorer.db"
)


def connect_db():
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    connection = connect_db()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("PRAGMA table_info(files)")
        file_columns = [row["name"] for row in cursor.fetchall()]

        cursor.execute("PRAGMA table_info(folders)")
        folder_columns = [row["name"] for row in cursor.fetchall()]

        if file_columns and "user_id" not in file_columns:
            cursor.execute("ALTER TABLE files RENAME TO files_old")

            cursor.execute("""
                CREATE TABLE files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    size INTEGER DEFAULT 0,
                    file_type TEXT,
                    file_hash TEXT,
                    date_scanned TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, path),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

            old_columns = [
                row["name"]
                for row in cursor.execute(
                    "PRAGMA table_info(files_old)"
                ).fetchall()
            ]

            hash_column = (
                "file_hash" if "file_hash" in old_columns else "NULL"
            )

            date_column = (
                "date_scanned"
                if "date_scanned" in old_columns
                else "CURRENT_TIMESTAMP"
            )

            cursor.execute(f"""
                INSERT INTO files (
                    id, user_id, name, path, size,
                    file_type, file_hash, date_scanned
                )
                SELECT
                    id, NULL, name, path, size,
                    file_type, {hash_column}, {date_column}
                FROM files_old
            """)

            cursor.execute("DROP TABLE files_old")

        elif not file_columns:
            cursor.execute("""
                CREATE TABLE files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    size INTEGER DEFAULT 0,
                    file_type TEXT,
                    file_hash TEXT,
                    date_scanned TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, path),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

        if folder_columns and "user_id" not in folder_columns:
            cursor.execute("ALTER TABLE folders RENAME TO folders_old")

            cursor.execute("""
                CREATE TABLE folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    parent_path TEXT,
                    UNIQUE(user_id, path),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                INSERT INTO folders (
                    id, user_id, name, path, parent_path
                )
                SELECT id, NULL, name, path, parent_path
                FROM folders_old
            """)

            cursor.execute("DROP TABLE folders_old")

        elif not folder_columns:
            cursor.execute("""
                CREATE TABLE folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    parent_path TEXT,
                    UNIQUE(user_id, path),
                    FOREIGN KEY (user_id) REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        # NEW: Store every scan separately.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                scanned_path TEXT NOT NULL,
                total_files INTEGER DEFAULT 0,
                total_folders INTEGER DEFAULT 0,
                total_duplicate_groups INTEGER DEFAULT 0,
                total_tree_nodes INTEGER DEFAULT 0,
                scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_files_user_id
            ON files(user_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_folders_user_id
            ON folders(user_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_files_hash
            ON files(user_id, file_hash)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_reset_token_hash
            ON password_reset_tokens(token_hash)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_scan_history_user
            ON scan_history(user_id, scanned_at)
        """)

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# USER ACCOUNT FUNCTIONS
# ==========================================

def create_user(name, email, password_hash):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO users (name, email, password_hash)
            VALUES (?, ?, ?)
        """, (name, email.strip().lower(), password_hash))

        connection.commit()
        return cursor.lastrowid

    except sqlite3.IntegrityError:
        connection.rollback()
        return None

    finally:
        connection.close()


def get_user_by_email(email):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT * FROM users WHERE email = ?
        """, (email.strip().lower(),))

        row = cursor.fetchone()
        return dict(row) if row else None

    finally:
        connection.close()


def get_user_by_id(user_id):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, email, created_at
            FROM users WHERE id = ?
        """, (user_id,))

        row = cursor.fetchone()
        return dict(row) if row else None

    finally:
        connection.close()


def get_user_by_id_with_password(user_id):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, name, email, password_hash, created_at
            FROM users WHERE id = ?
        """, (user_id,))

        row = cursor.fetchone()
        return dict(row) if row else None

    finally:
        connection.close()


def update_user_password(user_id, password_hash):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE users SET password_hash = ?
            WHERE id = ?
        """, (password_hash, user_id))

        if cursor.rowcount == 0:
            connection.rollback()
            return False

        cursor.execute("""
            DELETE FROM password_reset_tokens WHERE user_id = ?
        """, (user_id,))

        connection.commit()
        return True

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# PASSWORD RESET FUNCTIONS
# ==========================================

def hash_reset_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_password_reset_token(user_id, token, expires_in_minutes=30):
    token_hash = hash_reset_token(token)

    expires_at = (
        datetime.now(timezone.utc)
        + timedelta(minutes=expires_in_minutes)
    ).isoformat()

    connection = connect_db()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM password_reset_tokens WHERE user_id = ?
        """, (user_id,))

        cursor.execute("""
            INSERT INTO password_reset_tokens (
                user_id, token_hash, expires_at
            )
            VALUES (?, ?, ?)
        """, (user_id, token_hash, expires_at))

        connection.commit()
        return True

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_valid_password_reset_token(token):
    token_hash = hash_reset_token(token)
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT user_id, expires_at
            FROM password_reset_tokens
            WHERE token_hash = ?
        """, (token_hash,))

        row = cursor.fetchone()

        if not row:
            return None

        expires_at = datetime.fromisoformat(row["expires_at"])

        if expires_at <= datetime.now(timezone.utc):
            cursor.execute("""
                DELETE FROM password_reset_tokens
                WHERE token_hash = ?
            """, (token_hash,))

            connection.commit()
            return None

        return row["user_id"]

    finally:
        connection.close()


# ==========================================
# SCAN RESULT FUNCTIONS
# ==========================================

def save_scan_results(scan_results, user_id=None):
    connection = connect_db()
    cursor = connection.cursor()

    try:
        # Replace the current file and folder listing.
        cursor.execute(
            "DELETE FROM files WHERE user_id IS ?",
            (user_id,)
        )

        cursor.execute(
            "DELETE FROM folders WHERE user_id IS ?",
            (user_id,)
        )

        for folder in scan_results["folders"]:
            parent_path = os.path.dirname(folder["path"])

            cursor.execute("""
                INSERT INTO folders (
                    user_id, name, path, parent_path
                )
                VALUES (?, ?, ?, ?)
            """, (
                user_id,
                folder["name"],
                folder["path"],
                parent_path
            ))

        for file in scan_results["files"]:
            cursor.execute("""
                INSERT INTO files (
                    user_id, name, path, size, file_type, file_hash
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                user_id,
                file["name"],
                file["path"],
                file["size"],
                file["type"],
                file.get("hash")
            ))

        # NEW: Add a permanent history record for this scan.
        cursor.execute("""
            INSERT INTO scan_history (
                user_id,
                scanned_path,
                total_files,
                total_folders,
                total_duplicate_groups,
                total_tree_nodes
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            str(scan_results.get("root", "Unknown")),
            scan_results.get("total_files", 0),
            scan_results.get("total_folders", 0),
            scan_results.get("total_duplicate_groups", 0),
            scan_results.get("total_tree_nodes", 0)
        ))

        connection.commit()

    except sqlite3.Error:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_scan_history(user_id, limit=100):
    """Return the most recent scans belonging to one user."""

    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT
                id,
                scanned_path,
                total_files,
                total_folders,
                total_duplicate_groups,
                total_tree_nodes,
                scanned_at
            FROM scan_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (user_id, limit))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_all_files(user_id=None):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT * FROM files
            WHERE user_id IS ?
            ORDER BY name
        """, (user_id,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_all_folders(user_id=None):
    connection = connect_db()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT * FROM folders
            WHERE user_id IS ?
            ORDER BY name
        """, (user_id,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def get_duplicate_files(user_id=None):
    connection = connect_db()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT file_hash, COUNT(*) AS total_copies
            FROM files
            WHERE user_id IS ?
              AND file_hash IS NOT NULL
              AND size > 0
            GROUP BY file_hash
            HAVING COUNT(*) > 1
        """, (user_id,))

        duplicate_groups = []

        for group in cursor.fetchall():
            cursor.execute("""
                SELECT * FROM files
                WHERE user_id IS ?
                  AND file_hash = ?
                  AND size > 0
                ORDER BY name
            """, (user_id, group["file_hash"]))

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
