"""
SQLite Database for logging campus cravings and powering the leaderboard.

Tables:
  - results: stores every quiz completion
  - leaderboard: aggregated top cravings (updated via trigger or query)
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cravings.db")


def get_connection():
    """Get a database connection with Row factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initialize the database tables.
    
    Creates:
      - results: individual quiz logs
      - (leaderboard is a VIEW, not a table — computed on query)
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            combo TEXT NOT NULL,
            mood TEXT,
            timestamp TEXT NOT NULL DEFAULT (datetime('now')),
            campus TEXT DEFAULT 'General'
        )
    """)

    # Create a view for the leaderboard — top combos ranked by frequency
    cursor.execute("""
        CREATE VIEW IF NOT EXISTS leaderboard AS
        SELECT 
            combo,
            mood,
            COUNT(*) as count,
            MIN(timestamp) as first_requested,
            MAX(timestamp) as last_requested
        FROM results
        GROUP BY combo, mood
        ORDER BY count DESC
        LIMIT 20
    """)

    conn.commit()
    conn.close()


def log_craving(combo: str, mood: str = "unknown", campus: str = "General"):
    """
    Log a craving result to the database.
    
    Args:
        combo: The food recommendation (e.g., "Cutting Chai + Bun Maska")
        mood: User's selected mood category
        campus: Campus identifier for filtering
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO results (combo, mood, campus) VALUES (?, ?, ?)",
        (combo, mood, campus)
    )
    conn.commit()
    conn.close()


def get_leaderboard(limit: int = 10) -> list:
    """
    Get the top cravings from the leaderboard view.
    
    Args:
        limit: Number of top results to return
    
    Returns:
        List of dicts with combo, mood, count, first_requested, last_requested
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"SELECT * FROM leaderboard ORDER BY count DESC LIMIT ?", (limit,))
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return results


def get_total_count() -> int:
    """Get total number of cravings logged."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as total FROM results")
    total = cursor.fetchone()["total"]
    conn.close()
    return total


def get_mood_distribution() -> list:
    """Get breakdown of cravings by mood category."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT mood, COUNT(*) as count 
        FROM results 
        GROUP BY mood 
        ORDER BY count DESC
    """)
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return results