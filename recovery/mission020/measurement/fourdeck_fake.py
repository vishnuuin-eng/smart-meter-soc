#!/usr/bin/env python3
"""Mission020 four-deck fake path (0 sims, no live authority).

Exercises, for the four frozen autonomy016 decks (ff125/ffm40 x seeds
105/109), the full contract a future live run would need:

  preparation  read frozen deck bytes read-only, sha256, parse seed/
               temp/PDK include+lib/raw-write path+write variables,
               verify against the expected deck identity
  invocation   argv contract [ngspice, -b, deck_path]; the simulator
               boundary is a COUNTING FAKE -- this module contains no
               subprocess call and refuses a non-fake simulator
  file handling fake writes its synthetic raw into the caller workdir,
               never to the deck's hard-coded absolute raw path
  parser       ngspice_reader strict parse of the fake raw file
  extractor    extractor020 signed D (pre-registered polarity)
  verification status OK, variable identity order, D vs the synthetic
               known answer for that deck (identity mapping check)
  receipt      JSON-able dict (+ receipt.json in workdir), first
               failure stops the sequence, remaining decks NOT_RUN

Constraint reported, not worked around: each frozen deck hard-codes
absolute PDK paths and an absolute raw-write path inside the frozen
autonomy016 tree (see POLARITY.md section 7). Decks are NOT rewritten.
A synthetic pass here grants NO live authority and NO qualification:
receipt fields live_authority/qualified are always False, sims_spent 0.
"""
import hashlib
import json
import re
from pathlib import Path

from extractor020 import measure_raw_file
from ngspice_reader import RawError, read_raw

RECOVERY = Path(__file__).resolve().parents[2]
DECK_DIR = RECOVERY / "autonomy016" / "circuit" / "decks"
NGSPICE_ARGV0 = "/home/hatch/workspace/tools/ngspice/bin/ngspice"

# Order is contractual: ff125 105, ff125 109, ffm40 105, ffm40 109.
DECKS = (
    {"name": "pair_core125_s105_ff125", "corner": "ff125", "seed": 105,
     "temp_c": 125},
    {"name": "pair_core125_s109_ff125", "corner": "ff125", "seed": 109,
     "temp_c": 125},
    {"name": "pair_core125_s105_ffm40", "corner": "ffm40", "seed": 105,
     "temp_c": -40},
    {"name": "pair_core125_s109_ffm40", "corner": "ffm40", "seed": 109,
     "temp_c": -40},
)


class PreparationError(ValueError):
    pass


