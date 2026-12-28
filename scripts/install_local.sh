#!/usr/bin/env bash
# Local setup wrapper for IP-SAKTI Sahayak on Linux/macOS (Task Su-04).
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
exec python3 -B scripts/install_local.py "$@"
