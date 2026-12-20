from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


@pytest.fixture
def podcast_client(monkeypatch):
    monkeypatch.setenv("ILPOST_USERNAME", "test-user")
    monkeypatch.setenv("ILPOST_PASSWORD", "test-password")

    from postcast_rss.api.routers import podcasts

    api = SimpleNamespace(is_expired=False, get_podcasts=AsyncMock())
    monkeypatch.setattr(podcasts, "ilpost_api", api)
    app = FastAPI()
    app.include_router(podcasts.router)
    client = TestClient(app)
    yield client, api
    client.close()


def test_list_podcasts_returns_results(podcast_client):
    client, api = podcast_client
    api.get_podcasts.return_value = [
        {
            "id": 1,
            "author": "Il Post",
            "description": "A test podcast",
            "title": "Test Podcast",
            "image": "https://example.com/cover.jpg",
            "image_web": "https://example.com/cover.jpg",
            "object": "podcast",
            "count": 1,
            "slug": "test-podcast",
            "meta": {
                "gift": False,
                "gift_all": False,
                "pushnotification": False,
                "chronological": 0,
                "order": 0,
                "robot": "",
                "sponsored": False,
                "cyclicality": "",
                "evidenza": "",
                "cyclicalitytype": "",
                "background_color": "white",
            },
            "access_level": "free",
        }
    ]

    response = client.get("/podcasts/", params={"top_n": 1})

    assert response.status_code == 200
    assert [podcast["slug"] for podcast in response.json()] == ["test-podcast"]
    api.get_podcasts.assert_awaited_once_with(top_n=1)


def test_list_podcasts_returns_404_for_empty_catalog(podcast_client):
    client, api = podcast_client
    api.get_podcasts.return_value = []

    response = client.get("/podcasts/")

    assert response.status_code == 404
    assert response.json() == {"detail": "No podcasts found"}


def test_list_podcasts_returns_401_for_expired_subscription(podcast_client):
    client, api = podcast_client
    api.is_expired = True

    response = client.get("/podcasts/")

    assert response.status_code == 401
    assert response.json() == {"detail": "Subscription expired"}
    api.get_podcasts.assert_not_awaited()


def test_list_podcasts_returns_500_for_upstream_failure(podcast_client):
    client, api = podcast_client
    api.get_podcasts.side_effect = RuntimeError("Upstream failure")

    response = client.get("/podcasts/")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
