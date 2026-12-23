#!/usr/bin/env python3
"""Mission018 worker B: offline SUMMARY_REPLAY of the frozen Mission017 /
autonomy016 chopper evidence. NO simulations are run (0 new GF180 sims).

Provenance / reuse: the Mission017 verifier is imported by path, unmodified,
from ../..//mission017/chopper/replay_verify.py and its sha256 is checked
against the frozen value recorded below; a hash mismatch is an error and
cannot pass. On top of it this module independently recomputes D from the
four stored pair_avg_uv values per row (its own statistics code, not the
017 stats function) and cross-checks the two computations.

Level label: SUMMARY_REPLAY. Raw .raw waveforms are absent, so D cannot be
re-extracted from waveforms; D is recomputed from stored pair averages.
A SUMMARY_REPLAY pass would still not be raw-waveform qualification, and
the actual frozen data recompute to FAIL (ff125), which is preserved.

Fail-closed contract -- verdict is PASS only if ALL hold:
  * 017 verify() returns zero errors (counts, duplicates, identity,
    deck/log match, units/schema, D == mean(pair_avg), producer flags);
  * this module's independent D/statistics agree with 017 within rounding;
  * any supplied summary claim (string verdict or dict of numbers) matches
    the recomputed verdict/numbers -- an optimistic/fabricated summary is
    an error, never trusted;
  * permission disposition is explicitly "cleared" (missing/pending/other
    cannot pass, even on otherwise-passing data);
  * evidence_complete is literal True (1 / "true" / missing cannot pass).
Otherwise verdict is FAIL (clean data, gate not met) or REJECTED (errors:
the evidence cannot be trusted / is not permitted to pass).
"""
import hashlib
import importlib.util
import json
import math
import statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission018/replay
REC = HERE.parents[1]                            # recovery/
M017_VERIFY = REC / "mission017" / "chopper" / "replay_verify.py"
# Frozen Mission017 module hash, recorded 2026-12-23 (Mission018 start).
M017_VERIFY_SHA256 = ("c27de625a39aa694b76f304708f992b30300d57fa5e61685e"
                      "b6606acddb9c327")
