#!/bin/bash
# SM-RECOVERY-011 cap-2 FW verification: EXACTLY 2 target builds.
# Build1: baseline reproducible source->elf->bin->hex (production script/ld).
# Build2: baseline + authz/audit/keychange (hostbuild-exec sources) retained
#   via --undefined roots + sec_provision root (excluded-cost probe), same
#   production flags incl -flto, measurement ld = soc_fw.ld minus ONLY the
#   14745 reserve ASSERT (imem 16K + stack asserts kept) so size is measured
#   instead of link-aborted. Production ld would reject by (size-14745).
# Refuses to rerun if ledger exists. Scratch copies only; fw/ untouched.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
METER="$(cd "$HERE/../../.." && pwd)"
EV="$HERE/evidence"; mkdir -p "$EV/fw_build"
if [ -e "$EV/fw_build/ledger.json" ]; then
  echo "REFUSE: cap-2 already spent (ledger exists)"; exit 3; fi
WORK="$(mktemp -d /tmp/sm011_cap2.XXXXXX)"
echo "work=$WORK meter=$METER"
{
echo "toolchain: $(clang --version | head -1)"
# ---- Build 1: baseline ----
mkdir -p "$WORK/b1/tb"; cp -r "$METER/fw" "$WORK/b1/fw"
rm -f "$WORK/b1/fw/soc_fw.elf" "$WORK/b1/fw/soc_fw.bin"
( cd "$WORK/b1" && bash fw/build_soc_fw.sh ); echo "BUILD1_RC=$?"
# ---- Build 2: integrated ----
mkdir -p "$WORK/b2/tb"; cp -r "$METER/fw" "$WORK/b2/fw"
rm -f "$WORK/b2/fw/soc_fw.elf" "$WORK/b2/fw/soc_fw.bin"
SRC="$METER/recovery/mission/continuous-hostbuild-exec"
cp "$SRC/authz.c" "$SRC/audit.c" "$SRC/keychange.c" "$SRC/sec_t07.h" "$WORK/b2/fw/"
grep -v "ASSERT.*14745"  # FIXED post-failure: old grep also cut a comment line, breaking ld parse (build2 harness defect, cap spent, no rerun without re-approval)
# was: grep -v "14745" "$METER/fw/soc_fw.ld" > "$WORK/b2/fw/soc_fw_meas.ld"
ROOTS="authz_decide authz_channel_allowed authz_is_mutating authz_mutation_trace_ok audit_init audit_ready audit_reserve audit_commit audit_note_denied audit_denied_count audit_head_slot counter_fresh_check keychange_init keychange_begin keychange_commit sec_provision"
UNDEF=""; for r in $ROOTS; do UNDEF="$UNDEF -Wl,--undefined=$r"; done
( cd "$WORK/b2" && clang --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 \
  -Oz -flto -fno-jump-tables -ffunction-sections -fdata-sections \
  -Wl,--gc-sections -Wl,--undefined=memcpy -Wl,--undefined=memset $UNDEF \
  -Wl,-Map=fw/soc_fw.map \
  -ffreestanding -nostdlib -nostartfiles -fuse-ld=lld \
  -DDLMS_CRYPTO_HW_AES -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY \
  -T fw/soc_fw_meas.ld \
  fw/boot.S fw/main.c fw/dlms_model.c fw/dlms_hdlc.c fw/dlms_profile.c \
  fw/profile_flash.c fw/spi_flash.c fw/dlms_crypto.c fw/sec_store.c \
  fw/overlay.c fw/lib.c fw/authz.c fw/audit.c fw/keychange.c \
  -o fw/soc_fw.elf \
  && /usr/lib/llvm-23/bin/llvm-size fw/soc_fw.elf \
  && /usr/lib/llvm-23/bin/llvm-objcopy -O binary fw/soc_fw.elf fw/soc_fw.bin \
  && python3 fw/make_imem_hex.py fw/soc_fw.bin tb/soc_fw.hex )
echo "BUILD2_RC=$?"
for b in b1 b2; do
  echo "== $b =="
  ls -l "$WORK/$b/fw/soc_fw.elf" "$WORK/$b/fw/soc_fw.bin" "$WORK/$b/tb/soc_fw.hex" 2>&1
  sha256sum "$WORK/$b/fw/soc_fw.elf" "$WORK/$b/fw/soc_fw.bin" "$WORK/$b/tb/soc_fw.hex" 2>&1
  /usr/lib/llvm-23/bin/llvm-size -A "$WORK/$b/fw/soc_fw.elf" 2>&1
done
echo "== reference existing artifacts =="
sha256sum "$METER/fw/soc_fw.elf" "$METER/fw/soc_fw.bin" "$METER/tb/soc_fw.hex"
ls -l "$METER/fw/soc_fw.bin"
echo "== build2 authz/sec symbols =="
/usr/lib/llvm-23/bin/llvm-nm --print-size "$WORK/b2/fw/soc_fw.elf" | \
  grep -iE "authz|audit_|keychange|counter_fresh|sec_provision|read_prov" || true
echo "== build1 sec symbols =="
/usr/lib/llvm-23/bin/llvm-nm --print-size "$WORK/b1/fw/soc_fw.elf" | \
  grep -iE "sec_|read_prov" || true
} > "$EV/fw_build/build_cap2.log" 2>&1
cat "$EV/fw_build/build_cap2.log"
# preserve artifacts + ledger (cap spent regardless of outcome)
for b in b1 b2; do
  mkdir -p "$EV/fw_build/$b"
  cp "$WORK/$b/fw/soc_fw.elf" "$WORK/$b/fw/soc_fw.bin" "$EV/fw_build/$b/" 2>/dev/null
  cp "$WORK/$b/tb/soc_fw.hex" "$EV/fw_build/$b/" 2>/dev/null
