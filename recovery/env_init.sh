#!/bin/sh
# GF180 smart meter persistent EDA env init (RECOVERY-001 M0.2)
# Workspace-persistent tools survive VM restart; apt deps do not.
# Usage: . recovery/env_init.sh   (source it)
export METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
export PDK_ROOT="$HOME/workspace/pdk"
export GF180_PDK_REV="354ca965b3ea7bc881dc849e27f00d1e1d7a2376"
export PATH="$HOME/workspace/tools/magic/bin:$HOME/workspace/tools/pnr-venv/bin:$HOME/workspace/tools/ngspice/bin:$HOME/workspace/tools/iverilog/bin:$PATH"
# If apt deps wiped (magic libGLU, iverilog ivl, klayout binary, verilator, ruby):
#   sh "$METER_ROOT/pnr/install_tools.sh"   # proven 2026-12-18, pins PDK rev above
# Check first: sh "$METER_ROOT/recovery/env_check.sh"
echo "env_init: PDK_ROOT=$PDK_ROOT rev=$GF180_PDK_REV"
