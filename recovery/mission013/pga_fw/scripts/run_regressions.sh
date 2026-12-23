#!/bin/bash
# MISSION013 FW host regressions (isolated copy): pre-existing DLMS
# suites with direct GET hook installed + new get_overlay_test.
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"
mkdir -p logs
fail=0
run() {
  local name="$1"; shift
  echo "== $name"
  if "$@" > "logs/$name.log" 2>&1; then
    tail -2 "logs/$name.log" | sed 's/^/   /'
    echo "   ok-checks: $(grep -c '^ok' "logs/$name.log" || true)"
  else
    echo "   FAIL (exit $?)"; tail -20 "logs/$name.log"; fail=1
  fi
}
S=fw/src
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/m013_dlms_host_test \
  $S/dlms_host_test.c $S/dlms_hdlc.c $S/dlms_get.c $S/dlms_block.c \
  $S/dlms_model.c $S/dlms_profile.c $S/profile_flash.c $S/dlms_crypto.c \
  && run dlms_host /tmp/m013_dlms_host_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/m013_dlms_assoc_test \
  $S/dlms_assoc_test.c $S/dlms_hdlc.c $S/dlms_get.c $S/dlms_block.c \
  $S/dlms_aare.c $S/dlms_model.c $S/dlms_profile.c $S/profile_flash.c \
  $S/dlms_crypto.c \
  && run dlms_assoc /tmp/m013_dlms_assoc_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -DOVERLAY_PAYLOAD_HOST \
  -o /tmp/m013_overlay_dlms_test $S/overlay_dlms_test.c \
  $S/overlay_dlms.c $S/dlms_hdlc.c $S/dlms_get.c $S/dlms_model.c \
  $S/dlms_profile.c $S/profile_flash.c $S/dlms_crypto.c \
  && run overlay_dlms /tmp/m013_overlay_dlms_test || fail=1
gcc -DOVERLAY_HOST_TEST -I $S $S/overlay_test.c $S/overlay.c \
  $S/dlms_profile.c -o /tmp/m013_overlay_test \
  && run overlay_loader /tmp/m013_overlay_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -DOVERLAY_HOST_TEST -I $S \
  fw/tests/get_overlay_test.c $S/dlms_hdlc.c $S/dlms_get.c \
  $S/dlms_block.c $S/dlms_model.c $S/dlms_profile.c \
  $S/profile_flash.c $S/dlms_crypto.c $S/overlay.c \
  -o /tmp/m013_get_overlay_test \
  && run get_overlay /tmp/m013_get_overlay_test || fail=1
echo "host regressions: $([ $fail -eq 0 ] && echo ALL PASS || echo FAILURES)"
exit $fail
