import sqlite3
from datetime import datetime, timedelta
from typing import Optional

class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

    def init_schema(self) -> None:
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT NOT NULL,
                signal_type TEXT NOT NULL,
                confidence INTEGER NOT NULL,
                price_at_signal REAL NOT NULL,
                timestamp TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS outcomes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_id INTEGER NOT NULL UNIQUE,
                price_7d REAL,
                price_30d REAL,
                hit_target INTEGER,
                FOREIGN KEY (signal_id) REFERENCES signals(id)
            );
            CREATE TABLE IF NOT EXISTS watchlist (
                ticker TEXT PRIMARY KEY,
                added_date TEXT NOT NULL,
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS universe (
                ticker TEXT PRIMARY KEY,
                added_date TEXT NOT NULL,
                is_sp500 INTEGER NOT NULL DEFAULT 0
            );
        """)
        self.conn.commit()

    def save_signal(self, ticker: str, signal_type: str, confidence: int,
                    price_at_signal: float, timestamp: datetime) -> int:
        cur = self.conn.execute(
            "INSERT INTO signals (ticker, signal_type, confidence, price_at_signal, timestamp) VALUES (?, ?, ?, ?, ?)",
            (ticker, signal_type, confidence, price_at_signal, timestamp.isoformat()),
        )
        self.conn.commit()
        return cur.lastrowid

    def get_recent_signals(self, hours: int = 24) -> list[dict]:
        cutoff = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
        rows = self.conn.execute(
            "SELECT * FROM signals WHERE timestamp >= ? ORDER BY timestamp DESC", (cutoff,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_signals_without_outcomes(self, days_ago: int) -> list[dict]:
        cutoff = (datetime.utcnow() - timedelta(days=days_ago)).isoformat()
        rows = self.conn.execute("""
            SELECT s.* FROM signals s
            LEFT JOIN outcomes o ON s.id = o.signal_id
            WHERE o.signal_id IS NULL AND s.timestamp <= ?
        """, (cutoff,)).fetchall()
        return [dict(r) for r in rows]

    def save_outcome(self, signal_id: int, price_7d: Optional[float],
                     price_30d: Optional[float], hit_target: bool) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO outcomes (signal_id, price_7d, price_30d, hit_target) VALUES (?, ?, ?, ?)",
            (signal_id, price_7d, price_30d, int(hit_target)),
        )
        self.conn.commit()

    def add_to_watchlist(self, ticker: str, notes: str = "") -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO watchlist (ticker, added_date, notes) VALUES (?, ?, ?)",
            (ticker, datetime.utcnow().isoformat(), notes),
        )
        self.conn.commit()

    def remove_from_watchlist(self, ticker: str) -> None:
        self.conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        self.conn.commit()

    def get_watchlist(self) -> dict[str, dict]:
        rows = self.conn.execute("SELECT * FROM watchlist").fetchall()
        return {r["ticker"]: {"added_date": r["added_date"], "notes": r["notes"]} for r in rows}

    def get_accuracy(self) -> dict[str, dict]:
        rows = self.conn.execute("""
            SELECT s.signal_type, COUNT(*) as total, SUM(o.hit_target) as hits
            FROM signals s
            JOIN outcomes o ON s.id = o.signal_id
            WHERE o.hit_target IS NOT NULL
            GROUP BY s.signal_type
        """).fetchall()
        return {r["signal_type"]: {"total": r["total"], "hits": r["hits"] or 0} for r in rows}

    def add_to_universe(self, ticker: str, is_sp500: bool = False) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO universe (ticker, added_date, is_sp500) VALUES (?, ?, ?)",
            (ticker, datetime.utcnow().isoformat(), int(is_sp500)),
        )
        self.conn.commit()

    def remove_from_universe(self, ticker: str) -> None:
        self.conn.execute("DELETE FROM universe WHERE ticker = ?", (ticker,))
        self.conn.commit()

    def get_universe_tickers(self) -> list[str]:
        rows = self.conn.execute("SELECT ticker FROM universe").fetchall()
        return [r["ticker"] for r in rows]

    def get_custom_universe(self) -> list[str]:
        rows = self.conn.execute(
            "SELECT ticker FROM universe WHERE is_sp500 = 0"
        ).fetchall()
        return [r["ticker"] for r in rows]

    def seed_universe(self, tickers: list[str], is_sp500: bool = True) -> None:
        date_str = datetime.utcnow().isoformat()
        self.conn.executemany(
            "INSERT OR IGNORE INTO universe (ticker, added_date, is_sp500) VALUES (?, ?, ?)",
            [(t, date_str, int(is_sp500)) for t in tickers],
        )
        self.conn.commit()
