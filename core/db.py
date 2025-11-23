# core/db.py
# Simple SQLite wrapper with retry logic and DB initialization

import sqlite3
import os
import time
from typing import Optional
from core.config import DB_FILENAME, DB_MAX_RETRIES, DB_RETRY_BACKOFF

class DBHelper:
    def __init__(self, filename: str = DB_FILENAME):
        self.filename = filename
        # create file and schema if needed
        self.init_db_if_needed()

    def connect(self):
        # each call returns a new connection (safer for threads)
        return sqlite3.connect(self.filename, timeout=30, check_same_thread=False)

    def _retry_execute(self, func, *args, **kwargs):
        backoff = DB_RETRY_BACKOFF
        for attempt in range(1, DB_MAX_RETRIES + 1):
            try:
                return func(*args, **kwargs)
            except sqlite3.OperationalError as e:
                msg = str(e).lower()
                if "locked" in msg and attempt < DB_MAX_RETRIES:
                    time.sleep(backoff)
                    backoff *= 1.8
                    continue
                raise

    def init_db_if_needed(self):
        need_init = not os.path.exists(self.filename)
        # always ensure tables exist
        with self.connect() as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    is_active INTEGER DEFAULT 0,
                    otp TEXT,
                    otp_expiry TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS akun (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    no_akun TEXT UNIQUE NOT NULL,
                    nama_akun TEXT NOT NULL,
                    tipe TEXT NOT NULL,
                    starting_balance REAL DEFAULT 0
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS jurnal (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tanggal TEXT NOT NULL,
                    akun_debit TEXT NOT NULL,
                    akun_kredit TEXT NOT NULL,
                    debit REAL DEFAULT 0,
                    kredit REAL DEFAULT 0,
                    keterangan TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS adjusting (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    tanggal TEXT NOT NULL,
                    akun_debit TEXT NOT NULL,
                    akun_kredit TEXT NOT NULL,
                    debit REAL DEFAULT 0,
                    kredit REAL DEFAULT 0,
                    keterangan TEXT,
                    applied INTEGER DEFAULT 0
                )
            """)
            conn.commit()
        return need_init

    # execute returning cursor (optionally commit)
    def execute(self, sql: str, params=(), commit: bool=False):
        def _do():
            with self.connect() as conn:
                cur = conn.cursor()
                cur.execute(sql, params)
                if commit:
                    conn.commit()
                return cur
        return self._retry_execute(_do)

    def fetchall(self, sql: str, params=()):
        def _do():
            with self.connect() as conn:
                cur = conn.cursor()
                cur.execute(sql, params)
                rows = cur.fetchall()
                return rows
        return self._retry_execute(_do)

    def fetchone(self, sql: str, params=()):
        def _do():
            with self.connect() as conn:
                cur = conn.cursor()
                cur.execute(sql, params)
                row = cur.fetchone()
                return row
        return self._retry_execute(_do)

# Single DB instance (safe default)
_db: Optional[DBHelper] = None
try:
    _db = DBHelper(DB_FILENAME)
except Exception:
    _db = None

def get_db() -> Optional[DBHelper]:
    return _db
