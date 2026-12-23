#!/usr/bin/env python3
"""Mission023 integrated offline runner (0 sims, counting fake only).

Single offline command routing the four frozen autonomy016 decks, in
contractual order ff125 s105, ff125 s109, ffm40 s105, ffm40 s109,
through: independent deck/extractor/reader hash pins -> exact
permission schema -> durable registry (outside attempt dirs) under an
exclusive flock -> per-deck reservation (one attempt per deck across
restarts, even if attempt_id changes) -> fresh exclusive attempt dir
-> COUNTING FAKE at the simulator boundary (this module has no live
backend, no subprocess path and no callable/live flag; a supplied
simulator must be a CountingFakeSimulator023) -> real mission020
parser/extractor (hash-pinned imports) -> independent verification
(separately implemented D/pair/dx) -> durable per-deck receipt ->
registry commit -> durable decision.

Mission023 fixes over the frozen Mission022 runner (appendix probes
reproduce each defect against 022; tests prove the fix in 023):
  0. durable stop channel: a valid stop submitted from another
     process while the worker holds the sequence lock, or with
     deck/measurement unavailable, is acknowledged durably and
     precludes every later dispatch (serialized with the final
     dispatch decision under a short stop lock).
  0b. all 12 samples/times, 8 residuals/diffs, 4 pairs, signs
     and D are retained in receipt/registry and compared against
     the independent reference; deck-first-line synthetic title
     is a separate accepted header case.
  A. a valid same-scope unresolved (blocked/pending/owner-gated)
     permission presented AFTER a first commit persists a durable
     stop; a stale cleared permission cannot restart it in ordinary
     or resume mode.  Unrelated-scope or malformed permissions are
     refused and change nothing.
  B. the full decision is recomputed from durable evidence
     (registry + raw + log + receipt + decision.json) before any
     receipt, commit or dispatch; any inconsistency blocks the
     entry with 0 calls and no state change.  RAW_RECORDED outcomes
     are never trusted from the registry alone.
  C. raw acceptance is the full 23-column format: time + the 22
     deck write signals in exact write order; omissions, extras,
     reordering, duplicates, wrong title/identity and stale raws
     are rejected.

Reproduction and circuit verdicts are separate: hot D=-572.86 uV is
reproduction PASS (within +-5 uV of the stored signed target) and
circuit FAIL (|D|>500 uV), and the sequence CONTINUES.  Invalid or
non-reproducing evidence stops at the first failure; remaining decks
are NOT_RUN.  A synthetic pass grants no live authority and no
qualification: live_authority/qualified are always False, sims 0.

CLI:
  python3 runner023.py --show-manifest --run-id RUN
  python3 runner023.py --root DIR --run-id RUN \
      --permission-file perm.json [--scenario-file scen.json] [--resume]
Exit 0 = reproduction pass (circuit verdict reported separately),
2 = stopped/refused/blocked, 3 = locked by a concurrent writer.
"""
import argparse
import copy
import fcntl
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]
DECK_DIR = RECOVERY / "autonomy016" / "circuit" / "decks"
MEASUREMENT_DIR = RECOVERY / "mission020" / "measurement"

# Independent pins (mission020/feasibility/BASELINE_REQUEST020.md and
# the mission020 measurement files).  A changed deck/model/extractor/
# reader is rejected against these BEFORE any debit.
EXTRACTOR_SHA256 = ("4b7e2f8d372ed1e2bc1074451931f8e307a7f1402ae05a8d"
                    "37966c4232f0d828")
READER_SHA256 = ("9c4ab5f592576cd6180434970bb047cc4cc94a7e2b7b203555"
                 "52443669862d31")
MEASUREMENT = {
    "id": "D_pair_mean",
    "version": "extractor020@4b7e2f8d+ngspice_reader@9c4ab5f5",
    "unit": "uV",
    "scope": ("signed pair-mean D (mean of 4 pair averages, 8 "
              "residuals), ff corner, 3.6 V supply, frozen decks, "
              "reproduction only; pair_avg_uv reported separately"),
}
REPRO_TOL_UV = 5.0
CIRCUIT_LIMIT_UV = 500.0
SUPPLY_V = 3.6
CORNER = "FF"
MODEL = "ff"

# Order is contractual.  stored_target_uv: signed stored D (pair-mean)
# from BASELINE_REQUEST020 (producer-rounded values as tasked).
DECKS = (
    {"position": 1, "name": "pair_core125_s105_ff125",
     "corner_label": "ff125", "temp_c": 125, "seed": 105,
     "stored_target_uv": -572.86,
     "deck_sha256": "00d018712c1eba50bf5558950d325e31f6840fde4307"
                    "d022fda99b165c743444"},
    {"position": 2, "name": "pair_core125_s109_ff125",
     "corner_label": "ff125", "temp_c": 125, "seed": 109,
     "stored_target_uv": -548.01,
     "deck_sha256": "dcca34dd23d0be243756edaf2647539fcb4f3c649a95e"
                    "c2fdec11140bb6840b3"},
    {"position": 3, "name": "pair_core125_s105_ffm40",
     "corner_label": "ffm40", "temp_c": -40, "seed": 105,
     "stored_target_uv": 38.09,
     "deck_sha256": "cd21457aeef34b8366a2c400896383420dabb818b73c"
                    "f2646734fc28c6746f15"},
    {"position": 4, "name": "pair_core125_s109_ffm40",
     "corner_label": "ffm40", "temp_c": -40, "seed": 109,
     "stored_target_uv": 86.84,
     "deck_sha256": "470dc05f57a113701ffd263f44f16547b8bda1d86cdf"
                    "ea7c89b9135eb0030ae6"},
)
DECK_BY_NAME = {d["name"]: d for d in DECKS}
# Deck write order (autonomy016 decks): 22 signals; ngspice prepends
# time, so a genuine raw has exactly these 23 variables in this order.
WRITE_SIGNALS = ["i(vdd)", "v(out)", "v(n1)", "v(nb_cascn)",
                 "v(xota.nd1a)", "v(xota.nd2a)", "v(xota.nd1c)",
                 "v(xota.nd2c)", "v(xota.g1)", "v(xota.g2)",
                 "v(xota.nt)", "v(xota.na)", "v(xota.no)",
                 "v(xota.nb)", "v(pb_fold_in)", "v(pb_tail_in)",
                 "v(chop)", "v(chop_b)", "v(chbr)", "v(chbr_b)",
                 "v(xota.cla0)", "v(xota.clb0)"]
EXPECTED_RAW_VARIABLES = ["time"] + WRITE_SIGNALS
assert len(WRITE_SIGNALS) == 22 and len(EXPECTED_RAW_VARIABLES) == 23
VERSION = 23

_PERMISSION_KEYS = {"disposition", "authority", "scope",
                    "requires_owner_approval", "pending_permissions",
                    "reserved_gates", "owner_gates"}
_SCOPE_KEYS = {"run_id", "manifest_sha256", "deck_names"}
_FLAG_LISTS = ("pending_permissions", "reserved_gates", "owner_gates")
_NESTED_FORBIDDEN = {"disposition", "permission_status",
                     "permissions_cleared", "requires_owner_approval",
                     "permission_disposition"}
_DECK_STATUSES = {"NOT_RUN", "RESERVED_NOT_DISPATCHED",
                  "DISPATCHED_UNCERTAIN", "RAW_RECORDED",
                  "COMMITTED", "COMMITTED_FAIL"}
_STATE_KEYS = {"version", "run_id", "manifest", "manifest_sha256",
               "permission", "permission_sha256", "status", "stop",
               "decks", "spent", "generation", "checksum"}
_ENTRY_KEYS = {"attempt_id", "status", "deck_sha256",
               "dispatch_start_ns", "raw_sha256", "raw_bytes",
               "raw_mtime_ns", "raw_inode", "log_sha256",
               "receipt_sha256", "D_uv", "reproduction", "circuit",
               "stage", "error", "rc", "measurement_result",
               "outcome_errors"}
_STOP_KEYS = {"reason", "spent_at_stop", "permission_sha256",
              "disposition"}
_DECISION_KEYS = {"version", "status", "run_id", "manifest_sha256",
                  "decks", "spent_reservations",
                  "fake_calls_this_entry", "sims_spent",
                  "live_authority", "qualified", "errors"}
_RECEIPT_KEYS = {
    "version", "run_id", "manifest_sha256", "permission_sha256",
    "position", "deck_name", "attempt_id", "deck_sha256", "corner",
    "corner_label", "temp_c", "supply_v", "seed", "model",
    "measurement", "stored_target_uv", "dispatch_start_ns",
    "raw_sha256", "raw_bytes", "raw_mtime_ns", "raw_inode",
    "log_sha256", "rc", "measurement_result", "reproduction",
    "circuit", "stage", "error", "fake_calls", "sims_spent",
    "live_authority", "qualified"}


class SimulatedCut(BaseException):
    """Process-death simulation at a cut point / inside the fake."""


# ------------------------------------------------------------------ util
def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _fingerprint(obj):
    return _sha_bytes(_canonical(obj).encode())


def _is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def _nonempty_str(x):
    return isinstance(x, str) and bool(x)