def prepare_deck(spec):
    """Read-only preparation of one frozen deck -> invocation dict.
    Raises PreparationError on identity/path mismatch. Writes nothing."""
    deck_path = DECK_DIR / f"{spec['name']}.spice"
    if not deck_path.is_file():
        raise PreparationError(f"frozen deck missing: {deck_path}")
    data = deck_path.read_bytes()
    text = data.decode("ascii")
    def _one(pattern, what):
        hits = re.findall(pattern, text, flags=re.M)
        if len(hits) != 1:
            raise PreparationError(
                f"{spec['name']}: expected one {what}, found {hits}")
        return hits[0]
    seed = int(_one(r"^\.options seed=(\d+)$", ".options seed"))
    temp = int(_one(r"^\.options temp=(-?\d+)$", ".options temp"))
    pdk_include = _one(r"^\.include (\S+)$", ".include")
    pdk_lib = _one(r"^\.lib (\S+) ff$", ".lib ... ff")
    m = re.findall(r"^write (\S+) (.+)$", text, flags=re.M)
    if len(m) != 1:
        raise PreparationError(
            f"{spec['name']}: expected one raw write line, found {m}")
    raw_path_str, write_vars = m[0][0], m[0][1].split()
    if seed != spec["seed"] or temp != spec["temp_c"]:
        raise PreparationError(
            f"{spec['name']}: deck seed/temp {seed}/{temp} != expected "
            f"{spec['seed']}/{spec['temp_c']}")
    expected_raw = str(DECK_DIR / f"{spec['name']}.raw")
    if raw_path_str != expected_raw:
        raise PreparationError(
            f"{spec['name']}: deck raw path {raw_path_str} != "
            f"{expected_raw}")
    for path, what in ((pdk_include, "PDK include"), (pdk_lib, "PDK lib"),
                       (raw_path_str, "raw write")):
        if not Path(path).is_absolute():
            raise PreparationError(f"{spec['name']}: {what} path not "
                                   f"absolute: {path}")
    if write_vars[:2] != ["i(vdd)", "v(out)"]:
        raise PreparationError(
            f"{spec['name']}: write order starts {write_vars[:2]}, "
            "expected [i(vdd), v(out)] (identity selection required)")
    return {
        "name": spec["name"], "corner": spec["corner"],
        "seed": seed, "temp_c": temp,
        "deck_path": str(deck_path),
        "deck_sha256": hashlib.sha256(data).hexdigest(),
        "deck_bytes": len(data),
        "argv": [NGSPICE_ARGV0, "-b", str(deck_path)],
        "pdk_include_path": pdk_include,
        "pdk_lib_path": pdk_lib,
        "deck_raw_path": raw_path_str,
        "write_variables": write_vars,
        "path_constraint": (
            "deck hard-codes absolute PDK include/lib paths and writes "
            "raw to the absolute deck_raw_path inside the frozen "
            "autonomy016 tree; unchanged live run requires that PDK "
            "location and writes into the frozen directory. Deck not "
            "rewritten; fake path writes only into the caller workdir."),
    }


class CountingFakeSimulator:
    """Simulator-boundary fake. Counts calls, records invocations,
    writes caller-supplied synthetic raw text to the fake raw path it
    is handed. Never executes anything."""

    is_fake = True

    def __init__(self, raw_text_by_name, rc_by_name=None):
        self.raw_text_by_name = dict(raw_text_by_name)
        self.rc_by_name = dict(rc_by_name or {})
        self.calls = 0
        self.invocations = []

    def __call__(self, invocation, fake_raw_path):
        self.calls += 1
        self.invocations.append(
            {"name": invocation["name"], "argv": list(invocation["argv"]),
             "fake_raw_path": str(fake_raw_path)})
        rc = self.rc_by_name.get(invocation["name"], 0)
        if rc != 0:
            return {"rc": rc, "stdout": "FAKE simulator failure "
                                         "(synthetic, no sim run)"}
        text = self.raw_text_by_name.get(invocation["name"])
        if text is None:
            return {"rc": 3, "stdout": "FAKE: no synthetic raw supplied"}
        Path(fake_raw_path).parent.mkdir(parents=True, exist_ok=True)
        Path(fake_raw_path).write_text(text, encoding="ascii")
        return {"rc": 0, "stdout": "FAKE ok (synthetic, no sim run)"}


