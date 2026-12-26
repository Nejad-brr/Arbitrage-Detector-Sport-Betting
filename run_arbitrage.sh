#!/usr/bin/env bash
# One run of the detector. Works from any directory, e.g. from cron.
set -euo pipefail
cd "$(dirname "$0")"
if [ -f .venv/bin/activate ]; then
    source .venv/bin/activate
fi
python -m Arbitrage.main "$@"
