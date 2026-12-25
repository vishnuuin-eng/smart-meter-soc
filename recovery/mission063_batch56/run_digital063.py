#!/usr/bin/env python3
"""Mission063 Batch5 bounded digital regression.

Icarus: every tb/tb_*.v, 60 s run cap each, explicit-verdict classification
from source (PASS+FAIL strings) vs print-only. Verilator: lint chip_top +
bounded subset builds (aes128, soc_fw, overlay) -- full 35-TB Verilator
sweep is NOT run here (see DIGITAL_REGRESSION_063.md audit).
Firmware: rebuild to logs/ with the pinned clang command from
fw/build_soc_fw.sh (outputs redirected, tree not mutated), size vs 16 KB.
Writes results063.json. Exit 1 if any explicit-verdict TB fails/times out.
"""
import hashlib, json, re, subprocess, time
from pathlib import Path

METER = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
LOGS = OUT / "logs"; LOGS.mkdir(exist_ok=True)
RTL = sorted(p for p in (METER / "rtl").glob("*.v") if p.name != "chip_pads.v")
HEX = {  # tb -> SOC_TEST_HEX (run_verilator.sh map + tb_overlay fix)
 "tb_soc_fw": "tb/soc_fw.hex", "tb_soc_dlms": "tb/soc_fw.hex",
 "tb_soc_irq": "tb/soc_irq_test.hex", "tb_soc_lcd": "tb/soc_lcd.hex",
 "tb_soc_relay": "tb/soc_relay.hex", "tb_soc_rtc": "tb/soc_rtc.hex",
 "tb_soc_spi": "tb/soc_spi.hex", "tb_soc_uart": "tb/soc_uart.hex",
 "tb_reset_sync": "tb/soc_test.hex", "tb_overlay": "tb/overlay_test.hex"}
PRINT_ONLY = {"tb_metrology","tb_mux","tb_post","tb_post_serial","tb_small",
              "tb_v3","tb_v4","tb_robust","tb_cic_bits"}

def run(cmd, timeout, cwd=METER):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout + p.stderr, round(time.time()-t0, 2)
    except subprocess.TimeoutExpired as e:
        return "TIMEOUT", (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""), round(time.time()-t0, 2)

def verdict(name, rc, out):
    if name in PRINT_ONLY: return "PRINT_ONLY"
    if rc == "TIMEOUT": return "TIMEOUT"
    if re.search(r"\bFAIL\b|ERROR", out): return "FAIL"
    if re.search(r"\bPASS\b", out): return "PASS"
    return "NO_VERDICT"

results = {"icarus": [], "verilator": {}, "firmware": {}}
for tb in sorted((METER / "tb").glob("tb_*.v")):
    name = tb.stem
    src = tb.read_text(errors="replace")
    explicit = bool(re.search(r"\bPASS\b", src) and re.search(r"\bFAIL\b", src))
    sim = LOGS / f"sim_{name}"
    cmd = ["iverilog", "-o", str(sim)]
    if name in HEX: cmd.append(f'-DSOC_TEST_HEX="{HEX[name]}"')
    cmd += [str(tb)] + [str(p) for p in RTL]
    rc, out, dt = run(cmd, 120)
    if rc != 0:
        v, rout, rdt = "BUILD_FAIL", out, 0
    else:
        plus = ["+FILE=tb/samples.hex"] if name in ("tb_robust", "tb_v4") else []
        # tb_droop_comp reads droop_*.hex from cwd, but soc_mem (in the
        # all-RTL compile) defaults to tb/soc_test.hex: sandbox cwd with
        # both, else a $readmemh ERROR masks the real PASS (063 finding).
        cwd = METER
        if name == "tb_droop_comp":
            cwd = LOGS / "droop_cwd"; (cwd / "tb").mkdir(parents=True, exist_ok=True)
            for f in ["droop_in.hex", "droop_expected.hex"]:
                (cwd / f).write_bytes((METER / "tb" / f).read_bytes())
            (cwd / "tb/soc_test.hex").write_bytes((METER / "tb/soc_test.hex").read_bytes())
        rc2, rout, rdt = run(["vvp", str(sim)] + plus, 60, cwd=cwd)
        v = verdict(name, rc2, rout)
    (LOGS / f"icarus_{name}.log").write_text(rout)
    results["icarus"].append({"tb": name, "explicit_verdict_in_source": explicit,
        "verdict": v, "compile_s": dt, "run_s": rdt,
        "tail": rout.strip().splitlines()[-1][:160] if rout.strip() else ""})
    print(name, v, f"({dt}+{rdt}s)", flush=True)
    sim.unlink(missing_ok=True)

