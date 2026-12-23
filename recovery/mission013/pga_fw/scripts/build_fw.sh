#!/bin/bash
# MISSION013 FW: isolated-copy integrated build (baseline sources +
# authz/audit/keychange roots + sec_provision root, as mission012
# cap-1 measurement) with GET cluster relocated to overlay slots.
# Production soc_fw.ld WITH the 14745 reserve ASSERT: link must
# pass it. Builds twice, sha256 must match (reproducible).
# Also builds GET_MAIN/GET_ONE overlay payloads (<=1152 B window
# ASSERT in overlay.ld) and packs flash images.
# No push; production fw/ untouched. Run from anywhere.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$HERE/fw/src"; EV="$HERE/fw/evidence"; mkdir -p "$EV"
CC=${CC:-clang}
OBJCOPY=/usr/lib/llvm-23/bin/llvm-objcopy
SIZE=/usr/lib/llvm-23/bin/llvm-size
NM=/usr/lib/llvm-23/bin/llvm-nm
echo "toolchain: $($CC --version | head -1)"
FLAGS="--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz -flto
  -fno-jump-tables -ffunction-sections -fdata-sections
  -Wl,--gc-sections -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld"
ROOTS="authz_decide authz_channel_allowed authz_is_mutating
authz_mutation_trace_ok audit_init audit_ready audit_reserve
audit_commit audit_note_denied audit_denied_count audit_head_slot
counter_fresh_check keychange_init keychange_begin keychange_commit
sec_provision"
UNDEF="-Wl,--undefined=memcpy -Wl,--undefined=memset"
for r in $ROOTS; do UNDEF="$UNDEF -Wl,--undefined=$r"; done

for run in 1 2; do
  WORK="$(mktemp -d /tmp/m013_fw.XXXXXX)"
  mkdir -p "$WORK/fw" "$WORK/tb"
  cp "$SRC"/*.c "$SRC"/*.h "$SRC"/*.ld "$SRC"/*.S "$SRC"/*.py "$WORK/fw/"
  ( cd "$WORK" && $CC $FLAGS $UNDEF -Wl,-Map=fw/soc_fw.map \
      -DDLMS_CRYPTO_HW_AES -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY \
      -T fw/soc_fw.ld \
      fw/boot.S fw/main.c fw/dlms_model.c fw/dlms_hdlc.c \
      fw/dlms_profile.c fw/profile_flash.c fw/spi_flash.c \
      fw/dlms_crypto.c fw/sec_store.c fw/overlay.c fw/lib.c \
      fw/authz.c fw/audit.c fw/keychange.c \
      -o fw/soc_fw.elf \
    && $SIZE fw/soc_fw.elf && $SIZE -A fw/soc_fw.elf \
    && $OBJCOPY -O binary fw/soc_fw.elf fw/soc_fw.bin \
    && python3 fw/make_imem_hex.py fw/soc_fw.bin tb/soc_fw.hex )
  echo "run$run bin_bytes=$(stat -c%s "$WORK/fw/soc_fw.bin")"
  sha256sum "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin" "$WORK/tb/soc_fw.hex"
  if [ "$run" = 1 ]; then
    cp "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin" "$WORK/fw/soc_fw.map" "$EV/"
    cp "$WORK/tb/soc_fw.hex" "$EV/"
    $NM --print-size --size-sort "$EV/soc_fw.elf" > "$EV/symbols.txt"
  else
    cmp "$EV/soc_fw.bin" "$WORK/fw/soc_fw.bin" && echo "REPRODUCIBLE bin identical"
    cmp "$EV/soc_fw.elf" "$WORK/fw/soc_fw.elf" && echo "REPRODUCIBLE elf identical"
    cmp "$EV/soc_fw.hex" "$WORK/tb/soc_fw.hex" && echo "REPRODUCIBLE hex identical"
  fi
  rm -rf "$WORK"
done

# GET overlay payloads
for slot in get_main get_one get_profile get_trunc; do
  WORK="$(mktemp -d /tmp/m013_ovl.XXXXXX)"
  mkdir -p "$WORK/fw"; cp "$SRC"/*.c "$SRC"/*.h "$SRC"/*.ld "$SRC"/*.py "$WORK/fw/"
  sed "s/overlay_dlms_entry/overlay_${slot}_entry/" "$WORK/fw/overlay.ld" \
      > "$WORK/fw/overlay_${slot}.ld"
  ( cd "$WORK" && $CC $FLAGS -Wall -Wextra -T "fw/overlay_${slot}.ld" \
      "fw/overlay_${slot}.c" -o "fw/overlay_${slot}.elf" \
    && $SIZE "fw/overlay_${slot}.elf" \
    && $OBJCOPY -O binary "fw/overlay_${slot}.elf" "fw/overlay_${slot}.bin" \
    && python3 fw/pack_overlay.py "fw/overlay_${slot}.bin" \
         "fw/overlay_${slot}.img" )
  echo "$slot payload_bytes=$(stat -c%s "$WORK/fw/overlay_${slot}.bin") img_bytes=$(stat -c%s "$WORK/fw/overlay_${slot}.img")"
  sha256sum "$WORK/fw/overlay_${slot}.bin" "$WORK/fw/overlay_${slot}.img"
  cp "$WORK/fw/overlay_${slot}.elf" "$WORK/fw/overlay_${slot}.bin" \
     "$WORK/fw/overlay_${slot}.img" "$EV/"
  $NM --print-size --size-sort "$EV/overlay_${slot}.elf" \
      > "$EV/overlay_${slot}_symbols.txt"
  rm -rf "$WORK"
done
echo "BUILD_OK"
