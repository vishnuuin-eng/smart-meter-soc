#!/bin/sh
cd "$(dirname "$0")"
export PATH="$HOME/workspace/tools/magic/bin:$HOME/workspace/tools/pnr-venv/bin:$PATH"
export no_proxy=localhost,127.0.0.1 NO_PROXY=localhost,127.0.0.1
exec librelane --pdk-root "$HOME/workspace/pdk" --manual-pdk --flow chip --last-run --from OpenROAD.DetailedRouting --to OpenROAD.DetailedRouting config.yaml
