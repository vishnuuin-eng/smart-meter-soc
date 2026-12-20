#!/bin/sh
# GF180 smart meter persistent EDA env init (RECOVERY-001 M0.2, hardened CP002-04)
# Usage: . recovery/env_init.sh   (source it; POSIX sh)
# Workspace-persistent tools/PDK survive VM restart; the apt layer does not
# (magic needs libGLU.so.1; klayout binary/ruby/verilator are apt). Restore
# with recovery/cp002/eda/scripts/restore_apt_layer.sh (approval-gated).
# env_check.sh is the readiness gate; this file only sets variables.
export METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
export PDK_ROOT="$HOME/workspace/pdk"
export PDK="gf180mcuD"
export GF180_PDK_VARIANT="gf180mcuD"
export GF180_PDK_REV="354ca965b3ea7bc881dc849e27f00d1e1d7a2376"
# Explicit pythons: bare python3 is ambiguous (pnr-venv shadows system and
# lacks numpy/scipy). Numerical work -> SYS, LibreLane/klayout -> VENV.
export METER_SYS_PYTHON="/usr/bin/python3"
export METER_VENV_PYTHON="$HOME/workspace/tools/pnr-venv/bin/python"
export IVL_BASE="$HOME/workspace/tools/iverilog/lib/x86_64-linux-gnu/ivl"
# cp002/eda/bin first: iverilog wrapper adds -B $IVL_BASE (workspace copy
# otherwise cannot find ivl/ivlpp -- CP002-04 functional fix, no apt needed).
export PATH="$METER_ROOT/recovery/cp002/eda/bin:$HOME/workspace/tools/magic/bin:$HOME/workspace/tools/pnr-venv/bin:$HOME/workspace/tools/ngspice/bin:$HOME/workspace/tools/iverilog/bin:$PATH"
echo "env_init: PDK=$PDK PDK_ROOT=$PDK_ROOT rev=$GF180_PDK_REV (verify: bash recovery/env_check.sh)"
