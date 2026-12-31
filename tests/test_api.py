import pytest
from fastapi.testclient import TestClient
from app.main import app
from app import service


@pytest.fixture
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_PATH",
        str(tmp_path / "test.db")
    )


@pytest.fixture
def client(isolated_db):
    with TestClient(
        app,
        follow_redirects=False
    ) as test_client:
        yield test_client

def test_create_url(client):
    response = client.post(
        "/shorten",
        json={"url": "https://example.com"}
    )

    assert response.status_code == 201

    data = response.json()

    assert len(data["code"]) == 7
    assert data["short_url"] == f"http://testserver/{data['code']}"
    assert data["created"] is True

def test_duplicate_url(client):
    first = client.post(
        "/shorten",
        json={"url": "https://example.com"}
    )

    second = client.post(
        "/shorten",
        json={"url": "HTTPS://EXAMPLE.COM"}
    )

    assert first.status_code == 201
    assert second.status_code == 200

    assert second.json()["code"] == first.json()["code"]
    assert second.json()["created"] is False

def test_invalid_url(client):
    response = client.post(
        "/shorten",
        json={"url": "ftp://example.com"}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Only HTTP and HTTPS are allowed"

@pytest.mark.parametrize("payload", [
    {},
    {"url": 123},
    {"url": None}
])
def test_invalid_request_body(client, payload):
    response = client.post(
        "/shorten",
        json=payload
    )

    assert response.status_code == 422

def test_redirect(client):
    url = "https://example.com/products"

    code = client.post(
        "/shorten",
        json={"url": url}
    ).json()["code"]

    response = client.get(f"/{code}")

    assert response.status_code == 302
    assert response.headers["location"] == url
    assert response.headers["cache-control"] == "no-store"

def test_unknown_code(client):
    response = client.get("/unknown")

    assert response.status_code == 404

def test_get_stats(client):
    url = "https://example.com"

    code = client.post(
        "/shorten",
        json={"url": url}
    ).json()["code"]

    response = client.get(f"/stats/{code}")

    assert response.status_code == 200

    data = response.json()

    assert data["code"] == code
    assert data["original_url"] == url
    assert data["clicks"] == 0
    assert data["created_at"]

def test_unknown_stats(client):
    response = client.get("/stats/unknown")

    assert response.status_code == 404

def test_click_count(client):
    code = client.post(
        "/shorten",
        json={"url": "https://example.com"}
    ).json()["code"]

    for _ in range(3):
        assert client.get(f"/{code}").status_code == 302

    response = client.get(f"/stats/{code}")

    assert response.status_code == 200
    assert response.json()["clicks"] == 3

def test_code_generation_failure(client, monkeypatch):
    monkeypatch.setattr(
        service,
        "generate_code",
        lambda: "abc1234"
    )

    first = client.post(
        "/shorten",
        json={"url": "https://example.com"}
    )

    assert first.status_code == 201

    response = client.post(
        "/shorten",
        json={"url": "https://example.org"}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Unable to generate a unique short code"

def test_database_persistence(isolated_db):

    with TestClient(
        app,
        follow_redirects=False
    ) as first_client:

        response = first_client.post(
            "/shorten",
            json={"url": "https://example.com"}
        )

        assert response.status_code == 201
        code = response.json()["code"]

        assert first_client.get(f"/{code}").status_code == 302

    with TestClient(
        app,
        follow_redirects=False
    ) as second_client:

        response = second_client.get(f"/stats/{code}")

        assert response.status_code == 200
        assert response.json()["original_url"] == "https://example.com"
        assert response.json()["clicks"] == 1