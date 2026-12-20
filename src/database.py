import sqlite3
from pathlib import Path

SCHEMA = '''
CREATE TABLE IF NOT EXISTS processed_events(event_id TEXT PRIMARY KEY, payload_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS applications(
 id INTEGER PRIMARY KEY, source TEXT NOT NULL, account_id TEXT NOT NULL,
 external_id TEXT NOT NULL, created_at TEXT NOT NULL, business_date TEXT NOT NULL,
 visit_id TEXT, payload_json TEXT NOT NULL,
 UNIQUE(source, account_id, external_id));
CREATE TABLE IF NOT EXISTS visits(
 id INTEGER PRIMARY KEY, source TEXT NOT NULL, external_id TEXT NOT NULL,
 visited_at TEXT NOT NULL, business_date TEXT NOT NULL, payload_json TEXT NOT NULL,
 UNIQUE(source, external_id));
CREATE TABLE IF NOT EXISTS bookings(
 booking_id TEXT PRIMARY KEY, source TEXT NOT NULL, account_id TEXT NOT NULL,
 application_external_id TEXT NOT NULL, nights INTEGER NOT NULL CHECK(nights >= 0),
 status TEXT NOT NULL CHECK(status IN ('active','cancelled')),
 status_updated_at TEXT NOT NULL, created_at TEXT NOT NULL, business_date TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payments(
 payment_id TEXT PRIMARY KEY, booking_id TEXT NOT NULL,
 payment_kind TEXT NOT NULL CHECK(payment_kind IN ('deposit','top_up','refund','other')),
 amount_minor INTEGER NOT NULL CHECK(amount_minor >= 0),
 paid_at TEXT NOT NULL, business_date TEXT NOT NULL, payload_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_apps_date ON applications(business_date);
CREATE INDEX IF NOT EXISTS ix_payments_booking ON payments(booking_id, paid_at);
'''

def connect(path=':memory:'):
    if str(path) != ':memory:':
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.executescript(SCHEMA)
    return conn