# Verilator lint (same waivers as tb/run_verilator.sh)
rc, out, dt = run(["verilator", "--lint-only", "-Wall", "--top-module", "chip_top",
    "-Wno-UNOPTFLAT", "-Wno-BLKSEQ", "-Wno-DECLFILENAME", "-Wno-PINCONNECTEMPTY",
    "-Wno-UNUSEDSIGNAL", "-Wno-WIDTHEXPAND"] + [str(p) for p in RTL], 300)
(LOGS / "verilator_lint_chip_top.log").write_text(out)
results["verilator"]["lint_chip_top"] = {"verdict": "PASS" if rc == 0 else "FAIL", "s": dt}
print("verilator lint", results["verilator"]["lint_chip_top"], flush=True)

for name in ["tb_aes128", "tb_soc_fw", "tb_overlay"]:
    tb = METER / "tb" / f"{name}.v"
    top = re.search(r"^module\s+(\w+)", tb.read_text(), re.M).group(1)
    obj = LOGS / f"vobj_{name}"
    cmd = ["verilator", "--binary", "--timing", "-j", "2", "--top-module", top,
           "-Wno-fatal", "--Mdir", str(obj)]
    if name in HEX: cmd.append(f'-DSOC_TEST_HEX="{HEX[name]}"')
    cmd += [str(tb)] + [str(p) for p in RTL]
    rc, out, dt = run(cmd, 300)
    (LOGS / f"verilator_build_{name}.log").write_text(out)
    if rc != 0:
        results["verilator"][name] = {"verdict": "BUILD_FAIL", "build_s": dt}
    else:
        rc2, rout, rdt = run([str(obj / f"V{top}")], 120)
        (LOGS / f"verilator_run_{name}.log").write_text(rout)
        results["verilator"][name] = {"verdict": verdict(name, rc2, rout),
                                      "build_s": dt, "run_s": rdt}
    print("verilator", name, results["verilator"][name], flush=True)

# Firmware rebuild (pinned clang 23.1.8, outputs into logs/)
elf, binf = LOGS / "soc_fw063.elf", LOGS / "soc_fw063.bin"
srcs = ["fw/boot.S","fw/main.c","fw/dlms_model.c","fw/dlms_hdlc.c","fw/dlms_profile.c",
        "fw/profile_flash.c","fw/spi_flash.c","fw/dlms_crypto.c","fw/sec_store.c",
        "fw/overlay.c","fw/lib.c"]
rc, out, dt = run(["clang", "--target=riscv32", "-march=rv32imc_zicsr", "-mabi=ilp32",
    "-Oz", "-flto", "-fno-jump-tables", "-ffunction-sections", "-fdata-sections",
    "-Wl,--gc-sections", "-Wl,--undefined=memcpy", "-Wl,--undefined=memset",
    "-ffreestanding", "-nostdlib", "-nostartfiles", "-fuse-ld=lld",
    "-DDLMS_CRYPTO_HW_AES", "-DPF_INIT_IN_OVERLAY", "-DPF_APPEND_IN_OVERLAY",
    "-T", "fw/soc_fw.ld"] + srcs + ["-o", str(elf)], 300)
(LOGS / "fw_build.log").write_text(out)
if rc == 0:
    run(["/usr/lib/llvm-23/bin/llvm-objcopy", "-O", "binary", str(elf), str(binf)], 60)
    _, size_out, _ = run(["/usr/lib/llvm-23/bin/llvm-size", str(elf)], 60)
    data, committed = binf.read_bytes(), (METER / "fw/soc_fw.bin").read_bytes()
    results["firmware"] = {
        "bin_bytes": len(data), "imem_bytes": 16384,
        "reserve_bytes": 16384 - len(data),
        "reserve_pct": round(100 * (16384 - len(data)) / 16384, 2),
        "reserve_gate_10pct": "PASS" if len(data) <= 0.9 * 16384 else "FAIL",
        "sha256": hashlib.sha256(data).hexdigest(),
        "committed_bin_bytes": len(committed),
        "byte_identical_to_committed": data == committed,
        "llvm_size": size_out.strip().splitlines()[-1].strip()}
print("firmware", results["firmware"], flush=True)

(OUT / "results063.json").write_text(json.dumps(results, indent=1))
bad = [r for r in results["icarus"] if r["verdict"] not in ("PASS", "PRINT_ONLY")]
bad += [{"tb": k, **v} for k, v in results["verilator"].items() if v["verdict"] != "PASS"]
print(f"SUMMARY icarus={len(results['icarus'])} bad={len(bad)} {bad}")
raise SystemExit(1 if bad else 0)
