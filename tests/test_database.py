import sqlite3
from contextlib import closing

import pytest

from app.db.connection import connect, initialize


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.db"
    initialize(path)
    with closing(connect(path)) as connection:
        connection.execute("INSERT INTO issues(mode, fingerprint, title) VALUES ('incident', 'demo', 'Demo')")
        connection.execute("INSERT INTO occurrences(issue_id, masked_input) VALUES (1, 'demo')")
        connection.commit()
        initialize(path)
        yield connection


def test_repeat_startup_preserves_data(db):
    tables = db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    assert {row[0] for row in tables} == {
        "issues", "occurrences", "incident_events", "attempts", "resolutions"
    }
    assert db.execute("SELECT title FROM issues").fetchone() == ("Demo",)
    assert db.execute("PRAGMA foreign_keys").fetchone() == (1,)


def test_fingerprints_are_scoped_by_mode_and_version(db):
    statement = "INSERT INTO issues(mode, fingerprint_version, fingerprint, title) VALUES (?, ?, 'demo', 'Demo')"
    db.execute(statement, ("traceback", 1))
    db.execute(statement, ("incident", 2))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(statement, ("incident", 1))


def test_feedback_cannot_cross_issues(db):
    db.execute("INSERT INTO issues(mode, fingerprint, title) VALUES ('incident', 'other', 'Other')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO attempts VALUES (1, 2, 1, 'example', 'failed', CURRENT_TIMESTAMP)")


def test_issue_deletion_removes_related_records(db):
    db.execute("INSERT INTO attempts VALUES (1, 1, 1, 'demo', 'worked', CURRENT_TIMESTAMP)")
    db.execute("INSERT INTO resolutions VALUES (1, 1, 1, 'demo', 'demo', CURRENT_TIMESTAMP)")
    db.execute(
        "INSERT INTO incident_events(occurrence_id, line_start, line_end, masked_message) "
        "VALUES (1, 1, 2, 'demo')"
    )
    db.execute("DELETE FROM issues WHERE id = 1")
    for table in ("occurrences", "attempts", "resolutions", "incident_events"):
        assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (0,)
