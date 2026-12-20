#!/usr/bin/env bash
set -euo pipefail

image=${1:?Usage: smoke-image.sh IMAGE}
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
container=$(docker run --detach --network none \
  --env ILPOST_USERNAME=ci-user \
  --env ILPOST_PASSWORD=ci-password \
  --env ILPOST_API_BASE_URL=http://127.0.0.1:1 \
  --env XDG_CONFIG_HOME=/tmp/ci-config \
  --mount "type=bind,source=$script_dir/subscription-cache.json,target=/tmp/ci-config/postcast-rss/ilpost_cache.json,readonly" \
  "$image")
trap 'docker rm --force "$container" >/dev/null' EXIT

for _ in {1..30}; do
  if docker exec "$container" python -c '
import os
from urllib.request import urlopen

assert os.getuid() != 0
with urlopen("http://127.0.0.1:8000/", timeout=1) as response:
    assert response.status == 200
' 2>/dev/null; then
    exit 0
  fi
  if [[ "$(docker inspect --format '{{.State.Running}}' "$container")" != true ]]; then
    break
  fi
  sleep 1
done

docker logs "$container"
echo "The container did not start successfully as a non-root user." >&2
exit 1
