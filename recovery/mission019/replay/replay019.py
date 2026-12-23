#!/usr/bin/env python3
"""Mission019 worker A: evidence-bound SUMMARY_REPLAY (offline, 0 sims).

Fixes the Mission018 defect reproduced in evidence_failing_first.log:
replay018 trusted caller-supplied in-memory rows, so a consistent
+250 uV mutation of the hot rows returned PASS/qualified=True with
provenance hashes of the *unmutated* files on disk.

Binding contract here:
  * replay_frozen() reads evidence from disk itself. Every one of the 48
    frozen inputs (ledger, results, 23 decks, 23 logs under
    autonomy016/circuit) is read ONCE; the same bytes are hashed against
    frozen_manifest.json and parsed, and the computation runs only on
    objects parsed from those hashed bytes. Missing/extra/duplicate/
    substituted inputs -- on disk or in memory -- are REJECTED even if
    D/pair_avg/flags are mutually consistent.
  * frozen_manifest.json is itself pinned by MANIFEST_SHA256 below, so a
    tampered manifest cannot re-pin substituted evidence.
  * The Mission017 verifier's sha256 is checked BEFORE it is imported
    (executed from the hashed bytes, never re-read from disk).
  * replay_supplied() exists only to be rejected: supplied objects are
    content-compared against the manifest-validated frozen evidence;
    any mismatch is REJECTED. Identical supplied data is still computed
    from the frozen objects, never from the caller's copies.
  * replay_synthetic() is explicitly labelled SYNTHETIC.

Verdicts: FAIL (trustworthy evidence, gate not met, errors == []),
REJECTED (invalid/untrusted evidence or missing permission), or
SUMMARY_REPLAY_SCREEN_PASS (screen only). qualified is ALWAYS False:
SUMMARY_REPLAY (D recomputed from stored pair averages, raw waveforms
absent) never grants design qualification, synthetic or frozen.
"""
import hashlib
import json
import math
import statistics as st
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent            # mission019/replay
REC = HERE.parents[1]                              # recovery/
MANIFEST_PATH = HERE / "frozen_manifest.json"
# Pinned 2026-12-23 after generating frozen_manifest.json from disk.
MANIFEST_SHA256 = ("47fe841d0c2cd1e26758f53d51c94adc054a79e06b5de80f773c"
                   "c24380c94cc4")
VERIFIER_REL = "mission017/chopper/replay_verify.py"
VERIFIER_SHA256 = ("c27de625a39aa694b76f304708f992b30300d57fa5e61685eb6"
                   "606acddb9c327")
LEVEL = "SUMMARY_REPLAY"
GATE_UV = 500.0
SEEDS = list(range(101, 112))
CORNERS = ("ff125", "ffm40")
NOMINAL = "core1125_ff125_nom"
NAMES = [f"pair_core125_s{s}_{c}" for c in CORNERS for s in SEEDS] + [NOMINAL]
EXPECTED_PATHS = (["autonomy016/circuit/ledger.json",
                   "autonomy016/circuit/results.json"]
                  + [f"autonomy016/circuit/decks/{n}.spice" for n in NAMES]
                  + [f"autonomy016/circuit/logs/{n}.log" for n in NAMES])


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _canon_sha(obj):
    return _sha(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=True).encode())


def _exec_verifier(source_bytes, path):
    """Execute verifier from already-hashed bytes (separate seam so tests
    can prove it is not called when the pinned hash mismatches)."""
    mod = types.ModuleType("m017_replay_verify_bound")
    mod.__file__ = str(path)
    exec(compile(source_bytes, str(path), "exec"), mod.__dict__)
    return mod


def _load_verifier(rec_root):
    """Hash BEFORE import. Returns (module_or_None, errors, provenance)."""
    path = Path(rec_root) / VERIFIER_REL
    try:
        raw = path.read_bytes()                    # read once
    except OSError as e:
        return None, [f"verifier unreadable: {e}"], {"path": VERIFIER_REL}
    digest = _sha(raw)
    prov = {"path": VERIFIER_REL, "sha256": digest,
            "expected_sha256": VERIFIER_SHA256,
            "hash_matches_pinned": digest == VERIFIER_SHA256,
            "hash_checked_before_import": True}
    if digest != VERIFIER_SHA256:
        return None, ["mission017 replay_verify.py sha256 != pinned hash; "
                      "not imported (provenance broken)"], prov
    return _exec_verifier(raw, path), [], prov


