"""login_failures: counted per username inside a time window (spec D7)."""
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from fhir_server import db
from fhir_server.repositories import logins

T0 = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def conn(db_path):
    c = db.connect(db_path)
    db.init(c)
    return c


def test_failures_counted_since(conn):
    for minutes in (0, 5, 10):
        logins.add_failure(conn, "ana", T0 + timedelta(minutes=minutes))
    assert logins.recent_failures(conn, "ana", T0) == 3
    assert logins.recent_failures(conn, "ana", T0 + timedelta(minutes=4)) == 2
    assert logins.recent_failures(conn, "ana", T0 + timedelta(minutes=11)) == 0
    assert logins.recent_failures(conn, "budi", T0) == 0


def test_clear_removes_username_only(conn):
    logins.add_failure(conn, "ana", T0)
    logins.add_failure(conn, "budi", T0)
    logins.clear(conn, "ana")
    assert logins.recent_failures(conn, "ana", T0) == 0
    assert logins.recent_failures(conn, "budi", T0) == 1


def test_init_is_idempotent_on_existing_db(db_path):
    # a database made before this change: only the old tables
    old = sqlite3.connect(db_path)
    old.executescript(
        "CREATE TABLE accounts (id TEXT PRIMARY KEY, username TEXT NOT NULL"
        " UNIQUE, password_hash TEXT NOT NULL, role TEXT NOT NULL,"
        " subject_ref TEXT, active INTEGER NOT NULL DEFAULT 1);"
        "INSERT INTO accounts VALUES ('x','admin','h','admin',NULL,1);")
    old.commit()
    old.close()
    conn = db.connect(db_path)
    db.init(conn)
    db.init(conn)
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"audit_log", "login_failures", "accounts"} <= tables
    assert conn.execute("SELECT count(*) FROM accounts").fetchone()[0] == 1
