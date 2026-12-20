from contextlib import asynccontextmanager
from typing import Annotated, List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse, Response

from ...core.bridge import IlPostApi
from ...core.config import settings
from ...core.exceptions import UpstreamPodcastError
from ...models.podcast import Podcast, PodcastEpisode, PodcastEpisodePage, PodcastFeed
from ...utils.logging import setup_logging

LOG = setup_logging(__name__)

BASE_URL = settings.ILPOST_API_BASE_URL
ROUTE_PODCASTS = settings.ILPOST_API_ROUTE_PODCASTS

ilpost_api: IlPostApi = None


@asynccontextmanager
async def lifespan(router: APIRouter):
    """
    Lifespan context manager for the router.
    """
    global ilpost_api, async_engine

    # Initialize the ilpost API client
    ilpost_api = IlPostApi()
    LOG.info("IlPost API client initialized")
    ilpost_api.login()

    yield
    # Cleanup code can be added here if needed


router = APIRouter(
    prefix="/podcasts",
    tags=["podcasts"],
    lifespan=lifespan,
)


def upstream_request_failed(error: UpstreamPodcastError) -> HTTPException:
    status_code = error.status_code if 400 <= error.status_code < 600 else 502
    return HTTPException(
        status_code=status_code, detail="Upstream podcast API request failed"
    )


@router.get("/")
async def list_podcasts(
    top_n: Optional[int] = None,
) -> List[Podcast]:
    """
    List all podcasts
    """
    try:
        podcasts = await ilpost_api.get_podcasts(top_n=top_n)
    except UpstreamPodcastError as e:
        raise upstream_request_failed(e) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e

    if not podcasts:
        raise HTTPException(status_code=404, detail="No podcasts found")

    return podcasts


@router.get("/{slug}")
async def list_episodes(
    slug: str,
    top_n: Optional[int] = None,
    page: Annotated[int | None, Query(ge=1)] = None,
    page_size: Annotated[int | None, Query(ge=1, le=100)] = None,
) -> list[PodcastEpisode] | PodcastEpisodePage:
    """List episodes. Set `page` or `page_size` to return a paginated response."""
    paginated = page is not None or page_size is not None
    if paginated and top_n is not None:
        raise HTTPException(status_code=422, detail="Use either pagination or top_n")

    try:
        if slug not in await ilpost_api.podcasts:
            raise HTTPException(status_code=404, detail="Podcast not found")
        if paginated:
            return await ilpost_api.get_episode_page(
                slug, page=page or 1, page_size=page_size or 20
            )
        return [
            episode
            async for episode in ilpost_api.recursive_podcast_get(
                podcast=slug, hits=top_n
            )
        ]
    except HTTPException:
        raise
    except UpstreamPodcastError as e:
        raise upstream_request_failed(e) from e
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/{slug}/latest")
async def get_latest_episodes(
    slug: str,
) -> PodcastEpisode:
    """
    Get the latest episodes for a given podcast
    """
    try:
        # Check if the podcast exists
        podcasts = await ilpost_api.podcasts
        podcast_info = podcasts.get(slug, None)
        if podcast_info is None:
            raise HTTPException(status_code=404, detail="Podcast not found")

        latest_episode = await anext(
            ilpost_api.recursive_podcast_get(podcast=slug, hits=1)
        )
        return latest_episode

    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error") from e


@router.get("/{slug}/rss")
async def get_rss_feed(
    request: Request,
    slug: str,
    complete: bool = False,
) -> Response:
    """
    This endpoint builds and returns the RSS feed for a given podcast.
    """
    # First get podcast info
    podcasts = await ilpost_api.podcasts
    podcast_info = podcasts.get(slug, None)

    if podcast_info is None:
        raise HTTPException(status_code=404, detail="Podcast not found")

    feed = PodcastFeed.model_validate(podcast_info.model_dump())

    # Get episodes
    async for episode in ilpost_api.recursive_podcast_get(
        podcast=slug, hits=None if complete else 20
    ):
        feed.add_episode(episode)

    if len(feed.episodes) == 0:
        raise HTTPException(status_code=404, detail="No episodes found")

    return Response(
        content=feed.to_rss_string(str(request.url)),
        media_type="application/rss+xml; charset=utf-8",
    )


@router.get("/{slug}/rss-complete", include_in_schema=False)
async def redirect_complete_feed(request: Request, slug: str) -> RedirectResponse:
    canonical_url = request.url_for("get_rss_feed", slug=slug).include_query_params(
        complete="true"
    )
    return RedirectResponse(canonical_url, status_code=301)