def _load_frozen(rec_root=REC, manifest_path=MANIFEST_PATH):
    """Read+hash+parse all 48 inputs from the same bytes.

    Returns (data_or_None, errors, provenance). data = dict with ledger,
    results, decks{name:text}, logs{name:text} parsed from hashed bytes.
    Any defect -> data is None and errors non-empty (REJECTED)."""
    rec_root, manifest_path = Path(rec_root), Path(manifest_path)
    errors = []
    try:
        man_raw = manifest_path.read_bytes()       # read once
    except OSError as e:
        return None, [f"frozen manifest unreadable: {e}"], {}
    man_sha = _sha(man_raw)
    prov = {"manifest": {"path": str(manifest_path), "sha256": man_sha,
                         "expected_sha256": MANIFEST_SHA256,
                         "hash_matches_pinned": man_sha == MANIFEST_SHA256},
            "n_inputs_expected": 48, "inputs_consumed": []}
    if man_sha != MANIFEST_SHA256:
        return None, ["frozen_manifest.json sha256 != pinned "
                      "MANIFEST_SHA256 (manifest tampered; cannot re-pin "
                      "evidence)"], prov
    try:
        manifest = json.loads(man_raw)
        entries = manifest["inputs"]
    except Exception as e:                          # noqa: BLE001
        return None, [f"frozen manifest unparseable: {e}"], prov
    paths = [e.get("path") for e in entries if isinstance(e, dict)]
    if len(entries) != 48 or len(paths) != 48:
        errors.append(f"manifest entry count {len(entries)} != 48")
    if len(set(paths)) != len(paths):
        errors.append("manifest contains duplicate paths")
    if set(paths) != set(EXPECTED_PATHS):
        errors.append("manifest path set != expected 48 frozen inputs "
                      f"(missing={sorted(set(EXPECTED_PATHS)-set(paths))} "
                      f"extra={sorted(set(paths)-set(EXPECTED_PATHS))})")
    # Extra/missing files on disk (names only; contents hashed below).
    for sub, ext in (("decks", ".spice"), ("logs", ".log")):
        d = rec_root / "autonomy016" / "circuit" / sub
        try:
            on_disk = {p.stem for p in d.glob(f"*{ext}")}
        except OSError:
            on_disk = set()
        if on_disk != set(NAMES):
            errors.append(f"{sub} on disk != expected 23 identities "
                          f"(missing={sorted(set(NAMES)-on_disk)} "
                          f"extra={sorted(on_disk-set(NAMES))})")
    if errors:
        return None, errors, prov
    pinned = {e["path"]: e["sha256"] for e in entries}
    raw_by_path = {}
    for rel in EXPECTED_PATHS:
        try:
            raw = (rec_root / rel).read_bytes()    # read once
        except OSError as e:
            errors.append(f"frozen input missing/unreadable {rel}: {e}")
            continue
        digest = _sha(raw)                         # hash the same bytes
        prov["inputs_consumed"].append({"path": rel, "sha256": digest})
        if digest != pinned[rel]:
            errors.append(f"frozen input substituted {rel}: sha256 "
                          f"{digest} != manifest {pinned[rel]}")
        raw_by_path[rel] = raw
    if errors:
        return None, errors, prov
    try:                                            # parse the same bytes
        data = {
            "ledger": json.loads(raw_by_path[EXPECTED_PATHS[0]]),
            "results": json.loads(raw_by_path[EXPECTED_PATHS[1]]),
            "decks": {n: raw_by_path[f"autonomy016/circuit/decks/{n}.spice"]
                      .decode("utf-8", "replace") for n in NAMES},
            "logs": {n: raw_by_path[f"autonomy016/circuit/logs/{n}.log"]
                     .decode("utf-8", "replace") for n in NAMES},
        }
    except Exception as e:                          # noqa: BLE001
        return None, [f"frozen input unparseable from hashed bytes: {e}"], prov
    prov["n_inputs_consumed"] = len(prov["inputs_consumed"])
    return data, [], prov


def _stats(vals):
    """Both gates evaluated before any rounding."""
    m, s = st.mean(vals), st.stdev(vals)
    a3, mx = abs(m) + 3 * s, max(abs(v) for v in vals)
    return {"n": len(vals), "mean_uv": round(m, 2),
            "sigma_sample_uv": round(s, 2),
            "absmean_plus_3sigma_uv": round(a3, 2),
            "max_abs_uv": round(mx, 2),
            "absmean_plus_3sigma_pass": bool(a3 <= GATE_UV),
            "max_abs_pass": bool(mx <= GATE_UV),
            "both_metrics_le_500": bool(a3 <= GATE_UV and mx <= GATE_UV)}


def _permission_cleared(p):
    return p.get("disposition") == "cleared" if isinstance(p, dict) \
        else p == "cleared"


