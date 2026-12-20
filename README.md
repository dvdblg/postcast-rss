# Postcast RSS

Postcast RSS generates RSS feeds for Il Post podcasts using your Il Post account.

## Run with Docker Compose

1. Clone this repo and run `cp .env.template .env` from its directory. Set `ILPOST_USERNAME` and `ILPOST_PASSWORD` in `.env`. Do not commit this file.
2. Run `docker compose up -d`. Compose pulls the published image for Linux amd64 or arm64.
3. Open `http://<server-ip>:8000/catalog/` to browse and filter podcasts. Copy the RSS link for the latest 20 episodes or the complete archive, then paste it into your podcast app. Open the catalog using a server address that the podcast app can reach. The JSON catalog is available at `/podcasts/`.

The example publishes port 8000 to your network. **Feed requests are not authenticated.** Keep it on a trusted LAN or behind a proxy with access controls; do not expose the port directly to the internet.

To update the container, run `docker compose pull && docker compose up -d`.

## Local development

With [uv](https://docs.astral.sh/uv/) installed and `.env` configured, run `uv run --locked fastapi dev main.py`. Run tests with `uv run --locked python -m pytest`.
