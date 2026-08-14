import sqlite3
from datetime import datetime, timedelta, timezone

from backend.cache import ReportCache


def _backdate(db_path: str, username: str, when: datetime) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE reports SET fetched_at = ? WHERE username = ?", (when.isoformat(), username))
    conn.commit()
    conn.close()


def test_set_then_get_returns_same_data(tmp_path):
    cache = ReportCache(str(tmp_path / "test.db"), freshness_hours=1.0)
    cache.set("someuser", {"foo": "bar"})
    assert cache.get("someuser") == {"foo": "bar"}


def test_get_missing_key_returns_none(tmp_path):
    cache = ReportCache(str(tmp_path / "test.db"), freshness_hours=1.0)
    assert cache.get("nobody") is None


def test_get_is_case_insensitive(tmp_path):
    cache = ReportCache(str(tmp_path / "test.db"), freshness_hours=1.0)
    cache.set("SomeUser", {"foo": "bar"})
    assert cache.get("someuser") == {"foo": "bar"}
    assert cache.get("SOMEUSER") == {"foo": "bar"}


def test_set_overwrites_existing_entry(tmp_path):
    cache = ReportCache(str(tmp_path / "test.db"), freshness_hours=1.0)
    cache.set("someuser", {"version": 1})
    cache.set("someuser", {"version": 2})
    assert cache.get("someuser") == {"version": 2}


def test_expired_entry_returns_none(tmp_path):
    db_path = str(tmp_path / "test.db")
    cache = ReportCache(db_path, freshness_hours=1.0)
    cache.set("someuser", {"foo": "bar"})
    _backdate(db_path, "someuser", datetime.now(timezone.utc) - timedelta(hours=2))
    assert cache.get("someuser") is None


def test_entry_just_within_freshness_window_is_returned(tmp_path):
    db_path = str(tmp_path / "test.db")
    cache = ReportCache(db_path, freshness_hours=1.0)
    cache.set("someuser", {"foo": "bar"})
    _backdate(db_path, "someuser", datetime.now(timezone.utc) - timedelta(minutes=30))
    assert cache.get("someuser") == {"foo": "bar"}


def test_creates_parent_directory_if_missing(tmp_path):
    db_path = tmp_path / "nested" / "dir" / "test.db"
    cache = ReportCache(str(db_path), freshness_hours=1.0)
    cache.set("someuser", {"foo": "bar"})
    assert db_path.exists()
    assert cache.get("someuser") == {"foo": "bar"}
