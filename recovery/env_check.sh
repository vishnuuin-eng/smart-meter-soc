#!/bin/sh
# Dependency check - reports, never installs. Exit 1 if any REQUIRED missing/broken.
fail=0
chk(){ printf "%-28s " "$1"; if timeout 15 sh -c "$2" >/tmp/envchk.out 2>&1; then head -1 /tmp/envchk.out; else echo "MISSING/BROKEN"; fail=1; fi; }
export PATH="$HOME/workspace/tools/magic/bin:$HOME/workspace/tools/pnr-venv/bin:$HOME/workspace/tools/ngspice/bin:$HOME/workspace/tools/iverilog/bin:$PATH"
chk python3 "python3 --version"
chk numpy/scipy "/usr/bin/python3 -c \"import numpy,scipy;print(numpy.__version__,scipy.__version__)\""
chk ngspice "ngspice --version </dev/null | grep -m1 ngspice-"
chk openroad "openroad -version"
chk yosys-shim "yosys -V"
chk librelane "python3 -c 'import importlib.metadata as m;print(m.version(\"librelane\"))'"
chk klayout-python "python3 -c 'import klayout.db;print(\"klayout db OK\")'"
chk netgen "ls $HOME/workspace/tools/pnr-venv/bin/netgen*"
chk magic "magic -dnull -noconsole --version </dev/null 2>&1 | grep -iv \"couldn't load\" | grep -q . "
chk iverilog "iverilog -V </dev/null 2>&1 | grep -q \"Icarus Verilog\" && ! iverilog -V </dev/null 2>&1 | grep -q \"not found\""
chk clang "clang --version | head -1"
chk pdk "ls -d $HOME/workspace/pdk/gf180mcuA/libs.tech"
echo "PDK pinned rev: 354ca965b3ea7bc881dc849e27f00d1e1d7a2376 (ciel, all libraries)"
[ $fail -eq 0 ] && echo "ENV CHECK PASS" || echo "ENV CHECK FAIL - run pnr/install_tools.sh to restore apt deps"
exit $fail
