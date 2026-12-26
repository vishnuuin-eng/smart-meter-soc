"""AEIC-RD-EVO-001 Stage C evidence adapter v2 (research only).

Corrective closure: specifications, corner coverage, expected artifact
hashes, topology and expected provenance live in an AcceptanceManifest
that must be registered through the independent control plane
(register_manifest / load_trusted_manifest with a pinned digest) before
any record can qualify.  A submitter-supplied manifest that was never
registered, or whose digest differs from the registered one (relaxed
thresholds, dropped gates, substituted hashes), is rejected.
Artifact hashes are computed from submitted artifact *bytes*; self-
declared hashes are never accepted as proof.  Every submitted
measurement -- including unexpected gates/corners -- is validated for
type, unit, physical validity and finiteness.  Malformed input yields
a controlled NOT_QUALIFIED result, never an exception.  The evidence
digest cryptographically binds manifest, measurements, artifact
hashes, provenance, gate results and verdict.
Extends aeic.cpa/1.0 semantics; does not fork CPA.  No production claim.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass, field

SCHEMA = "aeic.evidence/2.0"
NONNEG = {"power_w", "area_um2", "wirelength_um", "idd_a", "noise_vrms",
          "ripple_vpp", "kickback_v", "offset_v", "ugb_hz"}
_HEX = set("0123456789abcdef")


def _is_hash(v):
    return isinstance(v, str) and len(v) == 64 and all(c in _HEX for c in v)


def _canon(obj):
    """Deterministic canonical encoding; malformed values via repr."""
    if obj is None or isinstance(obj, (bool, int, str)):
        return obj
    if isinstance(obj, float):
        return {"__float__": repr(obj)}  # distinguishes nan/inf/-0.0
    if isinstance(obj, dict):
        return {str(k): _canon(obj[k]) for k in sorted(obj, key=lambda x: str(x))}
    if isinstance(obj, (list, tuple)):
        return [_canon(x) for x in obj]
    return {"__repr__": repr(obj)}


def _digest(obj):
    return hashlib.sha256(json.dumps(_canon(obj), sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class Gate:
    name: str
    unit: str
    lo: float | None = None
    hi: float | None = None
    corners: tuple = ("nom",)

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("gate name")
        if not isinstance(self.unit, str) or not self.unit:
            raise ValueError("gate unit")
        if self.lo is None and self.hi is None:
            raise ValueError("unbounded gate")
        for v in (self.lo, self.hi):
            if v is not None and (isinstance(v, bool)
                                  or not isinstance(v, (int, float))
                                  or not math.isfinite(v)):
                raise ValueError("nonfinite bound")
        if self.lo is not None and self.hi is not None and self.lo > self.hi:
            raise ValueError("lo>hi")
        if (not isinstance(self.corners, tuple) or not self.corners
                or len(set(self.corners)) != len(self.corners)
                or not all(isinstance(c, str) and c for c in self.corners)):
            raise ValueError("corners")


@dataclass(frozen=True)
class AcceptanceManifest:
    """Immutable, independently controlled acceptance criteria."""
    manifest_id: str
    gates: tuple                      # tuple[Gate, ...], mandatory, non-empty
    expected_artifacts: tuple         # tuple[(name, sha256hex), ...] non-empty
    topology_hash: str                # required; empty = protection disabled
    expected_provenance: tuple = ()   # tuple[(key, value), ...] exact match
    version: str = "1"

    def __post_init__(self):
        errs = self._validate()
        if errs:
            raise ValueError(";".join(errs))

    def _validate(self):
        e = []
        if not isinstance(self.manifest_id, str) or not self.manifest_id:
            e.append("MANIFEST_ID")
        if not isinstance(self.gates, tuple) or not self.gates:
            e.append("EMPTY_MANIFEST_GATES")
        else:
            names = [g.name if isinstance(g, Gate) else None for g in self.gates]
            if any(n is None for n in names):
                e.append("BAD_GATE_TYPE")
            if len(set(names)) != len(names):
                e.append("DUPLICATE_GATE")
            for g in self.gates:
                if isinstance(g, Gate):
                    try:
                        Gate(g.name, g.unit, g.lo, g.hi, g.corners)
                    except Exception:
                        e.append(f"BAD_GATE:{g.name}")
        if not isinstance(self.expected_artifacts, tuple) or not self.expected_artifacts:
            e.append("EMPTY_MANIFEST_ARTIFACTS")
        else:
            seen = set()
            for item in self.expected_artifacts:
                if not (isinstance(item, tuple) and len(item) == 2
                        and isinstance(item[0], str) and item[0] and _is_hash(item[1])):
                    e.append("BAD_EXPECTED_ARTIFACT")
                elif item[0] in seen:
                    e.append("DUPLICATE_ARTIFACT")
                else:
                    seen.add(item[0])
        if not isinstance(self.topology_hash, str) or not self.topology_hash:
            e.append("TOPOLOGY_PROTECTION_DISABLED")
        if not isinstance(self.expected_provenance, tuple):
            e.append("BAD_PROVENANCE_SPEC")
        else:
            for item in self.expected_provenance:
                if not (isinstance(item, tuple) and len(item) == 2
                        and all(isinstance(x, str) and x for x in item)):
                    e.append("BAD_PROVENANCE_SPEC")
        return e

    def canonical(self):
        return {"manifest_id": self.manifest_id, "version": self.version,
                "gates": [{"name": g.name, "unit": g.unit, "lo": g.lo,
                           "hi": g.hi, "corners": list(g.corners)}
                          for g in self.gates],
                "expected_artifacts": sorted(self.expected_artifacts),
                "topology_hash": self.topology_hash,
                "expected_provenance": sorted(self.expected_provenance)}

    @property
    def digest(self):
        return _digest(self.canonical())


# --- independent control plane -------------------------------------------------
_TRUSTED: dict[str, AcceptanceManifest] = {}


def register_manifest(manifest: AcceptanceManifest) -> str:
    """Register a review-controlled manifest; returns its pinned digest.
    In production this is called only from the review-controlled loader,
    never from candidate submission code."""
    if not isinstance(manifest, AcceptanceManifest):
        raise TypeError("manifest")
    errs = manifest._validate()
    if errs:
        raise ValueError(";".join(errs))
    _TRUSTED[manifest.digest] = manifest
    return manifest.digest


def load_trusted_manifest(path: str, pinned_digest: str) -> AcceptanceManifest:
    """Load manifest JSON from a review-controlled path and pin its digest."""
    with open(path) as f:
        d = json.load(f)
    m = AcceptanceManifest(
        manifest_id=d["manifest_id"],
        gates=tuple(Gate(g["name"], g["unit"], g.get("lo"), g.get("hi"),
                         tuple(g["corners"])) for g in d["gates"]),
        expected_artifacts=tuple(tuple(x) for x in d["expected_artifacts"]),
        topology_hash=d["topology_hash"],
        expected_provenance=tuple(tuple(x) for x in d.get("expected_provenance", [])),
        version=str(d.get("version", "1")))
    if m.digest != pinned_digest:
        raise ValueError("manifest digest != pinned digest")
    register_manifest(m)
    return m


@dataclass
class Record:
    candidate_id: str
    artifact_bytes: dict              # name -> bytes (hashes computed here)
    measurements: dict                # gate -> {corner: (value, unit)}
    manifest: AcceptanceManifest
    topology_hash: str = ""
    status: str = "completed"
    submitted_flags: dict = field(default_factory=dict)  # IGNORED
    provenance: dict = field(default_factory=dict)
    gates: object = None              # legacy submitter gates: must match manifest


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def verify(r) -> dict:
    """Fail-closed verification.  Never raises on malformed input."""
    errors: list[str] = []
    gate_results: dict[str, bool] = {}
    computed_hashes: dict[str, str] = {}
    manifest_digest = None
    try:
        if not isinstance(r, Record):
            raise TypeError("record type")
        m = r.manifest
        if not isinstance(m, AcceptanceManifest):
            errors.append("MISSING_MANIFEST")
            m = None
        else:
            errors.extend(m._validate())
            manifest_digest = m.digest
            if manifest_digest not in _TRUSTED:
                errors.append("UNAUTHORIZED_MANIFEST")
            elif _TRUSTED[manifest_digest].canonical() != m.canonical():
                errors.append("MANIFEST_SUBSTITUTION")
        if not isinstance(r.candidate_id, str) or not r.candidate_id:
            errors.append("BAD_CANDIDATE_ID")
        if r.status != "completed":
            errors.append(f"STATUS_{str(r.status).upper()}")
        if r.gates is not None and m is not None:
            try:
                sub = [(g.name, g.unit, g.lo, g.hi, tuple(g.corners)) for g in r.gates]
                man = [(g.name, g.unit, g.lo, g.hi, tuple(g.corners)) for g in m.gates]
                if sub != man:
                    errors.append("SUBMITTER_GATES_DIFFER_FROM_MANIFEST")
            except Exception:
                errors.append("MALFORMED_SUBMITTER_GATES")

        # artifacts: hash actual bytes, compare to manifest
        if not isinstance(r.artifact_bytes, dict):
            errors.append("MALFORMED_ARTIFACTS")
        else:
            for k, v in r.artifact_bytes.items():
                if not isinstance(k, str) or not isinstance(v, (bytes, bytearray)):
                    errors.append(f"ARTIFACT_NOT_BYTES:{k}")
                else:
                    computed_hashes[k] = sha256_bytes(bytes(v))
            if m is not None:
                expected = dict(m.expected_artifacts)
                if set(r.artifact_bytes) != set(expected):
                    errors.append("PARTIAL_MANIFEST")
                for k, h in expected.items():
                    if computed_hashes.get(k) != h:
                        errors.append(f"STALE_HASH:{k}")

        # topology: mandatory, cannot be disabled
        if m is not None and m.topology_hash:
            if r.topology_hash != m.topology_hash:
                errors.append("TOPOLOGY_LOCK_VIOLATION")

        # provenance: exact expected values
        if not isinstance(r.provenance, dict):
            errors.append("MALFORMED_PROVENANCE")
        elif m is not None:
            for k, v in m.expected_provenance:
                if r.provenance.get(k) != v:
                    errors.append(f"WRONG_PROVENANCE:{k}")
            for key in ("pdk", "deck", "model", "simulator", "seed"):
                if not r.provenance.get(key):
                    errors.append(f"MISSING_PROVENANCE:{key}")

        # measurements: validate EVERYTHING submitted, incl. unexpected
        if not isinstance(r.measurements, dict):
            errors.append("MALFORMED_MEASUREMENTS")
            meas_all = {}
        else:
            meas_all = r.measurements
        gate_by_name = {g.name: g for g in m.gates} if m else {}
        for gname, meas in meas_all.items():
            if gname not in gate_by_name:
                errors.append(f"UNEXPECTED_GATE:{gname}")
            if not isinstance(meas, dict):
                errors.append(f"MALFORMED_GATE_MEASUREMENTS:{gname}")
                continue
            g = gate_by_name.get(gname)
            for corner, entry in meas.items():
                if g is not None and corner not in g.corners:
                    errors.append(f"UNEXPECTED_CORNER:{gname}:{corner}")
                if not (isinstance(entry, (tuple, list)) and len(entry) == 2):
                    errors.append(f"MALFORMED_MEASUREMENT:{gname}:{corner}")
                    continue
                val, unit = entry
                if g is not None and unit != g.unit:
                    errors.append(f"WRONG_UNIT:{gname}:{corner}")
                if isinstance(val, bool) or not isinstance(val, (int, float)) \
                        or not math.isfinite(val):
                    errors.append(f"NONFINITE:{gname}:{corner}")
                    continue
                if gname in NONNEG and val < 0:
                    errors.append(f"IMPOSSIBLE_NEGATIVE:{gname}:{corner}")
        # mandatory gate/corner coverage + absolute bounds (manifest only)
        if m is not None:
            for g in m.gates:
                meas = meas_all.get(g.name)
                if not isinstance(meas, dict):
                    errors.append(f"MISSING_GATE:{g.name}")
                    gate_results[g.name] = False
                    continue
                ok = True
                for c in g.corners:
                    if c not in meas:
                        errors.append(f"MISSING_CORNER:{g.name}:{c}")
                        ok = False
                        continue
                    entry = meas[c]
                    if not (isinstance(entry, (tuple, list)) and len(entry) == 2):
                        ok = False
                        continue
                    val, unit = entry
                    if unit != g.unit or isinstance(val, bool) \
                            or not isinstance(val, (int, float)) \
                            or not math.isfinite(val):
                        ok = False
                        continue
                    if g.lo is not None and val < g.lo:
                        errors.append(f"BELOW_SPEC:{g.name}:{c}={val}<{g.lo}")
                        ok = False
                    if g.hi is not None and val > g.hi:
                        errors.append(f"ABOVE_SPEC:{g.name}:{c}={val}>{g.hi}")
                        ok = False
                gate_results[g.name] = ok
    except Exception as exc:  # controlled failure, never propagate
        errors.append(f"MALFORMED_INPUT:{type(exc).__name__}")

    errors = sorted(set(errors))
    qualified = (not errors) and bool(gate_results) and all(gate_results.values())
    verdict = "QUALIFIED" if qualified else "NOT_QUALIFIED"
    try:
        bound = {"schema": SCHEMA, "candidate_id": getattr(r, "candidate_id", None),
                 "manifest_digest": manifest_digest,
                 "measurements": getattr(r, "measurements", None),
                 "artifact_hashes_computed": computed_hashes,
                 "provenance": getattr(r, "provenance", None),
                 "topology_hash": getattr(r, "topology_hash", None),
                 "status": getattr(r, "status", None),
                 "gate_results": gate_results, "errors": errors,
                 "verdict": verdict}
        digest = _digest(bound)
    except Exception:
        digest = _digest({"verdict": verdict, "errors": errors})
    return {"schema": SCHEMA,
            "candidate_id": getattr(r, "candidate_id", None),
            "verdict": verdict, "gate_results": gate_results,
            "errors": errors, "manifest_digest": manifest_digest,
            "artifact_hashes_computed": computed_hashes,
            "submitted_flags_ignored": getattr(r, "submitted_flags", {}),
            "digest": digest}