def _evaluate(data, kind, pre_errors, prov, verifier, summary_claim=None,
              permission=None, evidence_complete=None):
    errors = list(pre_errors)
    if not _permission_cleared(permission):
        errors.append(f"permission disposition not cleared: {permission!r} "
                      "(missing permission cannot pass)")
    if evidence_complete is not True:
        errors.append(f"evidence_complete is not literal True: "
                      f"{evidence_complete!r} (cannot pass)")
    rep017, own, subset, rows, nominal = None, {}, {}, {}, None
    if data is not None and verifier is not None:
        claim_str = summary_claim if isinstance(summary_claim, str) else None
        e017, rep017 = verifier.verify(data["ledger"], data["results"],
                                       data["decks"], data["logs"],
                                       summary_claim=claim_str)
        errors.extend(f"mission017: {e}" for e in e017)
        # Independent D from the four pair averages (own code path),
        # duplicate/identity/unit checks duplicated here on purpose.
        seen = set()
        for r in data["results"] if isinstance(data["results"], list) else []:
            if not isinstance(r, dict):
                errors.append("results row is not an object")
                continue
            name = r.get("name")
            if name in seen:
                errors.append(f"duplicate results identity {name!r}")
            seen.add(name)
            if any(k.endswith("_mV") and "pair" in k for k in r):
                errors.append(f"{name}: pair averages in mV, expected uV "
                              "(changed unit)")
            pa = r.get("pair_avg_uv")
            if not (isinstance(pa, list) and len(pa) == 4 and all(
                    isinstance(x, (int, float)) and not isinstance(x, bool)
                    and math.isfinite(x) for x in pa)):
                errors.append(f"{name}: pair_avg_uv not 4 finite uV numbers")
                continue
            d = sum(pa) / 4.0
            if r.get("kind") == "paired_mc":
                key = (r.get("corner"), r.get("seed"))
                if key in rows:
                    errors.append(f"duplicate (corner,seed) {key}")
                rows[key] = d
            elif name == NOMINAL:
                nominal = d
        expected = {(c, s) for c in CORNERS for s in SEEDS}
        if set(rows) != expected:
            errors.append("paired MC identities != seeds101-111 x "
                          f"ff125/ffm40 (missing={sorted(expected-set(rows))} "
                          f"extra={sorted(set(rows)-expected)})")
        if nominal is None:
            errors.append("core1125 nominal row missing")
        if set(rows) == expected:
            own = {c: _stats([rows[(c, s)] for s in SEEDS]) for c in CORNERS}
            subset = {c: _stats([rows[(c, s)] for s in range(101, 106)])
                      for c in CORNERS}
            for c in CORNERS:                       # cross-check vs 017
                for k in ("absmean_plus_3sigma_uv", "max_abs_uv", "mean_uv"):
                    if abs(own[c][k] - rep017["per_corner"][c][k]) > 0.02:
                        errors.append(f"independent vs mission017 {c}.{k}: "
                                      f"{own[c][k]} != "
                                      f"{rep017['per_corner'][c][k]}")
    recomputed = None
    if own:
        recomputed = ("SUMMARY_REPLAY_SCREEN_PASS"
                      if all(own[c]["both_metrics_le_500"] for c in CORNERS)
                      else "FAIL")
    if isinstance(summary_claim, dict):
        claimed = summary_claim.get("verdict")
        # "PASS" is never an acceptable claim label at this level.
        if claimed != recomputed:
            errors.append(f"summary claim verdict {claimed!r} != recomputed "
                          f"{recomputed!r} (optimistic/fabricated summary)")
        for c in CORNERS:
            for k, v in ((summary_claim.get("per_corner") or {})
                         .get(c) or {}).items():
                if k in own.get(c, {}) and isinstance(v, (int, float)) \
                        and abs(v - own[c][k]) > 0.02:
                    errors.append(f"summary claim {c}.{k}={v} != recomputed "
                                  f"{own[c][k]} (optimistic summary)")
    verdict = "REJECTED" if errors else recomputed
    if verdict is None:
        verdict = "REJECTED"
        if not errors:
            errors.append("no recomputed verdict (evidence incomplete)")
    uniform = None
    if own:
        uniform = round((own["ff125"]["absmean_plus_3sigma_uv"] - GATE_UV)
                        + (own["ffm40"]["absmean_plus_3sigma_uv"] - GATE_UV), 2)
    return {
        "level": LEVEL, "evidence_kind": kind,
        "level_note": "raw waveforms absent; D recomputed from stored "
                      "pair_avg_uv (4 pair averages/row); screen only, "
                      "never design qualification or adoption",
        "verdict": verdict, "qualified": False,
        "recomputed_verdict": recomputed,
        "records": len(data["results"]) if data else None,
        "per_corner": own, "subset_seeds101_105": subset,
        "D_uv_by_corner_seed": {c: {str(s): (round(rows[(c, s)], 6)
                                             if (c, s) in rows else None)
                                    for s in SEEDS} for c in CORNERS},
        "exceeding_seeds_ff125": [s for s in SEEDS
                                  if abs(rows.get(("ff125", s), 0)) > GATE_UV],
        "nominal_core1125": {"name": NOMINAL, "variant": "core1.125",
                             "D_uv": round(nominal, 4) if nominal is not None
                             else None,
                             "in_mc_stats": False,
                             "note": "separate nominal, not in MC stats, "
                                     "not adopted"},
        "uniform_shift_incompatibility_uv": uniform,
        "context_frozen": {"afe_optionC_shortfall_um2": 8217,
                           "note": "context only, not re-measured; AFE fit "
                                   "FAIL retained"},
        "mission017_report": rep017,
        "provenance": prov, "errors": errors,
        "sims_spent_mission019_replay": 0,
    }


