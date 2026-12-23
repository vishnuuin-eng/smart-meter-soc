#!/usr/bin/env python3
"""AUTONOMY-014 Level-2 ngspice adapter: real tool, bounded, audited.

This is the Level-2 upgrade over 013's analytic agents: decks actually
run in ngspice (~/workspace/tools/ngspice/bin/ngspice by default) and
measurements are parsed from its output.  Discipline:
- subprocess without shell, hard timeout, bounded deck/output size;
- deck screening: .include/.lib/.control/shell/system and absolute
  paths are refused -- a deck is data, not a program to execute;
- failure signatures (timestep-too-small, singular matrix, no
  convergence) are classified, never parsed as numbers;
- result carries deck hash + tool version so the run is reproducible
  and the evidence tier (T2 nominal) is explicit;
- missing binary -> ABSTAIN naming it, never a fake analytic answer
  relabelled as simulation.
Generic-device decks prove the adapter; GF180 claims need GF180 model
decks supplied by the caller (the adapter invents no PDK).
"""
import hashlib
import math
import os
import re
import subprocess
import tempfile

DEFAULT_NGSPICE = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
MAX_DECK_BYTES = 200_000
MAX_OUTPUT_CHARS = 200_000
_FORBIDDEN = re.compile(
    r"^\s*\.(include|lib|control|endc)\b|\b(shell|system|exec)\b|"
    r"(/home/|/Users/|/root/|[A-Za-z]:\\)", re.I | re.M)
_MEAS = re.compile(r"^(\w+)\s+=\s+([-+0-9.eE]+)\s*$", re.M)
_FAILURE_SIGNS = [
    ("timestep_too_small", re.compile(r"timestep too small", re.I)),
    ("singular_matrix", re.compile(r"singular matrix", re.I)),
    ("no_convergence", re.compile(
        r"(no convergence|convergence failed|gmin stepping failed)", re.I)),
    ("deck_error", re.compile(r"^(error|fatal error)\b", re.I | re.M)),
]


def probe(binary=DEFAULT_NGSPICE, timeout_s=10):
    if not (binary and os.path.isfile(binary) and os.access(binary, os.X_OK)):
        return {"status": "ABSTAIN", "binary_present": False,
                "missing": f"ngspice binary {binary!r} not executable"}
    try:
        p = subprocess.run([binary, "--version"], capture_output=True,
                           text=True, timeout=timeout_s)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "ABSTAIN", "binary_present": True,
                "missing": f"ngspice probe failed: {exc}"}
    m = re.search(r"ngspice-(\d+)", p.stdout + p.stderr)
    return {"status": "OK", "binary_present": True,
            "version": f"ngspice-{m.group(1)}" if m else "unknown"}


def screen_deck(deck):
    problems = []
    if not isinstance(deck, str) or not deck.strip():
        problems.append("empty deck")
    if len(deck.encode()) > MAX_DECK_BYTES:
        problems.append(f"deck exceeds {MAX_DECK_BYTES} B bound")
    hit = _FORBIDDEN.search(deck or "")
    if hit:
        problems.append(f"forbidden deck construct {hit.group(0)!r}: "
                        "includes/control/shell/absolute paths refused")
    if ".end" not in (deck or "").lower():
        problems.append("deck has no .end")
    return problems


def run_deck(deck, binary=DEFAULT_NGSPICE, timeout_s=30, tier="T2_sim_nominal"):
    """Run one deck.  Returns dict: status OK|FAIL|ABSTAIN,
    measurements {name: float}, failure_class, deck_sha256, version."""
    deck_hash = hashlib.sha256((deck or "").encode()).hexdigest()
    base = {"deck_sha256": deck_hash, "tier": tier,
            "measurements": {}, "failure_class": None}
    problems = screen_deck(deck)
    if problems:
        return {**base, "status": "FAIL",
                "failure_class": "deck_rejected", "defects": problems}
    info = probe(binary)
    if info["status"] != "OK":
        return {**base, "status": "ABSTAIN",
                "failure_class": "tool_missing",
                "defects": [info["missing"]]}
    base["tool_version"] = info["version"]
    with tempfile.TemporaryDirectory(prefix="aeic014-") as td:
        path = os.path.join(td, "deck.sp")
        with open(path, "w") as f:
            f.write(deck)
        try:
            p = subprocess.run([binary, "-b", path], capture_output=True,
                               text=True, timeout=timeout_s, cwd=td)
        except subprocess.TimeoutExpired:
            return {**base, "status": "FAIL",
                    "failure_class": "timeout",
                    "defects": [f"ngspice exceeded {timeout_s}s bound; "
                                "killed, no partial numbers used"]}
        except OSError as exc:
            return {**base, "status": "ABSTAIN",
                    "failure_class": "tool_missing",
                    "defects": [f"exec failed: {exc}"]}
    out = (p.stdout + "\n" + p.stderr)[:MAX_OUTPUT_CHARS]
    for cls, pat in _FAILURE_SIGNS:
        if pat.search(out):
            return {**base, "status": "FAIL", "failure_class": cls,
                    "defects": [f"ngspice reported {cls}; measurements "
                                "void, circuit verdict not taken"],
                    "returncode": p.returncode}
    meas = {}
    for name, val in _MEAS.findall(out):
        try:
            v = float(val)
        except ValueError:
            continue
        if math.isfinite(v):
            meas[name] = v
    if p.returncode != 0:
        return {**base, "status": "FAIL", "failure_class": "deck_error",
                "defects": [f"ngspice returncode {p.returncode}"],
                "returncode": p.returncode}
    if not meas:
        return {**base, "status": "FAIL",
                "failure_class": "no_measurements",
                "defects": ["deck ran but produced no .meas values; "
                            "nothing measured, nothing claimed"]}
    return {**base, "status": "OK", "measurements": meas,
            "returncode": p.returncode}


def rc_step_deck(r_ohm=1000.0, c_f=1e-9, v_step=1.0):
    """Known-answer deck: Vout(t)=V*(1-exp(-t/RC)).  Adapter proof and
    analytic cross-check, explicitly NOT a GF180 circuit claim."""
    tau = r_ohm * c_f
    return (f"RC step known-answer\n"
            f"V1 in 0 PULSE(0 {v_step} 0 1n 1n {20*tau:.6g} {40*tau:.6g})\n"
            f"R1 in out {r_ohm:.6g}\nC1 out 0 {c_f:.6g}\n"
            f".tran {tau/100:.6g} {3*tau:.6g}\n"
            f".meas tran vout_1tau FIND v(out) AT={tau:.6g}\n"
            f".meas tran vout_3tau FIND v(out) AT={3*tau:.6g}\n.end\n")


def rc_expected(r_ohm=1000.0, c_f=1e-9, v_step=1.0):
    return {"vout_1tau": v_step * (1 - math.exp(-1)),
            "vout_3tau": v_step * (1 - math.exp(-3))}


def cross_check(measurements, expected, rel_tol=0.01):
    """Sim vs analytic: every expected quantity present and within
    rel_tol, else DEFECT naming the offender."""
    defects, errors = [], {}
    for k, exp in expected.items():
        got = measurements.get(k)
        if got is None:
            defects.append(f"{k}: missing from simulation output")
            continue
        rel = abs(got - exp) / abs(exp) if exp else abs(got - exp)
        errors[k] = rel
        if rel > rel_tol:
            defects.append(f"{k}: sim {got:.6g} vs analytic {exp:.6g} "
                           f"rel err {rel:.3%} > tol {rel_tol:.3%}")
    return {"status": "DEFECT" if defects else "OK",
            "rel_errors": errors, "defects": defects}
