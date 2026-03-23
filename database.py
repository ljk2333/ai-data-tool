import os
import sqlite3

DB_DIR = "instance"
DB_PATH = os.path.join(DB_DIR, "data_quality.db")


def get_connection():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # 用户表
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 任务历史表（新建时直接带 user_id）
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS task_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        task_type TEXT NOT NULL,
        file_name TEXT NOT NULL,
        original_count INTEGER,
        processed_count INTEGER,
        removed_count INTEGER,
        score_before REAL,
        score_after REAL,
        level_before TEXT,
        level_after TEXT,
        output_file TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # 兼容旧表：如果老表没有 user_id，则补一列
    cursor.execute("PRAGMA table_info(task_history)")
    columns = [row["name"] for row in cursor.fetchall()]
    if "user_id" not in columns:
        cursor.execute("ALTER TABLE task_history ADD COLUMN user_id INTEGER")

    conn.commit()
    conn.close()


def create_user(username, password_hash):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        (username, password_hash)
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return user_id


def get_user_by_username(username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    return user


def save_task_history(
    user_id,
    task_type,
    file_name,
    original_count,
    processed_count,
    removed_count,
    score_before,
    score_after,
    level_before,
    level_after,
    output_file
):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO task_history (
        user_id, task_type, file_name, original_count, processed_count, removed_count,
        score_before, score_after, level_before, level_after, output_file
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id, task_type, file_name, original_count, processed_count, removed_count,
        score_before, score_after, level_before, level_after, output_file
    ))

    conn.commit()
    conn.close()


def get_user_history(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM task_history
    WHERE user_id = ?
    ORDER BY created_at DESC
    """, (user_id,))

    rows = cursor.fetchall()
    conn.close()
    return rows


def get_user_history_record(record_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM task_history
    WHERE id = ? AND user_id = ?
    """, (record_id, user_id))

    row = cursor.fetchone()
    conn.close()
    return row


def delete_user_history(record_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    DELETE FROM task_history
    WHERE id = ? AND user_id = ?
    """, (record_id, user_id))

    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def user_can_access_output(user_id, output_file):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 1 FROM task_history
    WHERE user_id = ? AND output_file = ?
    LIMIT 1
    """, (user_id, output_file))

    row = cursor.fetchone()
    conn.close()
    return row is not None