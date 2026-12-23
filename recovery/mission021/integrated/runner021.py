#!/usr/bin/env python3
"""Mission021 integrated offline runner (0 sims, counting fake only).

Single offline command routing the four frozen autonomy016 decks, in
contractual order ff125 s105, ff125 s109, ffm40 s105, ffm40 s109,
through: independent deck/extractor/reader hash pins -> exact
permission schema -> durable registry (outside attempt dirs) under an
exclusive flock -> per-deck reservation (one attempt per deck across
restarts, even if attempt_id changes) -> fresh exclusive attempt dir
-> COUNTING FAKE at the simulator boundary (this module has no live
backend, no subprocess path and no callable/live flag; a supplied
simulator must be a CountingFakeSimulator021) -> real mission020
parser/extractor (hash-pinned imports) -> independent verification
(separately implemented D/pair/dx) -> durable per-deck receipt ->
registry commit -> durable decision.

Reproduction and circuit verdicts are separate: hot D=-572.86 uV is
reproduction PASS (within +-5 uV of the stored signed target) and
circuit FAIL (|D|>500 uV), and the sequence CONTINUES.  Invalid or
non-reproducing evidence stops at the first failure; remaining decks
are NOT_RUN.  A synthetic pass grants no live authority and no
qualification: live_authority/qualified are always False, sims 0.

CLI:
  python3 runner021.py --show-manifest --run-id RUN
  python3 runner021.py --root DIR --run-id RUN \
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
EXPECTED_RAW_VARIABLES = ["time", "i(vdd)", "v(out)"]
VERSION = 21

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
        if len(write) != 1 or write[0][1].split()[:2] != ["i(vdd)",
                                                          "v(out)"]:
            errs.append(f"{spec['name']}: raw write identity/order "
                        "not i(vdd) v(out) ...")
    return errs


# ------------------------------------------------------------- fake
def raw_title(spec):
    return (f"synthetic021 deck={spec['name']} corner=FF "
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
    body = []
    for p in range(len(times)):
        body.append(f" {p}\t{cols[0][p]:.12e}")
        body += [f"\t{c[p]:.12e}" for c in cols[1:]]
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


class CountingFakeSimulator021:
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
        return {"rc": 0,
                "log_text": f"FAKE021 {spec['name']} synthetic ok "
                            "(no sim run)\n"}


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
            "errors": []}


def evaluate_raw(reader, extractor, spec, raw_path):
    """Real parser + extractor + independent verification + identity.
    Returns measurement_result dict (status OK/INVALID, D, pair, dx,
    signs, variables, errors)."""
    result = {"status": "INVALID", "D_uv": None, "pair_avg_uv": None,
              "dx_uv": None, "signs": None, "variables": None,
              "errors": []}
    try:
        trace = reader.read_raw(raw_path)
    except Exception as exc:                      # RawError / OSError
        result["errors"] = [f"parser: {exc}"]
        return result
    result["variables"] = trace.names
    if trace.names != EXPECTED_RAW_VARIABLES:
        result["errors"] = [f"raw variables {trace.names} != "
                            f"{EXPECTED_RAW_VARIABLES} (reordered/"
                            "changed variable identity refused)"]
        return result
    title = trace.headers.get("Title", "")
    if title != raw_title(spec):
        result["errors"] = [f"raw identity title {title!r} != "
                            f"{raw_title(spec)!r} (swapped raw / "
                            "changed model/corner/seed refused)"]
        return result
    meas = extractor.extract_from_raw_trace(
        trace, source_label="SYNTHETIC_FAKE021")
    if meas["status"] != "OK":
        result["errors"] = [f"extractor: {e}" for e in meas["errors"]]
        result["signs"] = meas.get("signs")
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
    for key in ("pair_avg_uv", "dx_uv"):
        if len(meas[key]) != len(indep[key]) or any(
                abs(a - b) > 1e-4
                for a, b in zip(meas[key], indep[key])):
            result["errors"] = [f"independent verification {key} "
                                "mismatch vs extractor"]
            return result
    if meas["signs"] != indep["signs"]:
        result["errors"] = ["independent verification signs mismatch"]
        return result
    result.update(status="OK", D_uv=meas["D_uv"],
                  pair_avg_uv=meas["pair_avg_uv"],
                  dx_uv=meas["dx_uv"], signs=meas["signs"],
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
                "stage": None, "error": None}
                for d, m in zip(DECKS, manifest["decks"])},
            "spent": 0, "generation": 0}


def _registry_path(root):
    return root / "registry" / "registry.json"


def _persist_registry(root, state):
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
    for k in ("version", "run_id", "manifest", "manifest_sha256",
              "permission", "permission_sha256", "status", "stop",
              "decks", "spent", "generation"):
        if k not in state:
            raise ValueError(f"registry missing field {k}")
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
                entry.get("attempt_id") != mdeck.get("attempt_id") or \
                entry.get("deck_sha256") != spec["deck_sha256"] or \
                entry.get("status") not in _DECK_STATUSES:
            raise ValueError(f"registry deck entry mismatch for "
                             f"{spec['name']}")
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
                    p == raw and status == "COMMITTED_FAIL" and
                    entry.get("stage") == "invocation" and
                    not entry["raw_sha256"]):
                errs.append(f"{spec['name']}: {p.name} is a link "
                            "(refused)")
        if status == "RESERVED_NOT_DISPATCHED" and names:
            errs.append(f"{spec['name']}: artifacts {sorted(names)} "
                        "present before dispatch (stale/pre-existing "
                        "refused)")
        if status in ("RAW_RECORDED", "COMMITTED", "COMMITTED_FAIL"):
            # A COMMITTED_FAIL at invocation stage may legitimately
            # have no raw / a link raw (the recorded defect); a
            # regular raw appearing later is conflicting.  All other
            # committed decks require regular raw+log.
            invocation_fail = status == "COMMITTED_FAIL" and \
                entry.get("stage") == "invocation"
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
        "rc": entry.get("rc"),
        "measurement_result": measurement_result,
        "reproduction": entry["reproduction"],
        "circuit": entry["circuit"], "stage": entry["stage"],
        "error": entry["error"], "fake_calls": 1, "sims_spent": 0,
        "live_authority": False, "qualified": False}


def _revalidate_committed(reader, extractor, root, state):
    """Recompute every committed deck from raw; compare receipt,
    registry and verdicts.  0 fake calls.  Error list."""
    errs = []
    for spec in DECKS:
        entry = state["decks"][spec["name"]]
        if entry["status"] not in ("COMMITTED", "COMMITTED_FAIL"):
            continue
        _, raw, _, receipt_path = _artifact_paths(root, spec)
        if not _regular_file(raw):
            if entry["stage"] in ("measurement", "reproduction",
                                  "complete") or \
                    entry["status"] == "COMMITTED":
                errs.append(f"{spec['name']}: committed raw missing")
            continue
        meas = evaluate_raw(reader, extractor, spec, raw)
        # A deck that failed before measurement (rc/silent/etc.) has
        # a recorded measurement_result in its receipt; recompute
        # verdicts only when measurement was reached.
        if entry["stage"] in ("measurement", "reproduction",
                              "complete"):
            repro, circuit, stage, error = verdicts_for(spec, meas)
            if (repro, circuit) != (entry["reproduction"],
                                    entry["circuit"]):
                errs.append(f"{spec['name']}: recomputed verdicts "
                            f"{repro}/{circuit} != registry "
                            f"{entry['reproduction']}/"
                            f"{entry['circuit']} (forged summary "
                            "refused)")
            if meas["D_uv"] != entry["D_uv"]:
                errs.append(f"{spec['name']}: recomputed D "
                            f"{meas['D_uv']} != registry "
                            f"{entry['D_uv']}")
        if entry["receipt_sha256"]:
            try:
                receipt = json.loads(
                    receipt_path.read_text(encoding="ascii"))
            except Exception as exc:
                errs.append(f"{spec['name']}: receipt unparseable {exc}")
                continue
            if not isinstance(receipt, dict) or \
                    set(receipt) != _RECEIPT_KEYS:
                errs.append(f"{spec['name']}: receipt exact-schema "
                            "violation")
                continue
            expected = _expected_receipt(
                state, spec, entry, receipt["measurement_result"])
            if receipt != expected:
                diff = [k for k in _RECEIPT_KEYS
                        if receipt.get(k) != expected.get(k)]
                errs.append(f"{spec['name']}: receipt fields {diff} "
                            "!= recomputed/registry (forged/swapped "
                            "receipt refused)")
            elif entry["stage"] in ("measurement", "reproduction",
                                    "complete") and \
                    receipt["measurement_result"] != meas:
                errs.append(f"{spec['name']}: receipt measurement "
                            "!= recomputed from raw (forged summary "
                            "refused)")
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
def run021(root, *, run_id, permission, resume=False, attempt_ids=None,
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
            simulator, CountingFakeSimulator021):
        return _decision(root, None, "REFUSED_SIMULATOR",
                         ["simulator must be a counting fake "
                          "(CountingFakeSimulator021); no live "
                          "backend/callable path exists, 0 calls"])
    if simulator is None:
        try:
            simulator = CountingFakeSimulator021(scenario)
        except ValueError as exc:
            return _decision(root, None, "REFUSED_SCENARIO", [str(exc)])
    manifest, manifest_sha = build_manifest(run_id, attempt_ids)
    perrs, unresolved = validate_permission(permission, run_id,
                                            manifest_sha)
    if perrs:
        return _decision(root, None, "REFUSED_PERMISSION", perrs)
    # ---- pre-debit pins: decks + measurement code
    deck_errs = preflight_decks(deck_dir)
    if deck_errs:
        return _decision(root, None, "REFUSED_DECK_PIN", deck_errs)
    try:
        reader, extractor = load_measurement_modules()
    except Exception as exc:
        return _decision(root, None, "REFUSED_MEASUREMENT_PIN",
                         [str(exc)])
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
        entries = {p.name for p in root.iterdir()}
        if entries - {"registry", "attempts", "decision.json"}:
            return _decision(root, None, "REFUSED_CONFLICTING_STATE",
                             [f"unknown root entries "
                              f"{sorted(entries - {'registry', 'attempts', 'decision.json'})}"])
        if not registry_file.is_file() and entries:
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
            if unresolved:
                state["status"] = "STOPPED_OWNER_GATE"
                state["stop"] = {"reason": "; ".join(unresolved),
                                 "spent_at_stop": 0}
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
            if state["stop"] is not None:
                return _finish(root, state, "ESCALATED_OWNER_GATE",
                               [f"owner stop persisted before debit "
                                f"(spent_at_stop="
                                f"{state['stop']['spent_at_stop']}): "
                                f"{state['stop']['reason']}"])
            if permission != state["permission"]:
                return _decision(root, state,
                                 "REFUSED_PERMISSION_CONFLICT",
                                 ["permission differs from durable "
                                  "registry permission, 0 calls"])
            if unresolved:
                return _decision(root, state, "REFUSED_PERMISSION",
                                 unresolved)
        # Cross-check artifacts + revalidate committed before spend.
        errs = _check_attempt_dirs(root, state)
        if errs:
            return _decision(root, state,
                             "REFUSED_CONFLICTING_STATE", errs)
        errs = _revalidate_committed(reader, extractor, root, state)
        if errs:
            return _decision(root, state,
                             "REFUSED_STATE_INCONSISTENT", errs)
        if (root / "decision.json").exists() and \
                _overall_status(state) in (
                    "REPRODUCTION_PASS_CIRCUIT_FAIL",
                    "REPRODUCTION_PASS_CIRCUIT_PASS",
                    "STOPPED_INVALID", "STOPPED_NONREPRODUCTION",
                    "BLOCKED_UNCERTAIN"):
            # Forged-summary check on reopen: stored decision must
            # match recomputation (fake_calls_this_entry excluded).
            if (root / "decision.json").is_dir() or \
                    _is_link(root / "decision.json"):
                return _finish(root, state,
                               "FAIL_DECISION_PERSISTENCE",
                               ["decision.json is a directory/link; "
                                "decision persistence failed, no "
                                "success claimed, 0 calls"])
            try:
                stored = json.loads(
                    (root / "decision.json").read_text(
                        encoding="ascii"))
            except Exception as exc:
                return _decision(root, state,
                                 "REFUSED_STATE_INCONSISTENT",
                                 [f"decision.json unparseable: {exc}"])
            recomputed = _decision(root, state, _overall_status(state))
            for k in ("status", "run_id", "manifest_sha256", "decks",
                      "spent_reservations", "sims_spent",
                      "live_authority", "qualified"):
                if stored.get(k) != recomputed[k]:
                    return _decision(
                        root, state, "REFUSED_STATE_INCONSISTENT",
                        [f"stored decision {k} != recomputed "
                         "(forged summary refused), 0 calls"])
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
                           ["reopened: revalidated from raw/receipt/"
                            "registry, 0 calls"])

        # ---- sequence
        for spec in DECKS:
            entry = state["decks"][spec["name"]]
            if entry["status"] == "COMMITTED":
                continue
            adir, raw_path, log_path, receipt_path = \
                _artifact_paths(root, spec)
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
                entry["status"] = "RESERVED_NOT_DISPATCHED"
                state["status"] = "RUNNING"
                _persist_registry(root, state)   # debit/reservation
                if cut_hook:
                    cut_hook("before_dispatch", spec["name"])
            if entry["status"] == "RESERVED_NOT_DISPATCHED":
                # Dispatch exactly once under this reservation.
                entry["status"] = "DISPATCHED_UNCERTAIN"
                entry["dispatch_start_ns"] = time.time_ns()
                _persist_registry(root, state)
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
                    "argv": ["FAKE021", "-b", spec["name"]]}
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
                # Receipt (exclusive) then commit; reconcile path
                # reuses an existing receipt only if byte-exact.
                meas = entry.pop("_measurement_result", None)
                if meas is None:
                    meas = evaluate_raw(reader, extractor, spec,
                                        raw_path)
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
    if not raw_path.exists():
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
                "variables": None, "errors": errors}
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
    entry["_measurement_result"] = meas
    # Persist without the transient measurement (recomputable from
    # raw); keep it in memory for the receipt in this entry.
    transient = entry.pop("_measurement_result")
    _persist_registry(root, state)
    entry["_measurement_result"] = transient


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Mission021 integrated offline fake runner "
                    "(0 sims, no live backend)")
    parser.add_argument("--root")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--attempt-ids",
                        help="comma-separated, deck order")
    parser.add_argument("--permission-file")
    parser.add_argument("--scenario-file")
    parser.add_argument("--resume", action="store_true")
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
    scenario = json.loads(Path(args.scenario_file).read_text()) \
        if args.scenario_file else None
    decision = run021(args.root, run_id=args.run_id,
                      permission=permission, resume=args.resume,
                      attempt_ids=attempt_ids, scenario=scenario)
    print(json.dumps(decision, indent=1, sort_keys=True))
    if decision["status"] == "REJECTED_LOCKED":
        return 3
    return 0 if decision["status"].startswith(
        "REPRODUCTION_PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
