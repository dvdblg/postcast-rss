import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.mark.parametrize("prefix", ["", "/service"])
@pytest.mark.parametrize(
    ("route", "heading", "script", "asset_prefix"),
    [
        ("/catalog", "Podcast catalog", "catalog.js", "assets"),
        ("/catalog/episodes", "IL POST PODCAST EPISODES", "episodes.js", "../assets"),
    ],
)
def test_catalog_serves_page_and_assets(
    monkeypatch, prefix, route, heading, script, asset_prefix
):
    monkeypatch.setenv("ILPOST_USERNAME", "test-user")
    monkeypatch.setenv("ILPOST_PASSWORD", "test-password")

    from main import app

    server = app
    if prefix:
        server = FastAPI()
        server.mount(prefix, app)

    client = TestClient(server)
    try:
        page = client.get(f"{prefix}{route}", follow_redirects=False)
        assert page.status_code == 307
        assert page.headers["location"].endswith(f"{prefix}{route}/")

        page = client.get(page.headers["location"])
        assert page.status_code == 200
        assert page.headers["content-type"].startswith("text/html")
        assert heading in page.text

        for filename, media_type in [
            ("catalog.css", "text/css"),
            (script, "javascript"),
        ]:
            assert f'"{asset_prefix}/{filename}"' in page.text
            asset = client.get(f"{prefix}/catalog/assets/{filename}")
            assert asset.status_code == 200
            assert media_type in asset.headers["content-type"]
    finally:
        client.close()
