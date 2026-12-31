#!/usr/bin/env bash
set -euo pipefail
test -z "$FRONTEND_IMAGE"
test "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$BACKEND_IMAGE")" = "$GITHUB_SHA"
