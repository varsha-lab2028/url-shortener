import pytest
from app import db

@pytest.fixture(autouse = True)
def setup_db(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    db.init_db()

def test_init_db():
    with db.connect() as conn:
        result = conn.execute(
            "SELECT name FROM sqlite_master WHERE name = 'urls'"
        ).fetchone()

    assert result is not None

def test_insert_url():
    db.insert_url("abc1234", "https://example.com")

    with db.connect() as conn:
        result = conn.execute(
            "SELECT * FROM urls"
        ).fetchone()

    assert result["code"] == "abc1234"
    assert result["original_url"] == "https://example.com"
    assert result["clicks"] == 0

def test_get_by_code():
    db.insert_url("abc1234", "https://example.com")

    result = db.get_by_code("abc1234")

    assert result["original_url"] == "https://example.com"

def test_get_by_url():
    db.insert_url("abc1234", "https://example.com")

    result = db.get_by_url("https://example.com")

    assert result["code"] == "abc1234"

def test_increment_clicks():
    db.insert_url("abc1234", "https://example.com")

    db.increment_clicks("abc1234")
    db.increment_clicks("abc1234")

    result = db.get_by_code("abc1234")

    assert result["clicks"] == 2