from fastapi.testclient import TestClient


def test_robots_txt_disallows_all_crawlers(monkeypatch):
    monkeypatch.setenv("ILPOST_USERNAME", "test-user")
    monkeypatch.setenv("ILPOST_PASSWORD", "test-password")

    from main import app

    client = TestClient(app)
    try:
        response = client.get("/robots.txt")
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/plain")
        assert response.text == "User-agent: *\nDisallow: /\n"
    finally:
        client.close()