def _fsync_dir(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _atomic_write_json(path, obj):
    tmp = path.parent / f".{path.name}.tmp.{os.getpid()}.{uuid.uuid4().hex}"
    try:
        with open(tmp, "w", encoding="ascii") as fh:
            fh.write(json.dumps(obj, indent=1, sort_keys=True))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    _fsync_dir(path.parent)


def _exclusive_write(path, data_bytes):
    """Create-only write + fsync.  Raises if anything already exists
    (file, directory or link): pre-existing artifacts are refused,
    never overwritten."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        os.write(fd, data_bytes)
        os.fsync(fd)
    finally:
        os.close(fd)
    _fsync_dir(path.parent)


def _is_link(path):
    return os.path.islink(path)


def _regular_file(path):
    return path.is_file() and not _is_link(path)


# ------------------------------------------------------- manifest/perm
def default_attempt_ids(run_id):
    return [f"{run_id}-a{d['position']}-{d['name']}" for d in DECKS]


def build_manifest(run_id, attempt_ids=None):
    if attempt_ids is None:
        attempt_ids = default_attempt_ids(run_id)
    decks = []
    for spec, attempt_id in zip(DECKS, attempt_ids):
        decks.append({
            "position": spec["position"], "name": spec["name"],
            "attempt_id": attempt_id,
            "deck_path": f"autonomy016/circuit/decks/{spec['name']}.spice",
            "deck_sha256": spec["deck_sha256"],
            "corner": CORNER, "corner_label": spec["corner_label"],
            "temp_c": spec["temp_c"], "supply_v": SUPPLY_V,
            "seed": spec["seed"], "model": MODEL,
            "stored_target_uv": spec["stored_target_uv"],
            "measurement": copy.deepcopy(MEASUREMENT),
        })
    manifest = {
        "version": VERSION, "run_id": run_id,
        "order": [d["name"] for d in DECKS],
        "decks": decks,
        "measurement": copy.deepcopy(MEASUREMENT),
        "extractor_sha256": EXTRACTOR_SHA256,
        "reader_sha256": READER_SHA256,
        "reproduction_tolerance_uv": REPRO_TOL_UV,
        "circuit_limit_uv": CIRCUIT_LIMIT_UV,
        "scope": ("offline counting-fake reproduction control only; "
                  "one attempt per deck; no live authority, no "
                  "qualification, production HOLD"),
    }
    return manifest, _fingerprint(manifest)


def make_permission(run_id, manifest_sha256, disposition="cleared",
                    authority="offline-fake-control"):
    return {"disposition": disposition, "authority": authority,
            "scope": {"run_id": run_id,
                      "manifest_sha256": manifest_sha256,
                      "deck_names": [d["name"] for d in DECKS]},
            "requires_owner_approval": False,
            "pending_permissions": [], "reserved_gates": [],
            "owner_gates": []}


def validate_permission(permission, run_id, manifest_sha256):
    """(schema_errors, unresolved).  Exact schema; contradictory
    nested permission statements refused; scope binds run+manifest+
    ordered deck names."""
    if not isinstance(permission, dict):
        return ["permission: not a dict"], []
    errs, unresolved = [], []
    if set(permission) != _PERMISSION_KEYS:
        errs.append(f"permission: keys {sorted(permission)} != "
                    f"{sorted(_PERMISSION_KEYS)} (exact schema)")
    def scan(node, path):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in _NESTED_FORBIDDEN and path != "permission":
                    errs.append(f"permission: contradictory nested "
                                f"{k}={v!r} at {path}.{k} refused")
                scan(v, f"{path}.{k}")
        elif isinstance(node, (list, tuple)):
            for i, v in enumerate(node):
                scan(v, f"{path}[{i}]")
    for k, v in permission.items():
        if k not in ("disposition", "requires_owner_approval"):
            scan(v, f"permission.{k}")
    disp = permission.get("disposition")
    if disp not in ("cleared", "pending", "blocked"):
        errs.append(f"permission.disposition {disp!r} invalid")
    elif disp != "cleared":
        unresolved.append(f"disposition {disp!r} not cleared")
    if not _nonempty_str(permission.get("authority")):
        errs.append("permission.authority: non-empty string required")
    scope = permission.get("scope")
    expected = {"run_id": run_id, "manifest_sha256": manifest_sha256,
                "deck_names": [d["name"] for d in DECKS]}
    if not isinstance(scope, dict) or set(scope) != _SCOPE_KEYS:
        errs.append("permission.scope: exact {run_id, "
                    "manifest_sha256, deck_names} required")
    elif scope != expected:
        errs.append(f"permission.scope {scope!r} != expected "
                    f"{expected!r} (scope mismatch refused)")
    roa = permission.get("requires_owner_approval")
    if not isinstance(roa, bool):
        errs.append("permission.requires_owner_approval: bool required")
    elif roa:
        unresolved.append("requires_owner_approval is True")
    for k in _FLAG_LISTS:
        v = permission.get(k)
        if not isinstance(v, list):
            errs.append(f"permission.{k}: list required")
        elif v:
            unresolved.append(f"permission.{k} not cleared: {v!r}")
    return errs, unresolved


# ------------------------------------------------- pinned 020 imports
def _load_pinned_module(name, path, pin):
    data = Path(path).read_bytes()
    digest = _sha_bytes(data)
    if digest != pin:
        raise ValueError(f"{name} sha256 {digest} != pin {pin} "
                         "(changed measurement code refused pre-debit)")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def load_measurement_modules():
    reader = _load_pinned_module(
        "ngspice_reader", MEASUREMENT_DIR / "ngspice_reader.py",
        READER_SHA256)
    extractor = _load_pinned_module(
        "extractor020", MEASUREMENT_DIR / "extractor020.py",
        EXTRACTOR_SHA256)
    return reader, extractor


# -------------------------------------------------------- deck preflight
def preflight_decks(deck_dir=None):
    """Verify all 4 frozen decks against independent pins and parse
    identity (seed/temp/ff lib/3.6 V/write order).  Returns error
    list; any error is pre-debit, 0 calls."""
    deck_dir = Path(deck_dir) if deck_dir else DECK_DIR
    errs = []
    for spec in DECKS:
        path = deck_dir / f"{spec['name']}.spice"
        if _is_link(path) or not path.is_file():
            errs.append(f"{spec['name']}: deck missing or a link")
            continue
        data = path.read_bytes()
        digest = _sha_bytes(data)
        if digest != spec["deck_sha256"]:
            errs.append(f"{spec['name']}: deck sha256 {digest} != "
                        f"independent pin {spec['deck_sha256']} "
                        "(changed deck/model refused pre-debit)")
            continue
        text = data.decode("ascii")
        def one(pattern, what):
            hits = re.findall(pattern, text, flags=re.M)
            if len(hits) != 1:
                errs.append(f"{spec['name']}: expected one {what}, "
                            f"found {hits}")
                return None
            return hits[0]
        seed = one(r"^\.options seed=(\d+)$", ".options seed")
        temp = one(r"^\.options temp=(-?\d+)$", ".options temp")
        lib = one(r"^\.lib (\S+) (\S+)$", ".lib")
        vdd = one(r"^Vdd vdd 0 (\S+)$", "Vdd")
        write = re.findall(r"^write (\S+) (.+)$", text, flags=re.M)
        if seed is not None and int(seed) != spec["seed"]:
            errs.append(f"{spec['name']}: seed {seed} != {spec['seed']}")
        if temp is not None and int(temp) != spec["temp_c"]:
            errs.append(f"{spec['name']}: temp {temp} != {spec['temp_c']}")
        if lib is not None and lib[1] != MODEL:
            errs.append(f"{spec['name']}: model {lib[1]!r} != 'ff'")
        if vdd is not None and float(vdd) != SUPPLY_V:
            errs.append(f"{spec['name']}: Vdd {vdd} != 3.6")
        if len(write) != 1 or write[0][1].split() != WRITE_SIGNALS or \
                not write[0][0].endswith(f"/{spec['name']}.raw"):
            errs.append(f"{spec['name']}: raw write identity/order "
                        "is not the exact 22-signal deck write "
                        "order (time + 22 = 23 raw columns)")
    return errs


# ------------------------------------------------------------- fake
def canonical_log_text(spec, rc):
    """The only log a counting fake may return (evidence contract):
    binds deck + rc, so a forged log is detectable by recomputation
    even if its registry hash was updated to match."""
    return (f"FAKE023 deck={spec['name']} rc={rc!r} "
            "synthetic (no sim run)\n")


def raw_title(spec):
    return (f"synthetic023 deck={spec['name']} corner=FF "
            f"temp_c={spec['temp_c']} seed={spec['seed']} "
            f"supply_v=3.6 model=ff")


def make_synthetic_raw(spec, dx_uv, title=None, variables=None):
    """Synthetic ngspice ASCII raw; D == mean(dx).  Fake-boundary
    only.  dx_uv: scalar or 8 residuals (uV)."""
    if _is_number(dx_uv):
        dx = [float(dx_uv)] * 8
    else:
        dx = [float(x) for x in dx_uv]
        assert len(dx) == 8
    variables = variables or EXPECTED_RAW_VARIABLES
    vs = [1.85]
    for n in range(1, 12):
        step = 0.2 if n % 2 == 0 else -0.2
        vs.append(vs[-1] + step + (dx[n - 4] / 1e6 if n >= 4 else 0.0))
    t_ns_period = 1220.7031
    times, volts, t = [], [], 0.0
    while t <= 12 * t_ns_period + 1e-9:
        times.append(t * 1e-9)
        volts.append(vs[min(int(t // t_ns_period), 11)])
        t += 0.5
    def vtype(name):
        return ("time" if name == "time" else
                "current" if name.startswith("i(") else "voltage")
    head = [f"Title: {title or raw_title(spec)}",
            "Date: Wed Dec 23 00:00:00 2026",
            "Plotname: Transient Analysis", "Flags: real",
            f"No. Variables: {len(variables)}",
            f"No. Points: {len(times)}", "Variables:"]
    head += [f"\t{i}\t{n}\t{vtype(n)}" for i, n in enumerate(variables)]
    head.append("Values:")
    cols = []
    for name in variables:
        if name == "time":
            cols.append(times)
        elif name == "v(out)":
            cols.append(volts)
        elif name == "i(vdd)":
            cols.append([-0.00123] * len(times))
        else:
            cols.append([0.01] * len(times))
    # Only time/v(out) vary; every other column is constant, so
    # render the constant runs once (23-column raws are ~29k points).
    def const_block(names):
        return "".join(
            f"\t{cols[variables.index(n)][0]:.12e}\n"
            for n in names)
    if variables[:3] == ["time", "i(vdd)", "v(out)"]:
        head_const = f"\t{cols[1][0]:.12e}\n"
        tail_const = const_block(variables[3:])
        body = [f" {p}\t{times[p]:.12e}\n{head_const}"
                f"\t{volts[p]:.12e}\n{tail_const}\n"
                for p in range(len(times))]
        return "\n".join(head) + "\n" + "".join(body)
    rendered = []
    for name, col in zip(variables, cols):
        if name in ("time", "v(out)"):
            rendered.append([f"{x:.12e}" for x in col])
        else:
            rendered.append([f"{col[0]:.12e}"] * len(times))
    body = []
    for p in range(len(times)):
        body.append(f" {p}\t{rendered[0][p]}")
        body += [f"\t{c[p]}" for c in rendered[1:]]
        body.append("")
    return "\n".join(head + body) + "\n"


def validate_scenario(scenario):
    """Exact fake-scenario schema.  Returns (errors, normalized)."""
    if scenario is None:
        scenario = {}
    if not isinstance(scenario, dict) or set(scenario) - {"decks"}:
        return ["scenario: exact {decks} schema required"], None
    decks = scenario.get("decks", {})
    if not isinstance(decks, dict):
        return ["scenario.decks: dict required"], None
    errs, norm = [], {}
    for name, cfg in decks.items():
        if name not in DECK_BY_NAME:
            errs.append(f"scenario: unknown deck {name!r}")
            continue
        if not isinstance(cfg, dict) or \
                set(cfg) - {"D_uv", "delay_s"} or "D_uv" not in cfg:
            errs.append(f"scenario[{name}]: exact {{D_uv[, delay_s]}} "
                        "required")
            continue
        if not _is_number(cfg["D_uv"]):
            errs.append(f"scenario[{name}].D_uv: finite number required")
            continue
        delay = cfg.get("delay_s", 0)
        if not _is_number(delay) or not (0 <= delay <= 10):
            errs.append(f"scenario[{name}].delay_s: 0..10 required")
            continue
        norm[name] = {"D_uv": float(cfg["D_uv"]),
                      "delay_s": float(delay)}
    for spec in DECKS:
        norm.setdefault(spec["name"],
                        {"D_uv": spec["stored_target_uv"],
                         "delay_s": 0.0})
    return errs, norm


class CountingFakeSimulator023:
    """The ONLY simulator boundary.  Counts calls, writes synthetic
    raw exclusively (never overwrites), executes nothing."""
    is_fake = True

    def __init__(self, scenario=None):
        errs, norm = validate_scenario(scenario)
        if errs:
            raise ValueError("; ".join(errs))
        self.scenario = norm
        self.calls = 0
        self.invocations = []

    def __call__(self, invocation, raw_path):
        self.calls += 1
        self.invocations.append(copy.deepcopy(invocation))
        spec = DECK_BY_NAME[invocation["deck_name"]]
        cfg = self.scenario[spec["name"]]
        if cfg["delay_s"]:
            time.sleep(cfg["delay_s"])
        text = make_synthetic_raw(spec, cfg["D_uv"])
        _exclusive_write(Path(raw_path), text.encode("ascii"))
        return {"rc": 0, "log_text": canonical_log_text(spec, 0)}


# ------------------------------------------------- independent verify
def independent_measure(trace):
    """Separately implemented D/pair/dx (linear-scan interpolation,
    literal constants; no extractor020 code reused)."""
    t_ns = [x * 1e9 for x in trace.time_s]
    volts = list(trace.v_out)
    vs = []
    for n in range(12):
        x = n * 1220.7031 + 1140.0
        val = None
        for i in range(1, len(t_ns)):
            if t_ns[i] >= x:
                f = (x - t_ns[i - 1]) / (t_ns[i] - t_ns[i - 1])
                val = volts[i - 1] + f * (volts[i] - volts[i - 1])
                break
        if val is None:
            return {"status": "INVALID", "errors": ["missing cycles"]}
        vs.append(val)
    signs = [1, -1, 1, -1, 1, -1, 1, -1]
    diffs = [vs[i + 4] - vs[i + 3] for i in range(8)]
    got_signs = [1 if d > 0 else -1 if d < 0 else 0 for d in diffs]
    if got_signs != signs:
        return {"status": "INVALID", "signs": got_signs,
                "errors": [f"polarity signs {got_signs} != {signs}"]}
    dx = [(d - s * 0.2) * 1e6 for d, s in zip(diffs, signs)]
    pair = [(dx[2 * j] + dx[2 * j + 1]) / 2.0 for j in range(4)]
    return {"status": "OK", "D_uv": sum(pair) / 4.0,
            "pair_avg_uv": pair, "dx_uv": dx, "signs": got_signs,
            "sample_times_ns": [n * 1220.7031 + 1140.0
                                for n in range(12)],
            "samples_V": vs, "diffs_V": diffs, "errors": []}


_EVAL_CACHE = {}


def evaluate_raw(reader, extractor, spec, raw_path):
    try:
        key = (spec["name"], id(reader), id(extractor),
               _sha_bytes(Path(raw_path).read_bytes()))
    except OSError:
        key = None
    if key is not None and key in _EVAL_CACHE:
        return copy.deepcopy(_EVAL_CACHE[key])
    result = _evaluate_raw_uncached(reader, extractor, spec, raw_path)
    if key is not None:
        _EVAL_CACHE[key] = copy.deepcopy(result)
    return result


def _evaluate_raw_uncached(reader, extractor, spec, raw_path):
    """Real parser + extractor + independent verification + identity.
    Returns measurement_result dict (status OK/INVALID, D, pair, dx,
    signs, variables, errors)."""
    result = {"status": "INVALID", "D_uv": None, "pair_avg_uv": None,
              "dx_uv": None, "signs": None, "variables": None,
              "sample_times_ns": None, "samples_V": None,
              "diffs_V": None, "raw_title": None, "errors": []}
    try:
        trace = reader.read_raw(raw_path)
    except Exception as exc:                      # RawError / OSError
        result["errors"] = [f"parser: {exc}"]
        return result
    result["variables"] = trace.names
    if trace.names != EXPECTED_RAW_VARIABLES:
        result["errors"] = [f"raw variables {trace.names} != "
                            f"{EXPECTED_RAW_VARIABLES} (23-column "
                            "time+22-signal exact write order "
                            "required; omission/extra/reorder/"
                            "duplicate/changed identity refused)"]
        return result
    title = trace.headers.get("Title", "")
    result["raw_title"] = title
    # Two synthetic header cases only: the runner synthetic title,
    # or the exact deck first line (== deck name) as a separate
    # synthetic case.  Real ngspice title conventions are
    # unverified; arbitrary/swapped titles are refused.  Synthetic
    # provenance lives in invocation/receipt metadata, not title.
    if title not in (raw_title(spec), spec["name"]):
        result["errors"] = [f"raw identity title {title!r} not in "
                            f"({raw_title(spec)!r}, {spec['name']!r}) "
                            "(swapped raw / changed model/corner/"
                            "seed refused)"]
        return result
    meas = extractor.extract_from_raw_trace(
        trace, source_label="SYNTHETIC_FAKE023")
    if meas["status"] != "OK":
        result["errors"] = [f"extractor: {e}" for e in meas["errors"]]
        result["signs"] = meas.get("signs")
        result["sample_times_ns"] = meas.get("sample_times_ns")
        result["samples_V"] = meas.get("samples_V")
        result["diffs_V"] = meas.get("diffs_V")
        return result
    indep = independent_measure(trace)
    if indep["status"] != "OK":
        result["errors"] = [f"independent: {e}"
                            for e in indep["errors"]]
        return result
    for key in ("D_uv",):
        if abs(meas[key] - indep[key]) > 1e-4:
            result["errors"] = [f"independent verification {key} "
                                f"{indep[key]} != extractor "
                                f"{meas[key]}"]
            return result
    # Frozen tolerances (predeclared): samples/diffs 1e-9 V,
    # sample times 1e-6 ns, dx/pair/D 1e-4 uV.  EVERY sample
    # (incl. indices 0-2, which do not enter D), residual, pair
    # and sign is compared; a perturbation that leaves D
    # unchanged is still rejected (Mission023 appendix B).
    for key, tol in (("pair_avg_uv", 1e-4), ("dx_uv", 1e-4),
                     ("samples_V", 1e-9), ("diffs_V", 1e-9),
                     ("sample_times_ns", 1e-6)):
        if len(meas[key]) != len(indep[key]) or any(
                abs(a - b) > tol
                for a, b in zip(meas[key], indep[key])):
            result["errors"] = [f"independent verification {key} "
                                "mismatch vs extractor (all 12 "
                                "samples / 8 residuals / 4 pairs "
                                "retained and compared)"]
            return result
    if meas["signs"] != indep["signs"]:
        result["errors"] = ["independent verification signs mismatch"]
        return result
    result.update(status="OK", D_uv=meas["D_uv"],
                  pair_avg_uv=meas["pair_avg_uv"],
                  dx_uv=meas["dx_uv"], signs=meas["signs"],
                  sample_times_ns=meas["sample_times_ns"],
                  samples_V=meas["samples_V"],
                  diffs_V=meas["diffs_V"],
                  independent_D_uv=indep["D_uv"], errors=[])
    return result


def verdicts_for(spec, measurement_result):
    """(reproduction, circuit, stage, error).  Separate verdicts."""
    if measurement_result["status"] != "OK":
        return ("FAIL_INVALID", "NOT_EVALUATED", "measurement",
                "; ".join(measurement_result["errors"]))
    d = measurement_result["D_uv"]
    circuit = "PASS" if abs(d) <= CIRCUIT_LIMIT_UV else "FAIL"
    if abs(d - spec["stored_target_uv"]) > REPRO_TOL_UV:
        return ("FAIL_NONREPRODUCTION", circuit, "reproduction",
                f"D {d:.4f} uV outside stored target "
                f"{spec['stored_target_uv']} +- {REPRO_TOL_UV} uV "
                "(non-reproduction stops; circuit verdict separate)")
    if spec["temp_c"] == 125 and abs(d) <= CIRCUIT_LIMIT_UV:
        return ("FAIL_NONREPRODUCTION", circuit, "reproduction",
                "hot exceedance did not reproduce: |D| <= 500 uV")
    return ("PASS", circuit, "complete", None)


# ------------------------------------------------------------ registry
def _new_state(run_id, manifest, manifest_sha, permission):
    return {"version": VERSION, "run_id": run_id,
            "manifest": manifest, "manifest_sha256": manifest_sha,
            "permission": permission,
            "permission_sha256": _fingerprint(permission),
            "status": "CREATED", "stop": None,
            "decks": {d["name"]: {
                "attempt_id": m["attempt_id"], "status": "NOT_RUN",
                "deck_sha256": d["deck_sha256"],
                "dispatch_start_ns": None, "raw_sha256": None,
                "raw_bytes": None, "raw_mtime_ns": None,
                "raw_inode": None, "log_sha256": None,
                "receipt_sha256": None, "D_uv": None,
                "reproduction": None, "circuit": None,
                "stage": None, "error": None, "rc": None,
                "measurement_result": None, "outcome_errors": None}
                for d, m in zip(DECKS, manifest["decks"])},
            "spent": 0, "generation": 0}


def _registry_path(root):
    return root / "registry" / "registry.json"


def _derived_state_status(state):
    statuses = [state["decks"][d["name"]]["status"] for d in DECKS]
    if state["stop"] is not None:
        return "STOPPED_OWNER_GATE"
    if "DISPATCHED_UNCERTAIN" in statuses:
        return "BLOCKED_UNCERTAIN"
    if "COMMITTED_FAIL" in statuses or \
            all(x == "COMMITTED" for x in statuses):
        return "TERMINAL"
    if any(x != "NOT_RUN" for x in statuses):
        return "RUNNING"
    return "CREATED"


def _persist_registry(root, state):
    state["status"] = _derived_state_status(state)
    state["spent"] = sum(1 for d in state["decks"].values()
                         if d["status"] != "NOT_RUN")
    state["generation"] += 1
    body = {k: v for k, v in state.items() if k != "checksum"}
    state["checksum"] = _fingerprint(body)
    _atomic_write_json(_registry_path(root), state)


def _load_registry(root):
    path = _registry_path(root)
    if _is_link(path) or _is_link(path.parent):
        raise ValueError("registry path is a link (refused)")
    if not path.is_file():
        return None
    try:
        state = json.loads(path.read_text(encoding="ascii"))
    except Exception as exc:
        raise ValueError(f"registry unparseable: {exc}")
    if not isinstance(state, dict) or "checksum" not in state:
        raise ValueError("registry missing checksum")
    body = {k: v for k, v in state.items() if k != "checksum"}
    if _fingerprint(body) != state["checksum"]:
        raise ValueError("registry checksum mismatch (tampered/"
                         "conflicting state refused, not repaired)")
    if set(state) != _STATE_KEYS:
        raise ValueError(f"registry exact-schema violation: keys "
                         f"{sorted(state)} != {sorted(_STATE_KEYS)} "
                         "(injected/transient fields refused)")
    if not isinstance(state["decks"], dict) or \
            set(state["decks"]) != {d["name"] for d in DECKS}:
        raise ValueError("registry decks: exact 4-deck mapping "
                         "required")
    if type(state["generation"]) is not int or \
            state["generation"] < 1:
        raise ValueError("registry generation invalid")
    if state["stop"] is not None:
        stop = state["stop"]
        if not isinstance(stop, dict) or set(stop) != _STOP_KEYS or \
                not _nonempty_str(stop["reason"]) or \
                type(stop["spent_at_stop"]) is not int or \
                not (0 <= stop["spent_at_stop"] <= 4) or \
                not _nonempty_str(stop["permission_sha256"]) or \
                stop["disposition"] not in ("cleared", "pending",
                                            "blocked"):
            raise ValueError("registry stop record exact-schema "
                             "violation (forged stop refused)")
    if state["version"] != VERSION:
        raise ValueError("registry version mismatch")
    if _fingerprint(state["manifest"]) != state["manifest_sha256"]:
        raise ValueError("registry manifest hash mismatch")
    if _fingerprint(state["permission"]) != state["permission_sha256"]:
        raise ValueError("registry permission hash mismatch")
    manifest = state["manifest"]
    if manifest.get("run_id") != state["run_id"] or \
            manifest.get("order") != [d["name"] for d in DECKS] or \
            [d.get("name") for d in manifest.get("decks", [])] != \
            [d["name"] for d in DECKS]:
        raise ValueError("registry manifest identity/order mismatch "
                         "(swapped/conflicting state refused)")
    for spec, mdeck in zip(DECKS, manifest["decks"]):
        if mdeck.get("deck_sha256") != spec["deck_sha256"] or \
                mdeck.get("stored_target_uv") != \
                spec["stored_target_uv"] or \
                mdeck.get("temp_c") != spec["temp_c"] or \
                mdeck.get("seed") != spec["seed"] or \
                mdeck.get("supply_v") != SUPPLY_V or \
                mdeck.get("corner") != CORNER or \
                mdeck.get("measurement") != MEASUREMENT:
            raise ValueError(f"registry manifest deck binding "
                             f"mismatch for {spec['name']}")
        entry = state["decks"].get(spec["name"])
        if not isinstance(entry, dict) or \
                set(entry) != _ENTRY_KEYS or \
                entry.get("attempt_id") != mdeck.get("attempt_id") or \
                entry.get("deck_sha256") != spec["deck_sha256"] or \
                entry.get("status") not in _DECK_STATUSES:
            raise ValueError(f"registry deck entry mismatch for "
                             f"{spec['name']}")
    perrs, punresolved = validate_permission(
        state["permission"], state["run_id"],
        state["manifest_sha256"])
    if perrs:
        raise ValueError(f"registry stored permission invalid: "
                         f"{perrs}")
    if punresolved and state["stop"] is None:
        raise ValueError("registry stored permission unresolved "
                         "without a persisted stop (inconsistent)")
    if state["status"] != _derived_state_status(state):
        raise ValueError(f"registry status {state['status']!r} != "
                         f"derived {_derived_state_status(state)!r} "
                         "(forged summary refused)")
    if state["stop"] is not None:
        if state["stop"]["spent_at_stop"] != sum(
                1 for d in state["decks"].values()
                if d["status"] != "NOT_RUN"):
            raise ValueError("registry stop spent_at_stop does not "
                             "reconcile with spent reservations")
        if _derived_state_status(state) == "STOPPED_OWNER_GATE" and \
                all(state["decks"][d["name"]]["status"] in
                    ("COMMITTED", "COMMITTED_FAIL") for d in DECKS):
            raise ValueError("registry stop on a terminal run "
                             "(inconsistent)")
    spent = sum(1 for d in state["decks"].values()
                if d["status"] != "NOT_RUN")
    if state["spent"] != spent or spent > 4:
        raise ValueError("registry spent does not reconcile "
                         "(one attempt per deck, max 4)")
    # Order invariant: a later deck may not be attempted while an
    # earlier deck is NOT_RUN / non-terminal-pass.
    seen_incomplete = False
    for spec in DECKS:
        status = state["decks"][spec["name"]]["status"]
        if seen_incomplete and status != "NOT_RUN":
            raise ValueError("registry deck order violated "
                             "(reordered attempts refused)")
        if status != "COMMITTED":
            seen_incomplete = True
    return state


@contextmanager
def _locked(root):
    fd = os.open(root / "registry" / ".lock",
                 os.O_CREAT | os.O_RDWR, 0o644)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True
    finally:
        os.close(fd)


# ------------------------------------------------- stop channel (023)
# A valid stop must reach a busy worker.  The worker holds the main
# registry lock for the whole sequence, so stops travel on a
# separate durable channel: registry/stop_request.json, written
# under a short stop lock that the worker also takes for the final
# dispatch decision (check stop + persist DISPATCHED_UNCERTAIN).
# Serialization: a stop acknowledgement (write durable under the
# stop lock) precludes every later dispatch; a dispatch whose gate
# ran first may complete exactly once.  Submitting a stop needs no
# deck, reader, extractor or simulator availability and does not
# wait for the sequence lock.  Limits: if stop storage is
# unreadable/inconsistent the worker blocks further dispatch; a
# failed write is never acknowledged; total registry+stop loss or
# coordinated rollback cannot be detected (documented, no
# power-loss claim).
_STOP_RECORD_KEYS = {"version", "run_id", "manifest_sha256",
                     "permission", "permission_sha256", "reason",
                     "request_id", "checksum"}


def _stop_path(root):
    return root / "registry" / "stop_request.json"


@contextmanager
def _stop_locked(root):
    fd = os.open(root / "registry" / ".stop.lock",
                 os.O_CREAT | os.O_RDWR, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _load_stop(root):
    """None if absent; ValueError if unreadable/inconsistent."""
    path = _stop_path(root)
    if _is_link(path) or _is_link(path.parent):
        raise ValueError("stop_request path is a link (refused)")
    if not path.is_file():
        return None
    try:
        rec = json.loads(path.read_text(encoding="ascii"))
    except Exception as exc:
        raise ValueError(f"stop_request unparseable: {exc}")
    if not isinstance(rec, dict) or set(rec) != _STOP_RECORD_KEYS:
        raise ValueError("stop_request exact-schema violation")
    body = {k: v for k, v in rec.items() if k != "checksum"}
    if _fingerprint(body) != rec["checksum"]:
        raise ValueError("stop_request checksum mismatch")
    if rec["version"] != VERSION or \
            _fingerprint(rec["permission"]) != \
            rec["permission_sha256"]:
        raise ValueError("stop_request identity mismatch")
    errs, unresolved = validate_permission(
        rec["permission"], rec["run_id"], rec["manifest_sha256"])
    if errs or not unresolved:
        raise ValueError("stop_request permission is not a valid "
                         "unresolved stop")
    return rec


def _permission_is_stop(permission):
    if not isinstance(permission, dict):
        return False
    if permission.get("disposition") in ("pending", "blocked"):
        return True
    if permission.get("requires_owner_approval") is True:
        return True
    return any(isinstance(permission.get(k), list) and
               permission[k] for k in _FLAG_LISTS)


def submit_stop(root, run_id, permission):
    """Durable stop submission, independent of deck/measurement
    availability and of the sequence lock.  Returns a decision-like
    dict; STOP_ACCEPTED is the acknowledgement after which no
    further dispatch may occur.  Malformed/unrelated requests
    change nothing."""
    root = Path(root)
    base = {"version": VERSION, "run_id": run_id,
            "fake_calls_this_entry": 0, "sims_spent": 0,
            "live_authority": False, "qualified": False}
    if not _nonempty_str(run_id):
        return dict(base, status="REFUSED_RUN_ID",
                    errors=["run_id: non-empty string required"])
    scope = permission.get("scope") if isinstance(permission, dict) \
        else None
    manifest_sha = scope.get("manifest_sha256") \
        if isinstance(scope, dict) else None
    if not isinstance(manifest_sha, str) or \
            not re.fullmatch(r"[0-9a-f]{64}", manifest_sha or ""):
        return dict(base, status="REFUSED_PERMISSION",
                    errors=["permission.scope.manifest_sha256: "
                            "64-hex required"])
    errs, unresolved = validate_permission(permission, run_id,
                                           manifest_sha)
    if errs:
        return dict(base, status="REFUSED_PERMISSION", errors=errs)
    if not unresolved:
        return dict(base, status="REFUSED_NOT_A_STOP",
                    errors=["cleared permission is not a stop; "
                            "nothing written"])
    if _is_link(root) or (root.exists() and not root.is_dir()):
        return dict(base, status="REFUSED_STORAGE",
                    errors=["root is a link/not a directory"])
    try:
        (root / "registry").mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return dict(base, status="REFUSED_STORAGE",
                    errors=[f"stop storage unavailable: {exc} "
                            "(stop NOT saved, not acknowledged)"])
    if _is_link(root / "registry"):
        return dict(base, status="REFUSED_STORAGE",
                    errors=["registry dir is a link (refused)"])
    with _stop_locked(root):
        # Validate against durable identity if a run exists.
        reg = _registry_path(root)
        if reg.is_file() and not _is_link(reg):
            try:
                state = json.loads(reg.read_text(encoding="ascii"))
            except Exception as exc:
                return dict(base, status="REFUSED_STATE_CORRUPT",
                            errors=[f"registry unparseable, stop "
                                    f"identity cannot be validated: "
                                    f"{exc} (stop NOT saved)"])
            if state.get("run_id") != run_id or \
                    state.get("manifest_sha256") != manifest_sha:
                return dict(base, status="REFUSED_STOP_SCOPE",
                            errors=["stop scope does not match "
                                    "durable run/manifest "
                                    "(unrelated stop refused, run "
                                    "unchanged)"])
        try:
            existing = _load_stop(root)
        except ValueError as exc:
            return dict(base, status="REFUSED_STOP_STATE",
                        errors=[f"existing stop storage "
                                f"inconsistent: {exc} (new stop "
                                "NOT acknowledged)"])
        if existing is not None:
            if existing["run_id"] == run_id and \
                    existing["manifest_sha256"] == manifest_sha:
                return dict(base, status="STOP_ACCEPTED",
                            errors=["stop already recorded "
                                    "(idempotent); original "
                                    "request retained"],
                            request_id=existing["request_id"],
                            reason=existing["reason"])
            return dict(base, status="REFUSED_STOP_SCOPE",
                        errors=["a stop for a different run/"
                                "manifest is already recorded; "
                                "this request changed nothing"])
        rec = {"version": VERSION, "run_id": run_id,
               "manifest_sha256": manifest_sha,
               "permission": permission,
               "permission_sha256": _fingerprint(permission),
               "reason": "; ".join(unresolved),
               "request_id": _fingerprint(permission)[:16]}
        rec["checksum"] = _fingerprint(rec)
        try:
            _atomic_write_json(_stop_path(root), rec)
        except OSError as exc:
            return dict(base, status="REFUSED_STORAGE",
                        errors=[f"stop write failed: {exc} "
                                "(stop NOT saved, not "
                                "acknowledged)"])
        return dict(base, status="STOP_ACCEPTED",
                    errors=[f"owner stop durably recorded: "
                            f"{rec['reason']}; no dispatch after "
                            "this acknowledgement"],
                    request_id=rec["request_id"],
                    reason=rec["reason"])


def _stop_gate(root, state, calls=0):
    """Worker-side stop check.  Returns a terminal decision if a
    stop is in force (persisting it into the registry) or stop
    storage is inconsistent (dispatch blocked); else None."""
    try:
        rec = _load_stop(root)
    except ValueError as exc:
        return _decision(root, state, "REFUSED_STOP_STATE",
                         [f"stop storage unreadable/inconsistent: "
                          f"{exc}; further dispatch blocked, "
                          "0 calls"], calls=calls)
    if rec is None:
        return None
    if rec["run_id"] != state["run_id"] or \
            rec["manifest_sha256"] != state["manifest_sha256"]:
        return _decision(root, state, "REFUSED_STOP_STATE",
                         ["recorded stop scope != durable "
                          "run/manifest; further dispatch "
                          "blocked, 0 calls"], calls=calls)
    if state["stop"] is None:
        state["stop"] = {
            "reason": rec["reason"],
            "spent_at_stop": state["spent"],
            "permission_sha256": rec["permission_sha256"],
            "disposition": rec["permission"]["disposition"]}
        _persist_registry(root, state)
    return _finish(root, state, "ESCALATED_OWNER_GATE",
                   [f"owner stop in force (request "
                    f"{rec['request_id']}, spent_at_stop="
                    f"{state['stop']['spent_at_stop']}): "
                    f"{rec['reason']}; no further dispatch, "
                    "stale cleared permission cannot restart"],
                   calls=calls)


def _attempt_dir(root, spec):
    return root / "attempts" / spec["name"]


def _artifact_paths(root, spec):
    d = _attempt_dir(root, spec)
    return d, d / f"{spec['name']}.raw", d / f"{spec['name']}.log", \
        d / "receipt.json"


def _check_attempt_dirs(root, state):
    """Cross-check registry vs attempt dirs (missing/conflicting/
    swapped/pre-existing/link artifacts).  Error list, pre-debit."""
    errs = []
    attempts = root / "attempts"
    if _is_link(attempts):
        return ["attempts path is a link (refused)"]
    if attempts.exists():
        if not attempts.is_dir():
            return ["attempts exists and is not a directory"]
        extra = {p.name for p in attempts.iterdir()} - \
            {d["name"] for d in DECKS}
        if extra:
            errs.append(f"unknown attempt dirs {sorted(extra)} "
                        "(conflicting state refused)")
    for spec in DECKS:
        entry = state["decks"][spec["name"]]
        adir, raw, log, receipt = _artifact_paths(root, spec)
        status = entry["status"]
        if status == "NOT_RUN":
            if adir.exists() or _is_link(adir):
                errs.append(f"{spec['name']}: pre-existing attempt "
                            "dir/raw/log/receipt for NOT_RUN deck "
                            "(stale artifact refused pre-debit)")
            continue
        if _is_link(adir) or not adir.is_dir():
            errs.append(f"{spec['name']}: attempt dir missing/link "
                        f"for status {status} (missing state "
                        "refused, not recreated)")
            continue
        names = {p.name for p in adir.iterdir()}
        allowed = {raw.name, log.name, receipt.name}
        if names - allowed:
            errs.append(f"{spec['name']}: unknown artifacts "
                        f"{sorted(names - allowed)} in attempt dir")
        for p in (raw, log, receipt):
            if _is_link(p) and not (
                    p == raw and status in ("RAW_RECORDED",
                                            "COMMITTED_FAIL") and
                    entry.get("stage") == "invocation" and
                    not entry["raw_sha256"]):
                errs.append(f"{spec['name']}: {p.name} is a link "
                            "(refused)")
        if status == "DISPATCHED_UNCERTAIN" and \
                names - {raw.name}:
            errs.append(f"{spec['name']}: log/receipt/unknown "
                        f"artifacts {sorted(names - {raw.name})} "
                        "present for uncertain dispatch "
                        "(inconsistent; runner creates log only "
                        "when recording an outcome)")
        if status == "RESERVED_NOT_DISPATCHED" and names:
            errs.append(f"{spec['name']}: artifacts {sorted(names)} "
                        "present before dispatch (stale/pre-existing "
                        "refused)")
        if status in ("RAW_RECORDED", "COMMITTED", "COMMITTED_FAIL"):
            # A COMMITTED_FAIL at invocation stage may legitimately
            # have no raw / a link raw (the recorded defect); a
            # regular raw appearing later is conflicting.  All other
            # committed decks require regular raw+log.
            invocation_fail = entry.get("stage") == "invocation"
            if not invocation_fail and not _regular_file(raw):
                errs.append(f"{spec['name']}: raw missing/not "
                            f"regular for status {status}")
            if invocation_fail and _regular_file(raw) and \
                    not entry["raw_sha256"]:
                errs.append(f"{spec['name']}: raw appeared after "
                            "recorded silent/invalid invocation "
                            "(conflicting state)")
            if not _regular_file(log):
                errs.append(f"{spec['name']}: log missing/not "
                            f"regular for status {status}")
            if _regular_file(raw) and entry["raw_sha256"] and \
                    _sha_bytes(raw.read_bytes()) != entry["raw_sha256"]:
                errs.append(f"{spec['name']}: raw hash != registry "
                            "(swapped/tampered raw refused)")
            if _regular_file(log) and entry["log_sha256"] and \
                    _sha_bytes(log.read_bytes()) != entry["log_sha256"]:
                errs.append(f"{spec['name']}: log hash != registry")
            if _regular_file(raw) and entry["raw_sha256"]:
                st = raw.stat()
                if (st.st_size, st.st_mtime_ns, st.st_ino) != \
                        (entry["raw_bytes"], entry["raw_mtime_ns"],
                         entry["raw_inode"]):
                    errs.append(
                        f"{spec['name']}: raw bytes/mtime/inode != "
                        "registry (replaced/stale raw identity "
                        "refused even if content hash matches)")
        if status in ("COMMITTED", "COMMITTED_FAIL"):
            if entry["receipt_sha256"]:
                if not _regular_file(receipt):
                    errs.append(f"{spec['name']}: receipt missing for "
                                "committed deck")
                elif _sha_bytes(receipt.read_bytes()) != \
                        entry["receipt_sha256"]:
                    errs.append(f"{spec['name']}: receipt hash != "
                                "registry (forged/swapped receipt "
                                "refused)")
            elif _regular_file(receipt) or _is_link(receipt):
                errs.append(f"{spec['name']}: receipt file present "
                            "but registry records receipt-"
                            "persistence failure (conflicting state)")
            # receipt as a directory is the recorded persistence
            # failure itself; it revalidates as that failure.
    return errs


def _expected_receipt(state, spec, entry, measurement_result):
    return {
        "version": VERSION, "run_id": state["run_id"],
        "manifest_sha256": state["manifest_sha256"],
        "permission_sha256": state["permission_sha256"],
        "position": spec["position"], "deck_name": spec["name"],
        "attempt_id": entry["attempt_id"],
        "deck_sha256": spec["deck_sha256"], "corner": CORNER,
        "corner_label": spec["corner_label"],
        "temp_c": spec["temp_c"], "supply_v": SUPPLY_V,
        "seed": spec["seed"], "model": MODEL,
        "measurement": copy.deepcopy(MEASUREMENT),
        "stored_target_uv": spec["stored_target_uv"],
        "dispatch_start_ns": entry["dispatch_start_ns"],
        "raw_sha256": entry["raw_sha256"],
        "raw_bytes": entry["raw_bytes"],
        "raw_mtime_ns": entry["raw_mtime_ns"],
        "raw_inode": entry["raw_inode"],
        "log_sha256": entry["log_sha256"],
        "rc": entry["rc"],
        "measurement_result": measurement_result,
        "reproduction": entry["reproduction"],
        "circuit": entry["circuit"], "stage": entry["stage"],
        "error": entry["error"], "fake_calls": 1, "sims_spent": 0,
        "live_authority": False, "qualified": False}


def _recompute_outcome(reader, extractor, root, state, spec, entry):
    """Recompute one recorded outcome from durable evidence only
    (raw + log + rc + dispatch stamp).  Returns (errors, meas,
    reproduction, circuit, stage, error) where the verdict tuple is
    what the registry entry MUST contain.  Never trusts the stored
    verdict/D/measurement."""
    errs = []
    _, raw, log, _ = _artifact_paths(root, spec)
    outcome_errors = entry["outcome_errors"]
    if not isinstance(outcome_errors, list) or not all(
            isinstance(x, str) for x in outcome_errors):
        return ([f"{spec['name']}: outcome_errors not a list of "
                 "strings"], None, None, None, None, None)
    rc = entry["rc"]
    # Log evidence: canonical text binds deck+rc.
    if _regular_file(log):
        log_text = log.read_bytes().decode("ascii", "replace")
        if log_text != canonical_log_text(spec, rc) and not any(
                "log" in x for x in outcome_errors):
            errs.append(f"{spec['name']}: log content != canonical "
                        "fake log for deck/rc (forged log refused "
                        "even if registry hash was updated)")
    # Invocation-level errors that must be reflected in the record.
    must = []
    if type(rc) is not int:
        must.append("rc")
    elif rc != 0:
        must.append(f"rc {rc} != 0")
    raw_regular = _regular_file(raw)
    if entry["raw_sha256"] is None:
        if raw_regular:
            errs.append(f"{spec['name']}: regular raw present but "
                        "registry records no raw (conflicting)")
    else:
        if not raw_regular:
            errs.append(f"{spec['name']}: registry records a raw "
                        "but none regular on disk")
        elif entry["raw_mtime_ns"] is not None and \
                entry["dispatch_start_ns"] is not None and \
                entry["raw_mtime_ns"] < \
                entry["dispatch_start_ns"] - 2_000_000_000:
            must.append("stale")
    if outcome_errors:
        # Recorded invocation failure: verdict is forced.
        for frag in must:
            if not any(frag in x for x in outcome_errors):
                errs.append(f"{spec['name']}: outcome_errors do not "
                            f"record required {frag!r} failure "
                            "(forged outcome refused)")
        meas = {"status": "INVALID", "D_uv": None,
                "pair_avg_uv": None, "dx_uv": None, "signs": None,
                "variables": None, "sample_times_ns": None,
                "samples_V": None, "diffs_V": None,
                "raw_title": None,
                "errors": list(outcome_errors)}
        return errs, meas, "FAIL_INVALID", "NOT_EVALUATED", \
            "invocation", "; ".join(outcome_errors)
    if must:
        errs.append(f"{spec['name']}: rc/raw evidence requires "
                    f"invocation failure {must} but outcome_errors "
                    "is empty (forged outcome refused)")
    if not raw_regular:
        errs.append(f"{spec['name']}: clean outcome recorded but "
                    "no regular raw to recompute from")
        return errs, None, None, None, None, None
    meas = evaluate_raw(reader, extractor, spec, raw)
    repro, circuit, stage, error = verdicts_for(spec, meas)
    return errs, meas, repro, circuit, stage, error


def _reconcile_state(reader, extractor, root, state,
                     check_decision=True):
    """Appendix B: recompute the FULL decision from durable
    evidence (registry + raw + log + receipt + decision.json).
    Called before any receipt, commit or dispatch; a non-empty
    error list blocks the entry with 0 calls and no state change.
    """
    errs = _check_attempt_dirs(root, state)
    for spec in DECKS:
        entry = state["decks"][spec["name"]]
        status = entry["status"]
        name = spec["name"]
        blank = ("dispatch_start_ns", "raw_sha256", "raw_bytes",
                 "raw_mtime_ns", "raw_inode", "log_sha256",
                 "receipt_sha256", "D_uv", "reproduction",
                 "circuit", "stage", "error", "rc",
                 "measurement_result", "outcome_errors")
        if status in ("NOT_RUN", "RESERVED_NOT_DISPATCHED"):
            dirty = [k for k in blank if entry[k] is not None]
            if dirty:
                errs.append(f"{name}: {status} entry carries "
                            f"outcome fields {dirty} (forged/"
                            "conflicting state refused)")
            continue
        if type(entry["dispatch_start_ns"]) is not int or \
                entry["dispatch_start_ns"] <= 0:
            errs.append(f"{name}: dispatch_start_ns invalid for "
                        f"status {status}")
        if status == "DISPATCHED_UNCERTAIN":
            dirty = [k for k in blank
                     if k != "dispatch_start_ns"
                     and entry[k] is not None]
            if dirty:
                errs.append(f"{name}: uncertain entry carries "
                            f"outcome fields {dirty}")
            continue
        # RAW_RECORDED / COMMITTED / COMMITTED_FAIL: full recompute.
        oerrs, meas, repro, circuit, stage, error = \
            _recompute_outcome(reader, extractor, root, state,
                               spec, entry)
        errs += oerrs
        if meas is None:
            continue
        receipt_overlay = status == "COMMITTED_FAIL" and \
            entry["stage"] == "receipt_persistence"
        if entry["measurement_result"] != meas:
            errs.append(f"{name}: registry measurement_result != "
                        "recomputed from raw/log (forged summary "
                        "refused)")
        if not receipt_overlay:
            if (entry["reproduction"], entry["circuit"],
                    entry["stage"], entry["error"]) != \
                    (repro, circuit, stage, error):
                errs.append(
                    f"{name}: registry verdict "
                    f"{entry['reproduction']}/{entry['circuit']}/"
                    f"{entry['stage']} != recomputed "
                    f"{repro}/{circuit}/{stage} from raw/log "
                    "(forged outcome refused)")
            if entry["D_uv"] != meas["D_uv"]:
                errs.append(f"{name}: registry D {entry['D_uv']} "
                            f"!= recomputed {meas['D_uv']}")
        else:
            # Receipt-persistence failure overlays a recomputed
            # outcome; the underlying outcome must still reconcile
            # and no receipt may be recorded as persisted.
            if entry["reproduction"] != "FAIL_INVALID" or \
                    entry["receipt_sha256"] is not None or \
                    not entry["error"] or \
                    "receipt persistence failed" not in \
                    entry["error"]:
                errs.append(f"{name}: receipt_persistence record "
                            "inconsistent")
            if entry["D_uv"] != meas["D_uv"]:
                errs.append(f"{name}: registry D {entry['D_uv']} "
                            f"!= recomputed {meas['D_uv']}")
            if entry["circuit"] != circuit:
                errs.append(f"{name}: registry circuit "
                            f"{entry['circuit']} != recomputed "
                            f"{circuit}")
        if status == "COMMITTED" and repro != "PASS":
            errs.append(f"{name}: COMMITTED but recomputed "
                        f"reproduction {repro}")
        if status == "COMMITTED_FAIL" and not receipt_overlay and \
                repro == "PASS":
            errs.append(f"{name}: COMMITTED_FAIL but recomputed "
                        "reproduction PASS")
        # Receipt evidence.
        _, _, _, receipt_path = _artifact_paths(root, spec)
        expected_receipt = _expected_receipt(state, spec, entry,
                                             meas)
        # The receipt records the outcome as recorded, before any
        # receipt-persistence overlay.
        if receipt_overlay:
            expected_receipt.update(reproduction=repro,
                                    circuit=circuit, stage=stage,
                                    error=error)
        expected_bytes = json.dumps(
            expected_receipt, indent=1,
            sort_keys=True).encode("ascii")
        if status == "RAW_RECORDED":
            if entry["receipt_sha256"] is not None and \
                    entry["receipt_sha256"] != \
                    _sha_bytes(expected_bytes):
                errs.append(f"{name}: RAW_RECORDED receipt hash "
                            "!= recomputed receipt")
            if _regular_file(receipt_path) and \
                    receipt_path.read_bytes() != expected_bytes:
                errs.append(f"{name}: pre-existing receipt != "
                            "recomputed expected receipt (forged "
                            "receipt refused before commit)")
        elif entry["receipt_sha256"]:
            if _regular_file(receipt_path) and \
                    receipt_path.read_bytes() != expected_bytes:
                errs.append(f"{name}: receipt != recomputed "
                            "expected receipt (forged/swapped "
                            "receipt refused)")
            if _sha_bytes(expected_bytes) != \
                    entry["receipt_sha256"]:
                errs.append(f"{name}: registry receipt hash != "
                            "recomputed receipt")
    if check_decision:
        errs += _reconcile_decision_file(root, state)
    return errs


def _reconcile_decision_file(root, state):
    """Stored decision.json must equal the recomputed full
    decision; a decision file on an incomplete run, or any field
    forgery, is an inconsistency (never silently overwritten)."""
    path = root / "decision.json"
    if not path.exists() and not _is_link(path):
        return []
    if _is_link(path) or path.is_dir():
        # Persistence-failure artifact: terminal runs report it as
        # such (caller), incomplete runs must not dispatch past it.
        if _overall_status(state) == "INCOMPLETE":
            return ["decision.json is a directory/link on an "
                    "incomplete run (inconsistent durable "
                    "evidence; remove it to resume, 0 calls)"]
        return []
    try:
        stored = json.loads(path.read_text(encoding="ascii"))
    except Exception as exc:
        return [f"decision.json unparseable: {exc}"]
    if not isinstance(stored, dict) or \
            set(stored) != _DECISION_KEYS:
        return ["decision.json exact-schema violation (forged "
                "summary refused)"]
    overall = _overall_status(state)
    if overall == "INCOMPLETE":
        return [f"decision.json present ({stored.get('status')!r}) "
                "but recomputed decision is INCOMPLETE (forged/"
                "stale summary refused, not overwritten)"]
    recomputed = _decision(root, state, overall)
    errs = []
    for k in ("version", "status", "run_id", "manifest_sha256",
              "decks", "spent_reservations", "sims_spent",
              "live_authority", "qualified"):
        if stored.get(k) != recomputed[k]:
            errs.append(f"stored decision {k} != recomputed "
                        "(forged summary refused)")
    if type(stored["fake_calls_this_entry"]) is not int or \
            not (0 <= stored["fake_calls_this_entry"] <= 4):
        errs.append("stored decision fake_calls_this_entry invalid")
    if not isinstance(stored["errors"], list) or not all(
            isinstance(x, str) for x in stored["errors"]):
        errs.append("stored decision errors invalid")
    return errs


def _decision(root, state, status, errors=(), calls=0):
    decks = []
    for spec in DECKS:
        entry = state["decks"][spec["name"]] if state else None
        decks.append({
            "position": spec["position"], "name": spec["name"],
            "attempt_id": entry["attempt_id"] if entry else None,
            "status": entry["status"] if entry else "NOT_RUN",
            "reproduction": entry["reproduction"] if entry else None,
            "circuit": entry["circuit"] if entry else None,
            "D_uv": entry["D_uv"] if entry else None,
            "stored_target_uv": spec["stored_target_uv"],
            "temp_c": spec["temp_c"], "seed": spec["seed"],
            "deck_sha256": spec["deck_sha256"],
            "error": entry["error"] if entry else None})
    return {"version": VERSION, "status": status,
            "run_id": state["run_id"] if state else None,
            "manifest_sha256": state["manifest_sha256"]
            if state else None,
            "decks": decks,
            "spent_reservations": state["spent"] if state else 0,
            "fake_calls_this_entry": calls, "sims_spent": 0,
            "live_authority": False, "qualified": False,
            "errors": list(errors)}


def _finish(root, state, status, errors=(), calls=0):
    """Durable decision; persistence failure is never a success."""
    decision = _decision(root, state, status, errors, calls)
    if state is not None:
        try:
            if _is_link(root / "decision.json") or \
                    (root / "decision.json").is_dir():
                raise OSError("decision.json is a link/directory")
            _atomic_write_json(root / "decision.json", decision)
        except OSError as exc:
            decision = _decision(
                root, state, "FAIL_DECISION_PERSISTENCE",
                list(errors) + [f"decision persistence failed: {exc} "
                                "(no success claimed)"], calls)
    return decision


def _overall_status(state):
    statuses = [state["decks"][d["name"]]["status"] for d in DECKS]
    if state["stop"] is not None:
        return "ESCALATED_OWNER_GATE"
    if "DISPATCHED_UNCERTAIN" in statuses:
        return "BLOCKED_UNCERTAIN"
    for spec in DECKS:
        entry = state["decks"][spec["name"]]
        if entry["status"] == "COMMITTED_FAIL":
            if entry["reproduction"] == "FAIL_NONREPRODUCTION":
                return "STOPPED_NONREPRODUCTION"
            return "STOPPED_INVALID"
    if all(s == "COMMITTED" for s in statuses):
        if any(state["decks"][d["name"]]["circuit"] == "FAIL"
               for d in DECKS):
            return "REPRODUCTION_PASS_CIRCUIT_FAIL"
        return "REPRODUCTION_PASS_CIRCUIT_PASS"
    return "INCOMPLETE"


# ------------------------------------------------------------------ run
def run023(root, *, run_id, permission, resume=False, attempt_ids=None,
           simulator=None, scenario=None, deck_dir=None,
           cut_hook=None):
    """One integrated entry (start / continue / reconcile / reopen).
    resume=True requires saved state; ordinary entry on a completed
    run revalidates with 0 calls, on an incomplete run reconciles /
    continues the SAME reservations.  Returns decision dict."""
    root = Path(root)
    # ---- input validation, nothing created on malformed input
    if not _nonempty_str(run_id):
        return _decision(root, None, "REFUSED_RUN_ID",
                         ["run_id: non-empty string required"])
    if not isinstance(resume, bool):
        return _decision(root, None, "REFUSED_ENTRY_MODE",
                         ["resume: literal bool required"])
    if attempt_ids is not None:
        if not isinstance(attempt_ids, (list, tuple)) or \
                len(attempt_ids) != 4 or \
                not all(_nonempty_str(a) for a in attempt_ids) or \
                len(set(attempt_ids)) != 4:
            return _decision(root, None, "REFUSED_ATTEMPT_IDS",
                             ["attempt_ids: 4 unique non-empty "
                              "strings in deck order required"])
        attempt_ids = list(attempt_ids)
    if simulator is not None and not isinstance(
            simulator, CountingFakeSimulator023):
        return _decision(root, None, "REFUSED_SIMULATOR",
                         ["simulator must be a counting fake "
                          "(CountingFakeSimulator023); no live "
                          "backend/callable path exists, 0 calls"])
    if simulator is None:
        try:
            simulator = CountingFakeSimulator023(scenario)
        except ValueError as exc:
            return _decision(root, None, "REFUSED_SCENARIO", [str(exc)])
    manifest, manifest_sha = build_manifest(run_id, attempt_ids)
    perrs, unresolved = validate_permission(permission, run_id,
                                            manifest_sha)
    if unresolved and not perrs:
        # Mission023: a valid same-scope stop is persisted FIRST,
        # independent of deck/measurement availability (appendix A
        # pin case) and of the sequence lock (active case).  It
        # must never be rejected by a failing preflight check.
        ack = submit_stop(root, run_id, permission)
        if ack["status"] == "STOP_ACCEPTED":
            return _decision(root, None, "ESCALATED_OWNER_GATE",
                             ack["errors"])
        return _decision(root, None, ack["status"], ack["errors"])
    if perrs:
        # A stop whose scope binds a different manifest (e.g.
        # custom attempt ids not repeated here) is validated by
        # submit_stop against durable identity instead.
        if _permission_is_stop(permission):
            ack = submit_stop(root, run_id, permission)
            if ack["status"] == "STOP_ACCEPTED":
                return _decision(root, None,
                                 "ESCALATED_OWNER_GATE",
                                 ack["errors"])
            return _decision(root, None, ack["status"],
                             ack["errors"])
        return _decision(root, None, "REFUSED_PERMISSION", perrs)
    # ---- pre-debit pins: decks + measurement code.  An already
    # recorded stop takes precedence over a pin failure for a
    # cleared entry: the stop, not the missing deck, is the reason
    # no dispatch happens.
    deck_errs = preflight_decks(deck_dir)
    reader = extractor = None
    meas_err = None
    if not deck_errs:
        try:
            reader, extractor = load_measurement_modules()
        except Exception as exc:
            meas_err = str(exc)
    if deck_errs or meas_err:
        try:
            rec = _load_stop(root) if (root / "registry").is_dir() \
                else None
        except ValueError as exc:
            return _decision(root, None, "REFUSED_STOP_STATE",
                             [str(exc)])
        if rec is not None and rec["run_id"] == run_id and \
                rec["manifest_sha256"] == manifest_sha:
            return _decision(root, None, "ESCALATED_OWNER_GATE",
                             [f"owner stop in force (request "
                              f"{rec['request_id']}): "
                              f"{rec['reason']}; pin failure does "
                              "not clear it, 0 calls"])
        if deck_errs:
            return _decision(root, None, "REFUSED_DECK_PIN",
                             deck_errs)
        return _decision(root, None, "REFUSED_MEASUREMENT_PIN",
                         [meas_err])
    # ---- root / orphan handling (no writes on refusal)
    if _is_link(root):
        return _decision(root, None, "REFUSED_STORAGE",
                         ["root is a link (refused)"])
    if root.exists() and not root.is_dir():
        return _decision(root, None, "REFUSED_STORAGE",
                         ["root exists and is not a directory"])
    registry_file = _registry_path(root)
    if resume and not registry_file.is_file():
        return _decision(root, None, "REFUSED_NO_SAVED_STATE",
                         ["resume requested but no saved registry; "
                          "refusing instead of silently starting "
                          "fresh, 0 calls, nothing created"])
    if root.exists():
        entries = {p.name for p in root.iterdir()
                   if not re.fullmatch(
                       r"\.decision\.json\.tmp\.\d+\.[0-9a-f]+",
                       p.name)}
        if entries - {"registry", "attempts", "decision.json"}:
            return _decision(root, None, "REFUSED_CONFLICTING_STATE",
                             [f"unknown root entries "
                              f"{sorted(entries - {'registry', 'attempts', 'decision.json'})}"])
        if not registry_file.is_file() and entries and not (
                entries == {"registry"} and
                _stop_path(root).is_file()):
            # Sole exception: a stop recorded before the run was
            # created (registry/stop_request.json only).  The
            # state-creation stop gate then persists it, 0 calls.
            return _decision(root, None, "REFUSED_MISSING_STATE",
                             ["registry missing but attempt/decision "
                              "artifacts remain (lost state refused; "
                              "no second debit), 0 calls"])
    else:
        root.mkdir(parents=True)
    (root / "registry").mkdir(exist_ok=True)
    if _is_link(root / "registry"):
        return _decision(root, None, "REFUSED_STORAGE",
                         ["registry dir is a link (refused)"])

    calls_at_start = simulator.calls
    with _locked(root) as acquired:
        if not acquired:
            return _decision(root, None, "REJECTED_LOCKED",
                             ["another writer holds the registry "
                              "lock; refused with 0 calls (concurrent "
                              "processes cannot double-spend)"])
        try:
            state = _load_registry(root)
        except ValueError as exc:
            return _decision(root, None, "REFUSED_STATE_CORRUPT",
                             [str(exc)])
        if state is None:
            if resume:
                return _decision(root, None, "REFUSED_NO_SAVED_STATE",
                                 ["no saved registry; 0 calls"])
            state = _new_state(run_id, manifest, manifest_sha,
                               permission)
            gate = _stop_gate(root, state)
            if gate is not None:
                # _stop_gate persisted registry+stop if matching;
                # on scope mismatch it blocks without creating a
                # run that could dispatch past the stop.
                return gate
            if unresolved:
                state["stop"] = {
                    "reason": "; ".join(unresolved),
                    "spent_at_stop": 0,
                    "permission_sha256": _fingerprint(permission),
                    "disposition": permission["disposition"]}
                _persist_registry(root, state)
                return _finish(root, state, "ESCALATED_OWNER_GATE",
                               [f"owner stop persisted before debit: "
                                f"{state['stop']['reason']}"])
            _persist_registry(root, state)
        else:
            if state["run_id"] != run_id or \
                    state["manifest_sha256"] != manifest_sha:
                return _decision(
                    root, state, "REFUSED_MANIFEST_CONFLICT",
                    ["run/manifest/attempt binding differs from "
                     "durable registry (one attempt per deck across "
                     "restarts even if attempt_id changes; existing "
                     "run never replaced), 0 calls"])
            # Appendix B: recompute the full decision from durable
            # evidence before any stop-persist, receipt, commit or
            # dispatch.  Inconsistency blocks with 0 calls and no
            # state change (registry/decision bytes untouched).
            errs = _reconcile_state(reader, extractor, root, state)
            if errs:
                return _decision(root, state,
                                 "REFUSED_STATE_INCONSISTENT", errs)
            gate = _stop_gate(root, state)
            if gate is not None:
                return gate
            if state["stop"] is not None:
                # Durable stop: stale cleared (or a repeated valid
                # blocked) permission cannot restart, ordinary or
                # resume.  Malformed/unrelated permissions were
                # already refused above and change nothing.
                return _finish(
                    root, state, "ESCALATED_OWNER_GATE",
                    [f"owner stop persisted "
                     f"(spent_at_stop="
                     f"{state['stop']['spent_at_stop']}): "
                     f"{state['stop']['reason']}; stale cleared "
                     "permission cannot restart, 0 calls"])
            if unresolved:
                # Appendix A: valid same-scope unresolved permission
                # after a first commit (or any incomplete point)
                # persists the stop durably.
                if _overall_status(state) == "INCOMPLETE":
                    state["stop"] = {
                        "reason": "; ".join(unresolved),
                        "spent_at_stop": state["spent"],
                        "permission_sha256":
                            _fingerprint(permission),
                        "disposition": permission["disposition"]}
                    _persist_registry(root, state)
                    return _finish(
                        root, state, "ESCALATED_OWNER_GATE",
                        [f"owner stop persisted after "
                         f"{state['spent']} reservation(s): "
                         f"{state['stop']['reason']}; remaining "
                         "decks NOT_RUN, 0 calls this entry"])
                # Terminal/uncertain: no dispatch is possible, so
                # there is nothing to stop; do not rewrite a
                # terminal decision.  Fall through to the terminal
                # handling below with the gate noted.
            elif permission != state["permission"]:
                return _decision(root, state,
                                 "REFUSED_PERMISSION_CONFLICT",
                                 ["permission differs from durable "
                                  "registry permission, 0 calls"])
        if _overall_status(state) == "BLOCKED_UNCERTAIN":
            return _finish(root, state, "BLOCKED_UNCERTAIN",
                           ["a dispatched attempt has no recorded "
                            "outcome; uncertain dispatch blocked, "
                            "debit kept, no duplicate call, "
                            "remaining decks NOT_RUN"])
        if any(state["decks"][d["name"]]["status"] ==
               "COMMITTED_FAIL" for d in DECKS):
            return _finish(root, state, _overall_status(state),
                           ["first failure already recorded; "
                            "remaining decks NOT_RUN, 0 calls"])
        if all(state["decks"][d["name"]]["status"] == "COMMITTED"
               for d in DECKS):
            return _finish(root, state, _overall_status(state),
                           ["reopened: recomputed from raw/log/"
                            "receipt/registry/decision, 0 calls"])

        # ---- sequence
        for spec in DECKS:
            entry = state["decks"][spec["name"]]
            if entry["status"] == "COMMITTED":
                continue
            adir, raw_path, log_path, receipt_path = \
                _artifact_paths(root, spec)
            # Appendix B gate before reservation/dispatch/receipt:
            # recompute from durable evidence; inconsistency means
            # no further call, receipt or commit in this entry.
            errs = _reconcile_state(reader, extractor, root, state)
            if errs:
                return _decision(
                    root, state, "REFUSED_STATE_INCONSISTENT", errs,
                    calls=simulator.calls - calls_at_start)
            gate = _stop_gate(
                root, state,
                calls=simulator.calls - calls_at_start)
            if gate is not None:
                return gate
            if entry["status"] == "NOT_RUN":
                # Fresh exclusive attempt dir, then reservation.
                attempts = root / "attempts"
                if _is_link(attempts):
                    return _decision(root, state,
                                     "REFUSED_CONFLICTING_STATE",
                                     ["attempts is a link"])
                attempts.mkdir(exist_ok=True)
                try:
                    adir.mkdir()          # exclusive: must be fresh
                except FileExistsError:
                    return _decision(
                        root, state, "REFUSED_CONFLICTING_STATE",
                        [f"{spec['name']}: attempt dir pre-exists "
                         "(stale raw/log/receipt refused pre-debit)"])
                if any(adir.iterdir()):
                    return _decision(root, state,
                                     "REFUSED_CONFLICTING_STATE",
                                     [f"{spec['name']}: attempt dir "
                                      "not empty pre-debit"])
                with _stop_locked(root):
                    # Serialize reservation with stop acceptance:
                    # a stop acknowledged first precludes the debit.
                    try:
                        rec = _load_stop(root)
                    except ValueError:
                        rec = "inconsistent"
                    if rec is None:
                        entry["status"] = "RESERVED_NOT_DISPATCHED"
                        _persist_registry(root, state)
                if entry["status"] == "NOT_RUN":
                    return _stop_gate(
                        root, state,
                        calls=simulator.calls - calls_at_start)
                if cut_hook:
                    cut_hook("before_dispatch", spec["name"])
            if entry["status"] == "RESERVED_NOT_DISPATCHED":
                errs = _reconcile_state(reader, extractor, root,
                                        state)
                if errs:
                    return _decision(
                        root, state, "REFUSED_STATE_INCONSISTENT",
                        errs, calls=simulator.calls - calls_at_start)
                # Final dispatch decision, serialized with stop
                # acceptance under the short stop lock: check stop
                # + persist DISPATCHED_UNCERTAIN atomically w.r.t.
                # submit_stop.  A stop acknowledged before this
                # gate precludes dispatch; a dispatch through this
                # gate may complete exactly once.
                with _stop_locked(root):
                    try:
                        rec = _load_stop(root)
                    except ValueError:
                        rec = "inconsistent"
                    if rec is None:
                        entry["status"] = "DISPATCHED_UNCERTAIN"
                        entry["dispatch_start_ns"] = time.time_ns()
                        _persist_registry(root, state)
                if entry["status"] == "RESERVED_NOT_DISPATCHED":
                    return _stop_gate(
                        root, state,
                        calls=simulator.calls - calls_at_start)
                invocation = {
                    "run_id": run_id,
                    "manifest_sha256": manifest_sha,
                    "attempt_id": entry["attempt_id"],
                    "deck_name": spec["name"],
                    "position": spec["position"],
                    "deck_sha256": spec["deck_sha256"],
                    "corner": CORNER, "temp_c": spec["temp_c"],
                    "supply_v": SUPPLY_V, "seed": spec["seed"],
                    "model": MODEL,
                    "measurement": copy.deepcopy(MEASUREMENT),
                    "stored_target_uv": spec["stored_target_uv"],
                    "argv": ["FAKE023", "-b", spec["name"]]}
                try:
                    outcome = simulator(invocation, raw_path)
                except SimulatedCut:
                    raise
                except BaseException:
                    raise     # uncertain: registry already says so
                except Exception as exc:  # pragma: no cover - fake err
                    outcome = {"rc": 1, "log_text":
                               f"fake raised {type(exc).__name__}: "
                               f"{exc}\n"}
                _record_outcome(root, state, spec, entry, outcome)
                if cut_hook:
                    cut_hook("after_raw", spec["name"])
            if entry["status"] == "RAW_RECORDED":
                # Appendix B gate before receipt/commit.
                errs = _reconcile_state(reader, extractor, root,
                                        state)
                if errs:
                    return _decision(
                        root, state, "REFUSED_STATE_INCONSISTENT",
                        errs, calls=simulator.calls - calls_at_start)
                # Receipt (exclusive) then commit; reconcile path
                # reuses an existing receipt only if byte-exact.
                # Measurement is recomputed from raw/log, never
                # taken from a transient or stored summary.
                _, meas, _, _, _, _ = _recompute_outcome(
                    reader, extractor, root, state, spec, entry)
                receipt = _expected_receipt(state, spec, entry, meas)
                receipt_bytes = json.dumps(
                    receipt, indent=1, sort_keys=True).encode("ascii")
                if receipt_path.exists() or _is_link(receipt_path):
                    if _regular_file(receipt_path) and \
                            receipt_path.read_bytes() != receipt_bytes:
                        return _decision(
                            root, state, "REFUSED_CONFLICTING_STATE",
                            [f"{spec['name']}: pre-existing receipt "
                             "is not the exact expected receipt "
                             "(forged receipt refused); no success, "
                             "no duplicate call"])
                    if not _regular_file(receipt_path):
                        # Receipt path is a directory/link: receipt
                        # persistence failure, terminal, no success.
                        entry["status"] = "COMMITTED_FAIL"
                        entry["reproduction"] = "FAIL_INVALID"
                        entry["stage"] = "receipt_persistence"
                        entry["error"] = (
                            (entry["error"] + "; " if entry["error"]
                             else "") +
                            "receipt persistence failed: receipt "
                            "path is a directory/link (no success "
                            "claimed)")
                        entry["receipt_sha256"] = None
                        _persist_registry(root, state)
                        return _finish(
                            root, state, "STOPPED_INVALID",
                            [entry["error"]],
                            calls=simulator.calls - calls_at_start)
                    entry["receipt_sha256"] = _sha_bytes(receipt_bytes)
                else:
                    try:
                        _exclusive_write(receipt_path, receipt_bytes)
                    except OSError as exc:
                        entry["status"] = "COMMITTED_FAIL"
                        entry["reproduction"] = "FAIL_INVALID"
                        entry["stage"] = "receipt_persistence"
                        entry["error"] = (
                            f"receipt persistence failed: {exc} "
                            "(no success claimed)")
                        entry["receipt_sha256"] = None
                        _persist_registry(root, state)
                        return _finish(
                            root, state, "STOPPED_INVALID",
                            [entry["error"]],
                            calls=simulator.calls - calls_at_start)
                    entry["receipt_sha256"] = _sha_bytes(receipt_bytes)
                if cut_hook:
                    cut_hook("after_receipt", spec["name"])
                errs = _reconcile_state(reader, extractor, root,
                                        state)
                if errs:
                    return _decision(
                        root, state, "REFUSED_STATE_INCONSISTENT",
                        errs, calls=simulator.calls - calls_at_start)
                entry["status"] = "COMMITTED" if \
                    entry["reproduction"] == "PASS" else \
                    "COMMITTED_FAIL"
                _persist_registry(root, state)
                if cut_hook:
                    cut_hook("after_commit", spec["name"])
                if entry["status"] == "COMMITTED_FAIL":
                    return _finish(
                        root, state, _overall_status(state),
                        [f"first failure at position "
                         f"{spec['position']} ({spec['name']}): "
                         f"{entry['error']}; remaining decks "
                         "NOT_RUN"],
                        calls=simulator.calls - calls_at_start)
                continue
            # Any other status here is a programming/state error.
            return _decision(root, state, "REFUSED_STATE_INCONSISTENT",
                             [f"{spec['name']}: unexpected status "
                              f"{entry['status']}"])
        return _finish(root, state, _overall_status(state),
                       calls=simulator.calls - calls_at_start)


def _record_outcome(root, state, spec, entry, outcome):
    """Validate fake outcome + artifacts; transition to RAW_RECORDED
    with verdicts (pass or fail) durably recorded.  Receipt/commit
    happen in the caller so cuts can land between them."""
    _, raw_path, log_path, receipt_path = _artifact_paths(root, spec)
    reader, extractor = load_measurement_modules()
    errors = []
    rc = None
    log_text = None
    if not isinstance(outcome, dict) or \
            set(outcome) != {"rc", "log_text"}:
        errors.append(f"fake outcome exact schema {{rc, log_text}} "
                      f"violated: {sorted(outcome) if isinstance(outcome, dict) else type(outcome).__name__} "
                      "(forged summary/extra field refused)")
        if isinstance(outcome, dict):
            rc, log_text = outcome.get("rc"), outcome.get("log_text")
    else:
        rc, log_text = outcome["rc"], outcome["log_text"]
    entry["rc"] = rc if type(rc) is int else repr(rc)
    if type(rc) is not int:
        errors.append(f"rc {rc!r} is not int (bool excluded; "
                      "rc=False refused)")
    elif rc != 0:
        errors.append(f"rc {rc} != 0")
    if not isinstance(log_text, str):
        errors.append("log_text: string required")
        log_text = ""
    elif log_text != canonical_log_text(spec, rc):
        errors.append("log_text != canonical fake log for deck/rc "
                      "(log evidence contract violated)")
    # Artifact checks: new raw, no links, no pre-created log/receipt,
    # no unknown entries, not stale.
    adir = raw_path.parent
    names = {p.name for p in adir.iterdir()}
    if names - {raw_path.name}:
        errors.append(f"fake pre-created/unknown artifacts "
                      f"{sorted(names - {raw_path.name})} in attempt "
                      "dir (log/receipt must be runner-created)")
    raw_ok = _regular_file(raw_path)
    if _is_link(raw_path):
        errors.append("raw is a link (refused)")
        raw_ok = False
    if raw_path.exists() and not raw_ok and not _is_link(raw_path):
        errors.append("raw artifact is not a regular file "
                      "(directory/other refused)")
    if not raw_path.exists() and not _is_link(raw_path):
        errors.append("silent fake: rc outcome with no new raw "
                      "artifact (refused; stale raw cannot pass "
                      "because attempt dir was fresh/exclusive)")
    elif raw_ok:
        st = raw_path.stat()
        entry["raw_bytes"] = st.st_size
        entry["raw_mtime_ns"] = st.st_mtime_ns
        entry["raw_inode"] = st.st_ino
        entry["raw_sha256"] = _sha_bytes(raw_path.read_bytes())
        if st.st_size == 0:
            errors.append("raw artifact empty")
        if st.st_mtime_ns < entry["dispatch_start_ns"] - 2_000_000_000:
            errors.append("raw artifact stale (mtime predates "
                          "dispatch; refused)")
    # Runner-created log (exclusive).  If the fake pre-created it,
    # record hash of what is there but the error above already fails.
    if not log_path.exists() and not _is_link(log_path):
        _exclusive_write(log_path, log_text.encode("ascii",
                                                   "replace"))
    if _regular_file(log_path):
        entry["log_sha256"] = _sha_bytes(log_path.read_bytes())
    if errors:
        meas = {"status": "INVALID", "D_uv": None,
                "pair_avg_uv": None, "dx_uv": None, "signs": None,
                "variables": None, "sample_times_ns": None,
                "samples_V": None, "diffs_V": None,
                "raw_title": None, "errors": errors}
        entry["reproduction"] = "FAIL_INVALID"
        entry["circuit"] = "NOT_EVALUATED"
        entry["stage"] = "invocation"
        entry["error"] = "; ".join(errors)
        entry["D_uv"] = None
    else:
        meas = evaluate_raw(reader, extractor, spec, raw_path)
        repro, circuit, stage, error = verdicts_for(spec, meas)
        entry["reproduction"] = repro
        entry["circuit"] = circuit
        entry["stage"] = stage
        entry["error"] = error
        entry["D_uv"] = meas["D_uv"]
    entry["status"] = "RAW_RECORDED"
    # Durable outcome evidence: stored so reconciliation can compare
    # it against a recomputation from raw/log/rc.  It is never
    # trusted on its own (appendix B).
    entry["measurement_result"] = meas
    entry["outcome_errors"] = list(errors)
    _persist_registry(root, state)
    return meas


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Mission023 integrated offline fake runner "
                    "(0 sims, no live backend)")
    parser.add_argument("--root")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--attempt-ids",
                        help="comma-separated, deck order")
    parser.add_argument("--permission-file")
    parser.add_argument("--scenario-file")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--submit-stop", action="store_true",
                        help="submit a durable stop for an existing "
                             "run (no sequence lock, no deck/"
                             "measurement availability needed)")
    parser.add_argument("--show-manifest", action="store_true")
    args = parser.parse_args(argv)
    attempt_ids = args.attempt_ids.split(",") \
        if args.attempt_ids else None
    manifest, manifest_sha = build_manifest(args.run_id, attempt_ids)
    if args.show_manifest:
        print(json.dumps({"manifest": manifest,
                          "manifest_sha256": manifest_sha}, indent=1))
        return 0
    if not args.root or not args.permission_file:
        parser.error("--root and --permission-file required")
    permission = json.loads(Path(args.permission_file).read_text())
    if args.submit_stop or _permission_is_stop(permission):
        ack = submit_stop(args.root, args.run_id, permission)
        print(json.dumps(ack, indent=1, sort_keys=True))
        return 2 if ack["status"] == "STOP_ACCEPTED" else 2
    scenario = json.loads(Path(args.scenario_file).read_text()) \
        if args.scenario_file else None
    decision = run023(args.root, run_id=args.run_id,
                      permission=permission, resume=args.resume,
                      attempt_ids=attempt_ids, scenario=scenario)
    print(json.dumps(decision, indent=1, sort_keys=True))
    if decision["status"] == "REJECTED_LOCKED":
        return 3
    return 0 if decision["status"].startswith(
        "REPRODUCTION_PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
