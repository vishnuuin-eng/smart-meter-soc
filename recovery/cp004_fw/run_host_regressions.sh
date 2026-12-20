#!/bin/bash
# CP004 host regressions: 8 pre-existing suites (build lines from
# test-file headers) + CP003 energy + meter-state suites.
# Sanitizer flags on the two CP003 suites and meter_cal.
set -uo pipefail
cd "$(dirname "$0")/../.."
SAN="-fsanitize=signed-integer-overflow,undefined -fno-sanitize-recover=all"
fail=0
run() {
  local name="$1"; shift
  echo "== $name"
  if "$@" > "/tmp/cp004_$name.log" 2>&1; then
    tail -2 "/tmp/cp004_$name.log" | sed 's/^/   /'
    echo "   ok-checks: $(grep -c '^ok' "/tmp/cp004_$name.log" || true)"
  else
    echo "   FAIL (exit $?)"; tail -20 "/tmp/cp004_$name.log"; fail=1
  fi
}
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_host_test \
  fw/dlms_host_test.c fw/dlms_hdlc.c fw/dlms_block.c \
  fw/dlms_model.c fw/dlms_profile.c fw/profile_flash.c fw/dlms_crypto.c \
  && run dlms_host /tmp/dlms_host_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_assoc_test \
  fw/dlms_assoc_test.c fw/dlms_hdlc.c fw/dlms_block.c fw/dlms_aare.c \
  fw/dlms_model.c fw/dlms_profile.c fw/profile_flash.c fw/dlms_crypto.c \
  && run dlms_assoc /tmp/dlms_assoc_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_crypto_test \
  fw/dlms_crypto_test.c fw/dlms_crypto.c \
  && run dlms_crypto /tmp/dlms_crypto_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -g $SAN -o /tmp/meter_cal_test \
  fw/meter_cal_test.c fw/dlms_model.c -lm \
  && run meter_cal /tmp/meter_cal_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -DOVERLAY_PAYLOAD_HOST \
  -o /tmp/overlay_dlms_test fw/overlay_dlms_test.c \
  fw/overlay_dlms.c fw/dlms_hdlc.c fw/dlms_model.c \
  fw/dlms_profile.c fw/profile_flash.c fw/dlms_crypto.c \
  && run overlay_dlms /tmp/overlay_dlms_test || fail=1
gcc -DOVERLAY_HOST_TEST -I fw fw/overlay_test.c fw/overlay.c \
  fw/dlms_profile.c -o /tmp/overlay_test \
  && run overlay /tmp/overlay_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/pf_test \
  fw/profile_flash_test.c fw/profile_flash.c fw/dlms_profile.c \
  fw/dlms_model.c \
  && run pf_test /tmp/pf_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -o /tmp/sec_test \
  fw/sec_store_test.c fw/sec_store.c fw/dlms_crypto.c \
  fw/profile_flash.c fw/dlms_profile.c fw/dlms_model.c \
  && run sec_test /tmp/sec_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -g $SAN -o /tmp/cp003_energy_test \
  fw/cp003_energy_test.c fw/dlms_model.c \
  && run cp003_energy timeout 300 /tmp/cp003_energy_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -g $SAN -o /tmp/meter_state_test \
  fw/meter_state_test.c fw/meter_state.c fw/dlms_model.c \
  fw/profile_flash.c \
  && run meter_state timeout 60 /tmp/meter_state_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -g $SAN -o /tmp/cp004_state_test \
  fw/cp004_state_test.c fw/meter_state.c fw/dlms_model.c \
  fw/profile_flash.c \
  && run cp004_state timeout 60 /tmp/cp004_state_test || fail=1
gcc -std=c99 -Wall -Wextra -O1 -g $SAN -o /tmp/cp004_metrology_test \
  fw/cp004_metrology_test.c fw/dlms_model.c -lm \
  && run cp004_metrology timeout 120 /tmp/cp004_metrology_test || fail=1
echo "host regressions: $([ $fail -eq 0 ] && echo ALL PASS || echo FAILURES)"
exit $fail
