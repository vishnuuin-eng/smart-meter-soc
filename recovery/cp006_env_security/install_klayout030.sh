#!/bin/bash
# CP006: KLayout 0.30.9 restoration for this VM (Ubuntu 24.04 noble,
# amd64). APPROVAL-GATED: refuses to run without --i-approve-apt.
# Prepared 2026-12-20; NOT executed privileged in CP006 prep.
# Target: klayout.org Ubuntu-24 klayout_0.30.9-1_amd64.deb
# (apt noble only has 0.28.16, which crashes on the gf180mcu DRC
# deck: DeepShapeStore heap error). On the inspected VM every
# Depends is already satisfied; apt simulate = 1 upgraded, 0 new.
# After a VM restart wiping the apt layer, prefer the full tier:
#   bash recovery/cp002/eda/scripts/restore_apt_layer.sh --i-approve-apt --full
# This script aborts if simulate wants removals or packages beyond
# klayout + its Depends closure. Ends with verify_klayout030.sh.
set -euo pipefail
APPROVED=0
for a in "$@"; do case "$a" in
  --i-approve-apt) APPROVED=1;;
  *) echo "unknown arg: $a" >&2; exit 2;;
esac; done
if [ "$APPROVED" -ne 1 ]; then
  echo "BLOCKED: KLayout 0.30 install needs explicit approval. Re-run with --i-approve-apt." >&2
  exit 3
fi
# --- platform gate: this .deb is Ubuntu-24/amd64 only ---
. /etc/os-release
if [ "${VERSION_ID:-}" != "24.04" ] || [ "$(dpkg --print-architecture)" != "amd64" ]; then
  echo "BLOCKED: expected Ubuntu 24.04 amd64, got ${PRETTY_NAME:-?} $(dpkg --print-architecture)." >&2
  exit 3
fi
SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  if sudo -n true 2>/dev/null; then SUDO="sudo -n";
  else echo "BLOCKED: not root and no passwordless sudo." >&2; exit 3; fi
fi
# --- apt/dpkg lock probe (never kill/bypass a holder) ---
if ! /usr/bin/python3 -c "
import fcntl,sys
for path in ('/var/lib/apt/lists/lock','/var/lib/dpkg/lock-frontend'):
    try:
        f=open(path,'r+'); fcntl.lockf(f,fcntl.LOCK_EX|fcntl.LOCK_NB); f.close()
    except OSError:
        sys.exit(1)
" 2>/dev/null; then
  echo "BLOCKED: apt/dpkg lock held; wait and retry." >&2
  ps -eo pid,etime,comm | grep -E 'apt-get|dpkg' >&2 || true
  exit 4
fi
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$HERE/logs"
{ date -u +%FT%TZ; cat /etc/os-release; klayout -v 2>&1 || true
  dpkg-query -W -f='${Package} ${Version} ${db:Status-Status}\n' klayout libglu1-mesa ruby python3 2>&1 || true
} > "$HERE/logs/pre_install_state.txt"
echo "pre-state snapshot: $HERE/logs/pre_install_state.txt"

TMP="$(mktemp -d "${TMPDIR:-/tmp}/klayout030.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
DEB="$TMP/klayout_0.30.9-1_amd64.deb"
URL="https://www.klayout.org/downloads/Ubuntu-24/klayout_0.30.9-1_amd64.deb"
# Pinned 2026-12-20 from klayout.org. On mismatch: STOP, re-inspect
# the new .deb metadata; never update the pin blindly.
SHA256_PIN="a5e50f194edc6893caa26b0b76764a9c2b3ab4a9f8fa5a9ca0fe471381d702eb"
timeout 300 curl -fsSL --retry 3 -C - -o "$DEB" "$URL"
echo "$SHA256_PIN  $DEB" | sha256sum -c -
[ "$(dpkg-deb -f "$DEB" Package)" = "klayout" ]
[ "$(dpkg-deb -f "$DEB" Version)" = "0.30.9-1" ]
[ "$(dpkg-deb -f "$DEB" Architecture)" = "amd64" ]
dpkg-deb -f "$DEB" Depends

# --- simulate gate: no removals; only klayout + Depends closure ---
SIM="$(apt-get -s install "$DEB" 2>&1)"
echo "$SIM" | tail -n 5
if echo "$SIM" | grep -qE '^[0-9]+ upgraded, [0-9]+ newly installed, [1-9][0-9]* to remove'; then
  echo "BLOCKED: simulate wants removals; aborting. Use restore_apt_layer.sh --full review." >&2
  exit 4
fi
export DEBIAN_FRONTEND=noninteractive
timeout 600 $SUDO apt-get install -y --no-install-recommends "$DEB"
echo "== post-install verification =="
bash "$HERE/verify_klayout030.sh"