SRC = REC / "autonomy016" / "circuit"
LEVEL = "SUMMARY_REPLAY"
GATE_UV = 500.0
SEEDS = list(range(101, 112))
CORNERS = ("ff125", "ffm40")


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _load_m017():
    spec = importlib.util.spec_from_file_location("m017_replay_verify",
                                                  M017_VERIFY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def provenance():
    """Module/input paths (relative to recovery/) + sha256 hashes."""
    def rel(p):
        return str(Path(p).relative_to(REC))
    decks = sorted((SRC / "decks").glob("*.spice"))
    logs = sorted((SRC / "logs").glob("*.log"))
    agg = hashlib.sha256()
    for p in decks + logs:
        agg.update(p.name.encode())
        agg.update(bytes.fromhex(_sha256(p)))
    return {
        "level": LEVEL,
        "replay018_module": {"path": rel(Path(__file__)),
                             "sha256": _sha256(Path(__file__))},
        "mission017_module_reused_unmodified": {
            "path": rel(M017_VERIFY), "sha256": _sha256(M017_VERIFY),
            "expected_sha256": M017_VERIFY_SHA256,
            "hash_matches_frozen": _sha256(M017_VERIFY) == M017_VERIFY_SHA256},
        "inputs": {
            "ledger": {"path": rel(SRC / "ledger.json"),
                       "sha256": _sha256(SRC / "ledger.json")},
            "results": {"path": rel(SRC / "results.json"),
                        "sha256": _sha256(SRC / "results.json")},
            "decks_and_logs_aggregate_sha256": agg.hexdigest(),
            "n_decks": len(decks), "n_logs": len(logs),
            "n_raw_waveforms": len(list(SRC.rglob("*.raw"))),
        },
        "sims_spent_mission018_replay": 0,
    }


def _own_stats(vals):
    m, s = st.mean(vals), st.stdev(vals)
    return {"n": len(vals), "mean_uv": round(m, 2),
            "sigma_sample_uv": round(s, 2),
            "absmean_plus_3sigma_uv": round(abs(m) + 3 * s, 2),
            "max_abs_uv": round(max(abs(v) for v in vals), 2),
            "both_metrics_le_500": bool(abs(m) + 3 * s <= GATE_UV
                                        and max(abs(v) for v in vals)
                                        <= GATE_UV)}


def _permission_cleared(permission):
    if isinstance(permission, dict):
        return permission.get("disposition") == "cleared"
    return permission == "cleared"


def replay(ledger, results, decks, logs, summary_claim=None,
           permission=None, evidence_complete=None):
    """Pure/offline. Returns report dict; report['verdict'] in
    PASS / FAIL / REJECTED. Only PASS may be treated as passing, and even
    then only at SUMMARY_REPLAY level."""
    errors = []
    prov = provenance()
    if not prov["mission017_module_reused_unmodified"]["hash_matches_frozen"]:
        errors.append("mission017 replay_verify.py hash != frozen hash "
                      "(provenance broken; cannot pass)")
    if not _permission_cleared(permission):
        errors.append(f"permission disposition not cleared: {permission!r} "
                      "(missing permission cannot pass)")
    if evidence_complete is not True:
        errors.append(f"evidence_complete is not literal True: "
                      f"{evidence_complete!r} (cannot pass)")

    # 017 verifier (identity/deck/log/unit/count/fabricated-claim checks).
    m017 = _load_m017()
    claim_str = summary_claim if isinstance(summary_claim, str) else None
    e017, rep017 = m017.verify(ledger, results, decks, logs,
                               summary_claim=claim_str)
    errors.extend(f"mission017: {e}" for e in e017)

    # Independent D from the four pair averages (own code path).
    rows = {}
    for r in results if isinstance(results, list) else []:
        pa = r.get("pair_avg_uv") if isinstance(r, dict) else None
        if (isinstance(pa, list) and len(pa) == 4
                and all(isinstance(x, (int, float))
                        and not isinstance(x, bool) and math.isfinite(x)
                        for x in pa)
                and r.get("kind") == "paired_mc"):
            rows[(r.get("corner"), r.get("seed"))] = sum(pa) / 4.0
    own, recomputed = {}, None
    if all((c, s) in rows for c in CORNERS for s in SEEDS):
        own = {c: _own_stats([rows[(c, s)] for s in SEEDS]) for c in CORNERS}
        own_subset = {c: _own_stats([rows[(c, s)] for s in range(101, 106)])
                      for c in CORNERS}
        recomputed = ("PASS" if all(own[c]["both_metrics_le_500"]
                                    for c in CORNERS) else "FAIL")
        # Cross-check independent stats vs 017 report (rounding only).
        for c in CORNERS:
            for k in ("absmean_plus_3sigma_uv", "max_abs_uv", "mean_uv"):
                if abs(own[c][k] - rep017["per_corner"][c][k]) > 0.02:
                    errors.append(f"independent vs mission017 {c}.{k}: "
                                  f"{own[c][k]} != {rep017['per_corner'][c][k]}")
    else:
        own_subset = {}
        errors.append("independent replay: paired MC rows incomplete "
                      "(omitted seed/corner cannot pass)")

    # Fabricated/optimistic summary dict: numbers checked, never trusted.
    if isinstance(summary_claim, dict):
        if summary_claim.get("verdict") != recomputed:
            errors.append(f"summary claim verdict "
                          f"{summary_claim.get('verdict')!r} != recomputed "
                          f"{recomputed!r} (fabricated/optimistic summary)")
        for c in CORNERS:
            claimed = (summary_claim.get("per_corner") or {}).get(c) or {}
            for k, v in claimed.items():
                if k in own.get(c, {}) and isinstance(v, (int, float)) \
                        and abs(v - own[c][k]) > 0.02:
                    errors.append(f"summary claim {c}.{k}={v} != recomputed "
                                  f"{own[c][k]} (optimistic summary)")

    verdict = "REJECTED" if errors else recomputed
    return {
        "level": LEVEL,
        "level_note": "raw waveforms absent; D recomputed from stored "
                      "pair_avg_uv (4 pair averages/row); not raw "
                      "extraction, not qualification, no adoption",
        "verdict": verdict,
        "qualified": verdict == "PASS",
        "recomputed_verdict": recomputed,
        "records": len(results) if isinstance(results, list) else None,
        "per_corner": own,
        "subset_seeds101_105": own_subset,
        "exceeding_seeds_ff125": [s for s in SEEDS
                                  if ("ff125", s) in rows
                                  and abs(rows[("ff125", s)]) > GATE_UV],
        "mission017_report": rep017,
        "context_frozen": {
            "afe_optionC_shortfall_um2": 8217,
            "afe_headline_k_um2": 428.967,
            "note": "context only, not re-measured here; AFE fit FAIL "
                    "retained, core1.25x not adopted"},
        "provenance": prov,
        "errors": errors,
    }


def load_frozen():
    return _load_m017().load_src()


if __name__ == "__main__":
    rep = replay(*load_frozen(), permission={"disposition": "cleared"},
                 evidence_complete=True)
    (HERE / "replay018.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: rep[k] for k in
                      ("level", "verdict", "records", "per_corner",
                       "subset_seeds101_105", "exceeding_seeds_ff125",
                       "errors")}, indent=1))
    # Exit 0 only if replay itself is clean (verdict FAIL on frozen data is
    # the honest, expected outcome -- it is not a replay error).
    raise SystemExit(1 if rep["errors"] else 0)
