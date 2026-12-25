# iverilog not installed; extracted 12.0 deb from apt cache to /tmp/ivl
IVL_B=/tmp/ivl/usr/lib/x86_64-linux-gnu/ivl
iverilog() { /tmp/ivl/usr/bin/iverilog -B$IVL_B "$@"; }
vvp() { /tmp/ivl/usr/bin/vvp -M$IVL_B "$@"; }
