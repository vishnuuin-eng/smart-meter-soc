#!/usr/bin/env python3
"""Mission028 part1: reproduce Mission027 checker false passes, offline 0 sims.

Copies mission027/power_bias/{check_power_bias_static.py,
trim_bias_variant.spice} UNCHANGED into a disposable temp dir (sha256
verified before/after), runs the original checker there on (a) the
unmodified netlist and (b) copies with each servo device
Xmp_inp/Xmp_inn/Xmn_mir_d/Xmn_mir_o removed individually.
The original checker has no need() entry for those four devices, so
each removal is expected to still print ALL PASS: a saved false pass.
Originals in mission027 are never written. Output:
reproduce027_output.txt next to this script.
"""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC_DIR = HERE.parent.parent / "mission027" / "power_bias"
CHECKER = "check_power_bias_static.py"
SPICE = "trim_bias_variant.spice"
REMOVE = ["Xmp_inp", "Xmp_inn", "Xmn_mir_d", "Xmn_mir_o"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_case(spice_text):
    """Run original checker unchanged in a fresh disposable dir."""
    with tempfile.TemporaryDirectory(prefix="m028_repro027_") as td:
        td = Path(td)
        shutil.copyfile(SRC_DIR / CHECKER, td / CHECKER)
        (td / SPICE).write_text(spice_text)
        assert sha(td / CHECKER) == sha(SRC_DIR / CHECKER), "checker copy changed"
        r = subprocess.run([sys.executable, CHECKER], cwd=td,
                           capture_output=True, text=True)
        out = (td / "checker_output.txt").read_text() \
            if (td / "checker_output.txt").exists() else ""
        return r.returncode, r.stdout, out


def main():
    orig_checker_sha = sha(SRC_DIR / CHECKER)
    orig_spice_sha = sha(SRC_DIR / SPICE)
    spice = (SRC_DIR / SPICE).read_text()
    lines = [
        "Mission028 part1 reproduce027: original checker UNCHANGED on disposable copies",
        f"original checker sha256={orig_checker_sha}",
        f"original spice   sha256={orig_spice_sha}",
        "0 sims; mission027 files not modified (hashes re-checked at end)",
        "",
    ]
    rc, stdout, _ = run_case(spice)
    lines += [f"[control] unmodified trim_bias_variant.spice: exit={rc}",
              stdout.rstrip(), ""]
    false_passes = 0
    for name in REMOVE:
        mut, n = re.subn(rf"(?m)^{name} .*\n", "", spice)
        assert n == 1, f"{name}: removed {n} lines, expected 1"
        rc, stdout, _ = run_case(mut)
        verdict = "FALSE PASS (checker still ALL PASS)" if rc == 0 \
            else "rejected"
        false_passes += (rc == 0)
        lines += [f"[remove {name}] exit={rc} -> {verdict}",
                  stdout.rstrip(), ""]
    assert sha(SRC_DIR / CHECKER) == orig_checker_sha
    assert sha(SRC_DIR / SPICE) == orig_spice_sha
    lines += [
        f"false_passes={false_passes}/4 servo-device removals",
        "root cause: check_power_bias_static.py need() covers Xpd_nb/Xpd_vx/"
        "Xpu_pb/Xseed/Xnb_diode/Xmp_ref/Xmp_out/Xmtail only; the servo pair "
        "and NMOS mirror load are never required, and no current-direction/"
        "KCL check exists (see README.md nt-node KCL proof).",
        "mission027 originals unchanged: sha256 verified",
    ]
    out = "\n".join(lines) + "\n"
    (HERE / "reproduce027_output.txt").write_text(out)
    print(out, end="")
    # Success of THIS script = false passes reproduced (4/4), not checker pass.
    return 0 if false_passes == 4 else 1


if __name__ == "__main__":
    raise SystemExit(main())
