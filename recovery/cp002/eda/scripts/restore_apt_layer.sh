#!/bin/bash
# CP002-04 apt/root restoration operation. APPROVAL-GATED: refuses to run
# without --i-approve-apt (owner/parent approval for system package changes).
# Restores only the apt layer that VM restart wipes; workspace tools/PDK and
# the iverilog -B wrapper need no apt. Full historical route (pip venv, magic
# source build, ciel PDK) remains pnr/install_tools.sh -- do not rerun that
# wholesale when only libGLU/klayout/verilator/ruby are missing.
#
# Tiers:
#   --minimal (default): libglu1-mesa (magic tclmagic.so runtime dep)
#   --full: + ruby verilator iverilog yosys tcl-dev tk-dev libcairo2-dev
#           libglu1-mesa-dev freeglut3-dev, then KLayout >=0.30 .deb from
#           klayout.org (apt 0.28 crashes on GF180 DRC deck, install_tools.sh)
# Safety: root or passwordless sudo verified non-interactively; apt lock
# checked (never kill a holder, never bypass); azure mirror only via a temp
# sources file (stock cogentco mirror hangs through proxy -- observed
# 2026-12-20: system apt-get update pid 1739 held lists lock >13 min);
# every apt call timeout-bounded; set -euo pipefail; ends with env_check full.
set -euo pipefail
APPROVED=0; TIER=minimal
for a in "$@"; do case "$a" in
  --i-approve-apt) APPROVED=1;;
  --full) TIER=full;; --minimal) TIER=minimal;;
  *) echo "unknown arg: $a" >&2; exit 2;;
esac; done
if [ "$APPROVED" -ne 1 ]; then
  echo "BLOCKED: apt restoration needs explicit approval. Re-run with --i-approve-apt [--full]." >&2
  exit 3
fi
SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  if sudo -n true 2>/dev/null; then SUDO="sudo -n";
  else echo "BLOCKED: not root and no passwordless sudo (sudo -n true failed)." >&2; exit 3; fi
fi
# fuser misses this POSIX lock (observed CP002-04); probe with fcntl instead.
if ! /usr/bin/python3 -c "
import fcntl,sys
for path in ('/var/lib/apt/lists/lock','/var/lib/dpkg/lock-frontend'):
    try:
        f=open(path,'r+'); fcntl.lockf(f,fcntl.LOCK_EX|fcntl.LOCK_NB); f.close()
    except OSError:
        sys.exit(1)
" 2>/dev/null; then
  echo "BLOCKED: apt/dpkg lock held by another process; not killing/bypassing. Wait and retry." >&2
  ps -eo pid,etime,comm | grep -E 'apt-get|dpkg' >&2 || true
  exit 4
fi
TMP="$(mktemp -d "${TMPDIR:-/tmp}/restore_apt.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
cat > "$TMP/azure.sources" <<'EOF'
Types: deb
URIs: http://azure.archive.ubuntu.com/ubuntu
Suites: noble noble-updates noble-backports noble-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
APT="$SUDO apt-get -o Dir::Etc::sourcelist=$TMP/azure.sources -o Dir::Etc::sourceparts=- -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::Retries=1"
export DEBIAN_FRONTEND=noninteractive
timeout 300 $APT update
if [ "$TIER" = minimal ]; then
  timeout 300 $APT install -y --no-install-recommends libglu1-mesa
else
  timeout 600 $APT install -y --no-install-recommends \
    libglu1-mesa libglu1-mesa-dev ruby verilator iverilog yosys \
    tcl-dev tk-dev libcairo2-dev freeglut3-dev
  if ! klayout -v 2>/dev/null | grep -q 'KLayout 0.3'; then
    timeout 180 curl -fsSL -o "$TMP/klayout.deb" \
      https://www.klayout.org/downloads/Ubuntu-24/klayout_0.30.9-1_amd64.deb
    timeout 300 $SUDO apt-get install -y "$TMP/klayout.deb"
  fi
fi
METER_ROOT="$HOME/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter"
echo "== post-restore readiness (full gate) =="
bash "$METER_ROOT/recovery/env_check.sh"