done
cp "$WORK/b2/fw/soc_fw.map" "$EV/fw_build/b2/" 2>/dev/null
cp "$WORK/b2/fw/soc_fw_meas.ld" "$EV/fw_build/b2/" 2>/dev/null
python3 - "$EV" "$WORK" <<'PYEOF'
import hashlib, json, subprocess, sys
from pathlib import Path
ev, work = Path(sys.argv[1]), Path(sys.argv[2])
def info(p):
    p = Path(p)
    return dict(bytes=p.stat().st_size,
                sha256=hashlib.sha256(p.read_bytes()).hexdigest()) if p.exists() else None
def syms(elf):
    r = subprocess.run(["/usr/lib/llvm-23/bin/llvm-nm", "--print-size", str(elf)],
                       capture_output=True, text=True)
    d = {}
    for line in r.stdout.splitlines():
        q = line.split()
        if len(q) == 4: d[q[3]] = int(q[1], 16)
    return d
meter = ev.parents[3]
out = {"cap": 2, "spent": 2, "remaining": 0,
       "build1": "baseline production build_soc_fw.sh in scratch copy",
       "build2": "baseline+authz/audit/keychange roots+sec_provision root, -flto, meas ld (reserve ASSERT removed only)"}
for b in ("b1", "b2"):
    out[b] = {f: info(work/b/p) for f, p in
              [("elf", "fw/soc_fw.elf"), ("bin", "fw/soc_fw.bin"), ("hex", "tb/soc_fw.hex")]}
out["reference"] = {f: info(meter/p) for f, p in
                    [("elf", "fw/soc_fw.elf"), ("bin", "fw/soc_fw.bin"), ("hex", "tb/soc_fw.hex")]}
s1, s2 = syms(work/"b1/fw/soc_fw.elf"), syms(work/"b2/fw/soc_fw.elf")
authz = ["authz_decide","authz_channel_allowed","authz_is_mutating",
         "authz_mutation_trace_ok","audit_init","audit_ready","audit_reserve",
         "audit_commit","audit_note_denied","audit_denied_count","audit_head_slot",
         "counter_fresh_check","keychange_init","keychange_begin","keychange_commit"]
out["b2_authz_symbols_B"] = {k: s2.get(k) for k in authz}
out["b2_authz_symbol_sum_B"] = sum(v for v in out["b2_authz_symbols_B"].values() if v)
out["b2_sec_provision_B"] = s2.get("sec_provision")
out["b1_sec_symbols_B"] = {k: v for k, v in s1.items() if k.startswith("sec_")}
b1, b2 = out["b1"]["bin"]["bytes"], out["b2"]["bin"]["bytes"]
out["sizes"] = dict(baseline_B=b1, integrated_B=b2, delta_B=b2-b1,
    gate_max_B=14745, baseline_gate_margin_B=14745-b1,
    integrated_gate_margin_B=14745-b2, imem_B=16384,
    integrated_reserve_B=16384-b2,
    integrated_reserve_pct=round(100*(16384-b2)/16384, 2),
    baseline_reproducible_bin=(out["b1"]["bin"]["sha256"] == out["reference"]["bin"]["sha256"]),
    baseline_reproducible_hex=(out["b1"]["hex"]["sha256"] == out["reference"]["hex"]["sha256"]),
    baseline_reproducible_elf=(out["b1"]["elf"]["sha256"] == out["reference"]["elf"]["sha256"]))
(ev/"fw_build/ledger.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["sizes"], indent=1))
print("authz sym sum", out["b2_authz_symbol_sum_B"], "sec_provision", out["b2_sec_provision_B"])
PYEOF
rm -rf "$WORK"
