# Postcast RSS

Postcast RSS generates RSS feeds for Il Post podcasts using your Il Post account.

## Run with Docker Compose

1. Clone this repo and run `cp .env.template .env` from its directory. Set `ILPOST_USERNAME` and `ILPOST_PASSWORD` in `.env`. Do not commit this file.
2. Run `docker compose up -d`. Compose pulls the published image for Linux amd64 or arm64.
3. Open `http://<server-ip>:8000/catalog/` to find podcasts, browse their episodes, or download a full episode list as JSON. Copy the latest-20 or complete RSS link and paste it into your podcast app. Use a server address the podcast app can reach.

The example publishes port 8000 to your network. **Feed requests are not authenticated.** Keep it on a trusted LAN or behind a proxy with access controls; do not expose the port directly to the internet.

To update the container, run `docker compose pull && docker compose up -d`.

## API

- `GET /podcasts/` returns the podcast catalog.
- `GET /podcasts/<slug>` returns all episodes as a JSON array, or at most `top_n` if requested.
- `GET /podcasts/<slug>?page=1&page_size=20` returns an object with `items`, `page`, `page_size`, and `total`. Pages start at 1; `page_size` is 1–100. Omitting either pagination parameter uses the default shown above. Don't combine pagination with `top_n`.
- `GET /podcasts/<slug>/rss` returns the latest 20 episodes. Add `?complete=true` for a full-history feed. `/rss-complete` redirects to the full-history feed.

## Local development

With [uv](https://docs.astral.sh/uv/) installed and `.env` configured, run `uv run --locked fastapi dev main.py`. Run tests with `uv run --locked python -m pytest`.
