#!/bin/bash
# Deploy the latest main on the server (decision 0054).
# GitHub Actions runs it through a forced ssh command; it can also be run by hand.
# The body is a function, so bash reads it whole before git replaces this file.
set -euo pipefail

main() {
    cd "$HOME/realtime-recsys"
    git fetch -q origin main
    git reset -q --hard origin/main
    docker compose --profile public up -d --build --remove-orphans
    docker image prune -f > /dev/null
    echo "deployed $(git rev-parse --short HEAD)"
}

main
exit
