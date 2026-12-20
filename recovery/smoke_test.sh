#!/bin/sh
# Baseline smoke tests (M0.3): representative digital/analog/fw, bounded <2min
set -e
cd "$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
export PATH="$HOME/workspace/tools/pnr-venv/bin:$HOME/workspace/tools/ngspice/bin:$PATH"
echo "[1] metrology reference model"; /usr/bin/python3 metrology_model.py | tail -3
echo "[2] ngspice RC op"; printf '*s\nV1 in 0 1\nR1 in out 1k\nC1 out 0 1u\n.op\n.end\n' >/tmp/smoke.spice; ngspice -b /tmp/smoke.spice >/dev/null 2>&1 && echo "ngspice OK"
echo "[3] openroad/yosys/klayout"; openroad -version; yosys -V; python3 -c "import klayout.db;print('klayout OK')"
echo "[4] firmware host overlay test"; gcc -DOVERLAY_HOST_TEST -I fw fw/overlay_test.c fw/overlay.c fw/dlms_profile.c -o /tmp/overlay_test && /tmp/overlay_test && echo "overlay host OK"
echo "[5] firmware size"; wc -c fw/soc_fw.bin
echo "SMOKE PASS (iverilog/magic excluded until apt deps restored - see env_check)"
