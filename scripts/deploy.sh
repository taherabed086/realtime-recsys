#!/bin/bash
# Deploy the latest main on the server (decision 0054).
# GitHub Actions runs it through a forced ssh command; it can also be run by hand.
# The body is a function, so bash reads it whole before git replaces this file.
set -euo pipefail

main() {
    cd "$HOME/realtime-recsys"
    local before
    before=$(git rev-parse HEAD)
    git fetch -q origin main
    git reset -q --hard origin/main
    docker compose --profile public up -d --build --remove-orphans
    # Compose does not restart a container when a mounted file changes, and git
    # replaces the file, so caddy would keep the old one: restart it (the
    # certificate is kept in its volume).
    if ! git diff --quiet "$before" HEAD -- Caddyfile; then
        docker compose --profile public restart caddy
    fi
    docker image prune -f > /dev/null
    echo "deployed $(git rev-parse --short HEAD)"
}

main
exit