def replay_frozen(summary_claim=None, permission=None, evidence_complete=None,
                  rec_root=REC, manifest_path=MANIFEST_PATH):
    """Trustworthy path: reads and binds the 48 frozen inputs itself."""
    data, errors, prov = _load_frozen(rec_root, manifest_path)
    verifier, verr, vprov = _load_verifier(rec_root)
    prov["verifier"] = vprov
    return _evaluate(data, "FROZEN", errors + verr, prov, verifier,
                     summary_claim, permission, evidence_complete)


def replay_supplied(ledger, results, decks, logs, summary_claim=None,
                    permission=None, evidence_complete=None,
                    rec_root=REC, manifest_path=MANIFEST_PATH):
    """Caller-supplied data is never trusted: it must content-match the
    manifest-validated frozen evidence exactly, else REJECTED -- even if
    internally consistent (the +250 uV mutation). Computation, when the
    supplied data is identical, runs on the frozen objects."""
    data, errors, prov = _load_frozen(rec_root, manifest_path)
    verifier, verr, vprov = _load_verifier(rec_root)
    prov["verifier"] = vprov
    errors = errors + verr
    if data is not None:
        if _canon_sha(ledger) != _canon_sha(data["ledger"]):
            errors.append("supplied ledger != frozen ledger "
                          "(in-memory substitution rejected)")
        if _canon_sha(results) != _canon_sha(data["results"]):
            errors.append("supplied results != frozen results "
                          "(in-memory substitution rejected; consistent "
                          "pair_avg/D/flag mutation is not evidence)")
        for label, supplied, frozen in (("decks", decks, data["decks"]),
                                        ("logs", logs, data["logs"])):
            if not isinstance(supplied, dict) \
                    or set(supplied) != set(frozen):
                errors.append(f"supplied {label} identities != frozen "
                              "(missing/extra/duplicate identity rejected)")
            else:
                bad = [n for n in frozen
                       if not isinstance(supplied[n], str)
                       or _sha(supplied[n].encode()) != _sha(frozen[n].encode())]
                if bad:
                    errors.append(f"supplied {label} substituted for {bad}")
    return _evaluate(data, "FROZEN", errors, prov, verifier,
                     summary_claim, permission, evidence_complete)


def replay_synthetic(ledger, results, decks, logs, summary_claim=None,
                     permission=None, evidence_complete=None, rec_root=REC):
    """Explicitly SYNTHETIC data: screen arithmetic only, never qualified,
    never evidence about the frozen design."""
    verifier, verr, vprov = _load_verifier(rec_root)
    data = {"ledger": ledger, "results": results,
            "decks": decks, "logs": logs}
    prov = {"verifier": vprov, "synthetic": True,
            "note": "caller-generated; not frozen evidence"}
    return _evaluate(data, "SYNTHETIC", verr, prov, verifier,
                     summary_claim, permission, evidence_complete)


if __name__ == "__main__":
    rep = replay_frozen(permission={"disposition": "cleared"},
                        evidence_complete=True)
    (HERE / "replay019.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: rep[k] for k in
                      ("level", "evidence_kind", "verdict", "qualified",
                       "records", "per_corner", "subset_seeds101_105",
                       "exceeding_seeds_ff125", "nominal_core1125",
                       "uniform_shift_incompatibility_uv", "errors")},
                     indent=1))
    # FAIL on frozen data with errors==[] is the honest expected outcome.
    raise SystemExit(1 if rep["errors"] else 0)
