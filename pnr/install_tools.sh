#!/bin/sh
# Local PnR toolchain install (milestone 5z, 2026-12-18).
# User decision: LOCAL PnR on this VM, no GitHub Actions, no Nix,
# no Docker. VM replacements wipe apt/system installs, so everything
# that can live in ~/workspace does; re-run this script after a
# replacement. Proven end-to-end 2026-12-18 (adc_timing smoke flow:
# synth -> PnR -> STA -> Magic+KLayout DRC -> netgen LVS, all clear).
#
# Route summary:
#   pip venv ~/workspace/tools/pnr-venv:
#     librelane (flow), lln-openroad (OpenROAD+OpenSTA binary and
#     Python bindings), lln-netgen, klayout (python), ciel (PDK),
#     pyosys (libyosys; apt yosys 0.33 is too old for LibreLane 3)
#   shims in the venv (written below):
#     yosys   -> pyosys, supports LibreLane's `yosys -y script.py`
#     openroad-> dispatch `-python script` to venv python (the
#                lln-openroad binary has no -python; LibreLane odb
#                steps need it), else the real binary
#     netgen  -> add -noconsole (lln-netgen wheel requirement)
#   apt: yosys (standalone synth scripts), iverilog, verilator
#        (LibreLane lint), ruby (KLayout DRC decks), magic build
#        deps, klayout >= 0.30 (apt 0.28 crashes on the GF180 DRC
#        deck: DeepShapeStore heap error; use klayout.org .deb)
#   magic: built from source (apt 8.3.105 cannot parse the GF180
#        tech file) into ~/workspace/tools/magic
#   PDK: ciel gf180mcu 354ca965... with ALL libraries (default set
#        omits gf180mcu_fd_io / *_ip_sram, which LibreLane and the
#        SRAM macros need) into ~/workspace/pdk
set -e
TOOLS=$HOME/workspace/tools
VENV=$TOOLS/pnr-venv
export no_proxy=localhost,127.0.0.1 NO_PROXY=localhost,127.0.0.1

# --- apt (needs root; azure mirror only -- the cogentco mirror in
# the stock sources hangs through the proxy, remove it first) ---
sed -i 's| http://mirror.cogentco.com/pub/linux/ubuntu||' \
    /etc/apt/sources.list.d/ubuntu.sources 2>/dev/null || true
apt-get update
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    yosys iverilog verilator ruby \
    tcl-dev tk-dev libcairo2-dev libglu1-mesa-dev freeglut3-dev
# KLayout >= 0.30 binary (DRC/XOR decks)
if ! klayout -v 2>/dev/null | grep -q 'KLayout 0.3'; then
    curl -sL -o /tmp/klayout.deb \
        https://www.klayout.org/downloads/Ubuntu-24/klayout_0.30.9-1_amd64.deb
    apt-get install -y /tmp/klayout.deb
fi

# --- pip venv ---
mkdir -p "$TOOLS"
[ -d "$VENV" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install --no-cache-dir \
    librelane lln-openroad lln-netgen pyosys

# --- shims ---
cd "$VENV/bin"
[ -f openroad-real ] || mv openroad openroad-real
cat > openroad <<'EOF'
#!/home/hatch/workspace/tools/pnr-venv/bin/python
import sys, os
args = sys.argv[1:]
if "-python" in args:
    i = args.index("-python")
    script, rest = args[i+1], args[i+2:]
    sys.argv = [script] + rest
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    with open(script) as f:
        code = compile(f.read(), script, "exec")
    exec(code, {"__name__": "__main__", "__file__": script})
else:
    os.execv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "openroad-real"),
             ["openroad"] + args)
EOF
cat > yosys <<'EOF'
#!/home/hatch/workspace/tools/pnr-venv/bin/python
import sys, os
args = sys.argv[1:]
if args and args[0] in ("-V", "--version", "-version"):
    print("Yosys (pyosys shim)"); sys.exit(0)
if args and args[0] == "-y":
    script, rest = args[1], args[2:]
    if rest and rest[0] == "--":
        rest = rest[1:]
    sys.argv = [script] + rest
    with open(script) as f:
        code = compile(f.read(), script, "exec")
    exec(code, {"__name__": "__main__", "__file__": script})
    sys.exit(0)
from pyosys import libyosys as ys
design = ys.Design()
i = 0
while i < len(args):
    a = args[i]
    if a == "-p":
        for cmd in args[i+1].split(";"):
            if cmd.strip():
                ys.run_pass(cmd.strip(), design)
        i += 2
    elif a == "-s":
        with open(args[i+1]) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    ys.run_pass(line, design)
        i += 2
    elif a in ("-q", "-qq"):
        i += 1
    elif a == "-l":
        i += 2
    else:
        ys.run_pass(f"read_verilog {a}", design)
        i += 1
EOF
[ -f netgen-real ] || mv netgen netgen-real
cat > netgen <<'EOF'
#!/bin/sh
exec "$(dirname "$0")/netgen-real" -noconsole "$@"
EOF
chmod +x openroad yosys netgen

# --- magic from source ---
if [ ! -x "$TOOLS/magic/bin/magic" ]; then
    cd /tmp && rm -rf magic-src
    git clone --depth 1 https://github.com/RTimothyEdwards/magic.git magic-src
    cd magic-src
    ./configure --prefix="$TOOLS/magic"
    make -j4 && make install
fi

# --- PDK (all libraries) ---
"$VENV/bin/ciel" enable --pdk-root "$HOME/workspace/pdk" \
    --pdk-family gf180mcu -l all \
    354ca965b3ea7bc881dc849e27f00d1e1d7a2376

echo "PnR toolchain ready:"
PATH="$TOOLS/magic/bin:$VENV/bin:$PATH" sh -c \
  'openroad -version; magic --version | head -1; klayout -v; librelane --version | head -1'
