import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.parametrize("prefix", ["", "/service"])
def test_catalog_serves_page_and_assets(monkeypatch, prefix):
    monkeypatch.setenv("ILPOST_USERNAME", "test-user")
    monkeypatch.setenv("ILPOST_PASSWORD", "test-password")

    from main import app

    server = app
    if prefix:
        server = FastAPI()
        server.mount(prefix, app)

    client = TestClient(server)
    try:
        page = client.get(f"{prefix}/catalog", follow_redirects=False)
        assert page.status_code == 307
        assert page.headers["location"].endswith(f"{prefix}/catalog/")

        page = client.get(page.headers["location"])
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert "Podcast catalog" in page.text

        for filename, media_type in [
            ("catalog.css", "text/css"),
            ("catalog.js", "javascript"),
        ]:
            assert f'"assets/{filename}"' in page.text
            asset = client.get(f"{prefix}/catalog/assets/{filename}")
            assert asset.status_code == 200
            assert media_type in asset.headers["content-type"]
    finally:
        client.close()
