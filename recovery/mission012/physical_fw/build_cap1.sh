#!/bin/bash
# MISSION012 physical+FW: cap-1 retry of SM-RECOVERY-011 build 2 (owner
# Mission012 authorizes resolving integrated size; 1 build only).
# Integrated: baseline fw sources + authz/audit/keychange (hostbuild-exec)
# retained via 15 --undefined roots + sec_provision root (excluded-cost
# probe), production flags incl -flto, measurement ld = soc_fw.ld minus
# ONLY the 14745 reserve ASSERT line (corrected grep; 011 harness defect
# was grep -v 14745 also deleting a /* */ comment line). Preflight
# (offline, no compile): ld diff must remove exactly 1 line, the ASSERT.
# Refuses rerun if ledger exists. Scratch copy only; fw/ untouched.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
METER="$(cd "$HERE/../../.." && pwd)"
EV="$HERE/evidence"; mkdir -p "$EV/fw_build"
if [ -e "$EV/fw_build/ledger.json" ]; then
  echo "REFUSE: cap-1 already spent (ledger exists)"; exit 3; fi
WORK="$(mktemp -d /tmp/m012_cap1.XXXXXX)"
echo "work=$WORK meter=$METER"
{
echo "toolchain: $(clang --version | head -1)"
mkdir -p "$WORK/tb"; cp -r "$METER/fw" "$WORK/fw"
rm -f "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin"
SRC="$METER/recovery/mission/continuous-hostbuild-exec"
cp "$SRC/authz.c" "$SRC/audit.c" "$SRC/keychange.c" "$SRC/sec_t07.h" "$WORK/fw/"
grep -v 'ASSERT.*14745' "$METER/fw/soc_fw.ld" > "$WORK/fw/soc_fw_meas.ld"
echo "== ld preflight diff (must be exactly the ASSERT line) =="
diff "$METER/fw/soc_fw.ld" "$WORK/fw/soc_fw_meas.ld"; echo "diff_rc=$?"
removed=$(( $(wc -l < "$METER/fw/soc_fw.ld") - $(wc -l < "$WORK/fw/soc_fw_meas.ld") ))
echo "lines_removed=$removed"
if [ "$removed" != "1" ]; then echo "PREFLIGHT_FAIL: build NOT spent"; exit 4; fi
ROOTS="authz_decide authz_channel_allowed authz_is_mutating authz_mutation_trace_ok audit_init audit_ready audit_reserve audit_commit audit_note_denied audit_denied_count audit_head_slot counter_fresh_check keychange_init keychange_begin keychange_commit sec_provision"
UNDEF=""; for r in $ROOTS; do UNDEF="$UNDEF -Wl,--undefined=$r"; done
( cd "$WORK" && clang --target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 \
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
  && /usr/lib/llvm-23/bin/llvm-size -A fw/soc_fw.elf \
  && /usr/lib/llvm-23/bin/llvm-objcopy -O binary fw/soc_fw.elf fw/soc_fw.bin \
  && python3 fw/make_imem_hex.py fw/soc_fw.bin tb/soc_fw.hex )
echo "BUILD_RC=$?"
ls -l "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin" "$WORK/tb/soc_fw.hex" 2>&1
sha256sum "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin" "$WORK/tb/soc_fw.hex" 2>&1
echo "== reference baseline artifacts (011 build1, byte-identical) =="
sha256sum "$METER/fw/soc_fw.elf" "$METER/fw/soc_fw.bin" "$METER/tb/soc_fw.hex"
ls -l "$METER/fw/soc_fw.bin"
/usr/lib/llvm-23/bin/llvm-size -A "$METER/fw/soc_fw.elf"
echo "== integrated authz/sec symbols =="
/usr/lib/llvm-23/bin/llvm-nm --print-size "$WORK/fw/soc_fw.elf" | \
  grep -iE "authz|audit_|keychange|counter_fresh|sec_provision|read_prov" || true
echo "== baseline sec symbols =="
/usr/lib/llvm-23/bin/llvm-nm --print-size "$METER/fw/soc_fw.elf" | \
  grep -iE "sec_|read_prov" || true
} > "$EV/fw_build/build_cap1.log" 2>&1
cat "$EV/fw_build/build_cap1.log"
cp "$WORK/fw/soc_fw.elf" "$WORK/fw/soc_fw.bin" "$WORK/fw/soc_fw.map" \
   "$WORK/fw/soc_fw_meas.ld" "$EV/fw_build/" 2>/dev/null
cp "$WORK/tb/soc_fw.hex" "$EV/fw_build/" 2>/dev/null
python3 - "$EV" "$WORK" "$METER" <<'PYEOF'
import hashlib, json, subprocess, sys
from pathlib import Path
ev, work, meter = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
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
out = {"cap": 1, "spent": 1, "remaining": 0,
       "build": "baseline+authz/audit/keychange 15 roots+sec_provision root, -flto, meas ld (reserve ASSERT line removed only, diff-verified)"}
out["integrated"] = {f: info(work/p) for f, p in
    [("elf","fw/soc_fw.elf"),("bin","fw/soc_fw.bin"),("hex","tb/soc_fw.hex")]}
out["baseline_ref"] = {f: info(meter/p) for f, p in
    [("elf","fw/soc_fw.elf"),("bin","fw/soc_fw.bin"),("hex","tb/soc_fw.hex")]}
s1, s2 = syms(meter/"fw/soc_fw.elf"), syms(work/"fw/soc_fw.elf")
authz = ["authz_decide","authz_channel_allowed","authz_is_mutating",
         "authz_mutation_trace_ok","audit_init","audit_ready","audit_reserve",
         "audit_commit","audit_note_denied","audit_denied_count","audit_head_slot",
         "counter_fresh_check","keychange_init","keychange_begin","keychange_commit"]
out["authz_symbols_B"] = {k: s2.get(k) for k in authz}
out["authz_symbol_sum_B"] = sum(v for v in out["authz_symbols_B"].values() if v)
out["sec_provision_B"] = s2.get("sec_provision")
out["baseline_sec_symbols_B"] = {k: v for k, v in s1.items() if k.startswith("sec_")}
# symbol-level delta attribution (offline analysis of the one build)
delta = {k: s2[k]-s1.get(k,0) for k in s2 if s2[k] != s1.get(k,0)}
out["symbol_delta_B"] = dict(sorted(delta.items(), key=lambda kv: -kv[1]))
out["symbols_removed_B"] = {k: s1[k] for k in s1 if k not in s2}
b1, b2 = out["baseline_ref"]["bin"]["bytes"], out["integrated"]["bin"]["bytes"]
out["sizes"] = dict(baseline_B=b1, integrated_B=b2, delta_B=b2-b1,
    gate_max_B=14745, baseline_gate_margin_B=14745-b1,
    integrated_gate_margin_B=14745-b2, imem_B=16384,
    integrated_reserve_B=16384-b2,
    integrated_reserve_pct=round(100*(16384-b2)/16384, 2),
    baseline_reserve_pct=round(100*(16384-b1)/16384, 2))
(ev/"fw_build/ledger.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["sizes"], indent=1))
print("authz sym sum", out["authz_symbol_sum_B"], "sec_provision", out["sec_provision_B"])
print("symbol delta", out["symbol_delta_B"])
PYEOF
rm -rf "$WORK"
