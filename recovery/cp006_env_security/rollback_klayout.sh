#!/bin/bash
# CP006: KLayout rollback. APPROVAL-GATED (--i-approve-apt).
# Default: downgrade to apt klayout=0.28.16-0ubuntu0.24.04.1
# (noble-updates/universe) via temporary azure-only sources —
# system sources are never edited; cogentco mirror hangs via proxy.
# --remove: uninstall klayout instead.
# After rollback the gf180mcu foundry DRC deck is BLOCKED again
# (0.28 DeepShapeStore crash); Magic DRC path is unaffected.
# Workspace tools/PDK/firmware are never touched.
set -euo pipefail
APPROVED=0; MODE=downgrade
for a in "$@"; do case "$a" in
  --i-approve-apt) APPROVED=1;;
  --remove) MODE=remove;;
  *) echo "unknown arg: $a" >&2; exit 2;;
esac; done
if [ "$APPROVED" -ne 1 ]; then
  echo "BLOCKED: rollback needs explicit approval. Re-run with --i-approve-apt [--remove]." >&2
  exit 3
fi
SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  if sudo -n true 2>/dev/null; then SUDO="sudo -n";
  else echo "BLOCKED: not root and no passwordless sudo." >&2; exit 3; fi
fi
if ! /usr/bin/python3 -c "
import fcntl,sys
for path in ('/var/lib/apt/lists/lock','/var/lib/dpkg/lock-frontend'):
    try:
        f=open(path,'r+'); fcntl.lockf(f,fcntl.LOCK_EX|fcntl.LOCK_NB); f.close()
    except OSError:
        sys.exit(1)
" 2>/dev/null; then
  echo "BLOCKED: apt/dpkg lock held; wait and retry." >&2; exit 4
fi
echo "before: $(klayout -v 2>/dev/null || echo absent) $(dpkg-query -W -f='${Version}' klayout 2>/dev/null || true)"
export DEBIAN_FRONTEND=noninteractive
if [ "$MODE" = remove ]; then
  timeout 300 $SUDO apt-get remove -y klayout
else
  TMP="$(mktemp -d "${TMPDIR:-/tmp}/kl_rollback.XXXXXX")"; trap 'rm -rf "$TMP"' EXIT
  cat > "$TMP/azure.sources" <<'EOF'
Types: deb
URIs: http://azure.archive.ubuntu.com/ubuntu
Suites: noble noble-updates noble-backports noble-security
Components: main restricted universe multiverse
Signed-By: /usr/share/keyrings/ubuntu-archive-keyring.gpg
EOF
  APT="$SUDO apt-get -o Dir::Etc::sourcelist=$TMP/azure.sources -o Dir::Etc::sourceparts=- -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::Retries=1"
  timeout 300 $APT update
  timeout 300 $APT install -y --allow-downgrades --no-install-recommends \
    "klayout=0.28.16-0ubuntu0.24.04.1"
fi
echo "after: $(klayout -v 2>/dev/null || echo absent) $(dpkg-query -W -f='${Version}' klayout 2>/dev/null || true)"
echo "NOTE: foundry KLayout DRC BLOCKED again on 0.28/absent (D-05 reopened for KLayout); Magic path unaffected."
