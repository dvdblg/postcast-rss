import xml.etree.ElementTree as ET
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from postcast_rss.core.exceptions import UpstreamPodcastError

NAMESPACES = {
    "atom": "http://www.w3.org/2005/Atom",
    "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
}


class PodcastApiStub:
    def __init__(self):
        self.is_expired = False
        self.get_podcasts = AsyncMock()
        self.catalog = {}
        self.episodes = []

    @property
    async def podcasts(self):
        return self.catalog

    async def recursive_podcast_get(self, *, podcast, hits):
        for episode in self.episodes:
            yield episode


@pytest.fixture
def podcast_client(monkeypatch):
    monkeypatch.setenv("ILPOST_USERNAME", "test-user")
    monkeypatch.setenv("ILPOST_PASSWORD", "test-password")

    from postcast_rss.api.routers import podcasts

    api = PodcastApiStub()
    monkeypatch.setattr(podcasts, "ilpost_api", api)
    monkeypatch.setattr(podcasts.settings, "ILPOST_BASE_URL", "https://www.ilpost.it")
    app = FastAPI()
    app.include_router(podcasts.router)
    client = TestClient(app, base_url="https://feeds.example.com")
    yield client, api
    client.close()


@pytest.fixture
def podcast_payload():
    return {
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


@pytest.fixture
def rss_feed(podcast_client, podcast_payload):
    from postcast_rss.models.podcast import Podcast, PodcastEpisode

    client, api = podcast_client
    podcast = Podcast.model_validate(podcast_payload)
    api.catalog[podcast.slug] = podcast

    def fetch_feed(path="/podcasts/test-podcast/rss", *, slug="ep-1"):
        api.episodes = [
            PodcastEpisode(
                id=1,
                author=podcast.author,
                title="Test Episode",
                content_html="An episode description",
                image=podcast.image,
                image_web=podcast.image_web,
                object="episode",
                milliseconds=60_000,
                minutes=1,
                special=False,
                share_url=f"https://www.ilpost.it/podcasts/{podcast.slug}/{slug}",
                slug=slug,
                full_slug=f"{podcast.slug}/{slug}",
                url=f"https://www.ilpost.it/podcasts/{podcast.slug}/{slug}",
                episode_raw_url="https://example.com/episode.mp3",
                date="2025-01-01T10:00:00Z",
                access_level="free",
                parent=podcast,
            )
        ]
        response = client.get(path)
        assert response.status_code == 200
        return ET.fromstring(response.content)

    return fetch_feed


@pytest.mark.parametrize("is_expired", [False, True])
def test_list_podcasts_returns_results(podcast_client, podcast_payload, is_expired):
    client, api = podcast_client
    api.is_expired = is_expired
    api.get_podcasts.return_value = [podcast_payload]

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


@pytest.mark.parametrize(
    ("upstream_status", "expected_status"),
    [(401, 401), (402, 402), (403, 403), (429, 429), (503, 503), (204, 502)],
)
def test_list_podcasts_returns_upstream_error_status(
    podcast_client, upstream_status, expected_status
):
    client, api = podcast_client
    api.is_expired = True
    api.get_podcasts.side_effect = UpstreamPodcastError(
        upstream_status, "Upstream error"
    )

    response = client.get("/podcasts/")

    assert response.status_code == expected_status
    assert response.json() == {"detail": "Upstream podcast API request failed"}
    api.get_podcasts.assert_awaited_once_with(top_n=None)


def test_list_podcasts_returns_500_for_upstream_failure(podcast_client):
    client, api = podcast_client
    api.get_podcasts.side_effect = RuntimeError("Upstream failure")

    response = client.get("/podcasts/")

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}


@pytest.mark.parametrize(
    "path",
    [
        "/podcasts/test-podcast/rss",
        "/podcasts/test-podcast/rss?complete=true",
        "/podcasts/test-podcast/rss-complete",
    ],
)
def test_rss_links_identify_feed_and_podcast_page(rss_feed, path):
    feed = rss_feed(path)

    self_link = feed.find("channel/atom:link[@rel='self']", NAMESPACES)
    assert self_link is not None
    assert self_link.get("href") == f"https://feeds.example.com{path}"
    assert (
        feed.findtext("channel/link") == "https://www.ilpost.it/podcasts/test-podcast/"
    )
    artwork = feed.find("channel/itunes:image", NAMESPACES)
    assert artwork is not None
    assert artwork.get("href") == "https://example.com/cover.jpg"


@pytest.mark.parametrize(
    ("slug", "number", "episode_type"),
    [
        ("ep", None, "full"),
        ("ep-special", None, "full"),
        ("ep-42-test", "42", "full"),
        ("morning-weekend-test", None, "bonus"),
    ],
)
def test_rss_episode_number_is_optional(rss_feed, slug, number, episode_type):
    feed = rss_feed(slug=slug)

    episode = feed.find("channel/item")
    assert episode is not None
    assert episode.findtext("itunes:episode", namespaces=NAMESPACES) == number
    assert episode.findtext("itunes:episodeType", namespaces=NAMESPACES) == episode_type
