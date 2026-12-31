import pytest
from app import db, service 

@pytest.fixture(autouse = True)
def setup_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_PATH", 
        str(tmp_path/"test.db")
    )
    db.init_db()

#test the url normalization
def test_normalize_url():
    result = service.normalize_url(
        "HTTPS://EXAMPLE.COM/Products"
    )
    assert result == "https://example.com/Products"

# test invalid urls 
@pytest.mark.parametrize("url", [
    "hello",
    "ftp://example.com",
    "https://",
    "https://user:pass@example.com",
    "https://example.com:99999"
])

def test_invalid_url(url):
    with pytest.raises(ValueError):
        service.normalize_url(url)

def test_shorten_new_url():
    code, created = service.shorten_url(
        "https://example.com"
    )
    assert len(code) == 7
    assert created is True
    assert db.get_by_code(code) is not None

def test_shorten_existing_url():
    code1, created1 = service.shorten_url(
        "https://example.com"
    )
    code2, created2 = service.shorten_url(
        "HTTPS://EXAMPLE.COM"
    )
    assert code1 == code2
    assert created1 is True
    assert created2 is False

def test_collision(monkeypatch):
    db.insert_url("abc1234", "https://example.com")
    codes = iter(["abc1234", "xyz5678"])

    monkeypatch.setattr(
        service,
        "generate_code",
        lambda: next(codes)
    )

    code, created = service.shorten_url(
        "https://google.com"
    )

    assert code == "xyz5678"
    assert created is True

def test_duplicate_insert(monkeypatch):
    original_insert = db.insert_url

    def competing_insert(code, url):
        original_insert("xyz5678", url)
        original_insert(code, url)

    monkeypatch.setattr(
        service, "generate_code", lambda: "abc1234"
    )

    monkeypatch.setattr(
        db, "insert_url", competing_insert
    )

    code, created = service.shorten_url(
        "https://example.com"
    )

    assert code == "xyz5678"
    assert created is False

def test_retry_exhaustion(monkeypatch):
    db.insert_url("abc1234", "https://example.com")

    monkeypatch.setattr(
        service,
        "generate_code",
        lambda: "abc1234"
    )

    with pytest.raises(service.CodeGenerationError):
        service.shorten_url("https://google.com")

