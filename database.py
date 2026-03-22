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

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS task_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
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

    conn.commit()
    conn.close()


def save_task_history(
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
        task_type, file_name, original_count, processed_count, removed_count,
        score_before, score_after, level_before, level_after, output_file
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        task_type, file_name, original_count, processed_count, removed_count,
        score_before, score_after, level_before, level_after, output_file
    ))

    conn.commit()
    conn.close()


def get_all_history():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT * FROM task_history
    ORDER BY created_at DESC
    """)

    rows = cursor.fetchall()
    conn.close()
    return rows