def run_four_deck_fake(workdir, simulator, expected_d_uv,
                       tol_uv=1e-6):
    """Run the 4-deck fake sequence, first-failure stop.

    expected_d_uv: {deck_name: synthetic known-answer D in uV}.
    Returns receipt dict; also writes <workdir>/receipt.json.
    Refuses (0 calls) any simulator without is_fake=True."""
    workdir = Path(workdir)
    receipt = {"label": "SYNTHETIC_FAKE", "status": "FAIL_STOPPED",
               "sims_spent": 0, "fake_calls": 0,
               "live_authority": False, "qualified": False,
               "decks": []}
    if getattr(simulator, "is_fake", False) is not True:
        receipt["error"] = ("refused: simulator is not a counting fake "
                            "(is_fake != True); no live execution path "
                            "exists in this module")
        for spec in DECKS:
            receipt["decks"].append({"name": spec["name"],
                                     "status": "NOT_RUN"})
        _write_receipt(workdir, receipt)
        return receipt
    workdir.mkdir(parents=True, exist_ok=True)
    stopped = False
    for spec in DECKS:
        entry = {"name": spec["name"], "corner": spec["corner"],
                 "seed": spec["seed"], "status": "NOT_RUN"}
        receipt["decks"].append(entry)
        if stopped:
            continue
        try:
            inv = prepare_deck(spec)
        except PreparationError as e:
            entry.update(status="FAIL", stage="preparation",
                         error=str(e))
            stopped = True
            continue
        entry.update({k: inv[k] for k in
                      ("deck_path", "deck_sha256", "deck_bytes", "argv",
                       "pdk_include_path", "pdk_lib_path",
                       "deck_raw_path", "write_variables",
                       "path_constraint", "temp_c")})
        fake_raw = workdir / spec["name"] / f"{spec['name']}.raw"
        entry["fake_raw_path"] = str(fake_raw)
        if str(fake_raw) == inv["deck_raw_path"]:
            entry.update(status="FAIL", stage="file_handling",
                         error="fake raw path collides with frozen "
                               "deck raw path; refused")
            stopped = True
            continue
        result = simulator(inv, fake_raw)   # exactly 1 fake call/deck
        receipt["fake_calls"] = simulator.calls
        entry["simulator"] = {"rc": result["rc"],
                              "stdout": result["stdout"],
                              "fake": True}
        if result["rc"] != 0:
            entry.update(status="FAIL", stage="invocation",
                         error=f"fake simulator rc={result['rc']}")
            stopped = True
            continue
        if not fake_raw.is_file():
            entry.update(status="FAIL", stage="file_handling",
                         error="fake raw file not produced")
            stopped = True
            continue
        raw_bytes = fake_raw.read_bytes()
        entry["fake_raw_sha256"] = hashlib.sha256(raw_bytes).hexdigest()
        entry["fake_raw_bytes"] = len(raw_bytes)
        try:
            trace = read_raw(fake_raw)
        except RawError as e:
            entry.update(status="FAIL", stage="parser", error=str(e))
            stopped = True
            continue
        entry["raw_variables"] = trace.names
        entry["raw_points"] = trace.n_points
        if not (trace.names.index("i(vdd)")
                < trace.names.index("v(out)")):
            entry.update(status="FAIL", stage="verification",
                         error="i(vdd) does not precede v(out) in "
                               "synthetic raw; identity-order check "
                               "not exercised")
            stopped = True
            continue
        meas = measure_raw_file(fake_raw, source_label="SYNTHETIC_FAKE")
        entry["measurement"] = {k: meas[k] for k in
                                ("status", "D_uv", "pair_avg_uv",
                                 "dx_uv", "signs", "errors")}
        if meas["status"] != "OK":
            entry.update(status="FAIL", stage="extractor",
                         error="; ".join(meas["errors"]))
            stopped = True
            continue
        want = expected_d_uv.get(spec["name"])
        entry["expected_D_uv"] = want
        if want is None or abs(meas["D_uv"] - want) > tol_uv:
            entry.update(status="FAIL", stage="verification",
                         error=f"D {meas['D_uv']} uV != synthetic "
                               f"known answer {want} uV (tol {tol_uv})")
            stopped = True
            continue
        entry["status"] = "PASS_SYNTHETIC"
    receipt["fake_calls"] = simulator.calls
    if all(d["status"] == "PASS_SYNTHETIC" for d in receipt["decks"]):
        receipt["status"] = "PASS_SYNTHETIC_FAKE_ONLY"
    receipt["note"] = ("Synthetic fake pass exercises contracts only; "
                       "it grants no live authority, no qualification, "
                       "and spends 0 simulations.")
    _write_receipt(workdir, receipt)
    return receipt


def _write_receipt(workdir, receipt):
    try:
        Path(workdir).mkdir(parents=True, exist_ok=True)
        (Path(workdir) / "receipt.json").write_text(
            json.dumps(receipt, indent=1), encoding="ascii")
    except OSError:
        pass        # receipt dict is the primary return value
