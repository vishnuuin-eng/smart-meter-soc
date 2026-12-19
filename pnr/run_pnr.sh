#!/bin/sh
# Run local LibreLane PnR for chip_top (5z). Usage: sh pnr/run_pnr.sh
# from project/meter/. Runs land in pnr/runs/ (gitignored: GDS/DEF/logs).
set -e
cd "$(dirname "$0")"
export PATH="$HOME/workspace/tools/magic/bin:$HOME/workspace/tools/pnr-venv/bin:$PATH"
# ciel/httpx chokes on the stock NO_PROXY ipv6 entry
export no_proxy=localhost,127.0.0.1 NO_PROXY=localhost,127.0.0.1
exec librelane --pdk-root "$HOME/workspace/pdk" --manual-pdk --flow chip "$@" config.yaml
