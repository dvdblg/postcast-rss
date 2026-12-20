from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from postcast_rss.api.routers import podcasts
from postcast_rss.core.config import settings

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="RSS feed generator for IL Post podcasts",
    version="0.1.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(podcasts.router)

WEB_DIR = Path(__file__).resolve().parent / "postcast_rss" / "web"
app.mount("/catalog/assets", StaticFiles(directory=WEB_DIR / "assets"))


@app.get("/robots.txt", response_class=FileResponse, include_in_schema=False)
async def robots_txt():
    return FileResponse(WEB_DIR / "robots.txt", media_type="text/plain")


@app.get("/catalog/", response_class=FileResponse, include_in_schema=False)
async def catalog():
    return FileResponse(WEB_DIR / "index.html", media_type="text/html")


@app.get("/catalog/episodes/", response_class=FileResponse, include_in_schema=False)
async def episode_catalog():
    return FileResponse(WEB_DIR / "episodes.html", media_type="text/html")


@app.get("/")
async def root():
    return {"message": "IL Post RSS Feed Generator", "docs": "/docs", "feeds": "/feeds"}
