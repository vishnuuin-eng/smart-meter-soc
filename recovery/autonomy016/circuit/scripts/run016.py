#!/usr/bin/env python3
"""AEIC-ANALOG-AUTONOMY-016 circuit workstream: paired-seed transistor MC
for chopper core1.25x at ff125 and ff-40, + one hot-mean recentring nominal.
Cap 24 ngspice sims total incl invalid/reruns. No push, no whole-mission ZIP.

Deck generation / mismatch method reused verbatim from autonomy015
circuit/scripts/run015.py (itself copied from autonomy014 run014.py):
SPEC clamp+off50, R16 extraction, mismatch via
  .param sw_stat_mismatch=1 / sw_stat_global=0 / .options seed=N
inserted after design.ngspice include. core125 = mnf/mpc/mnc/mpref/mpout
(8 devices, CORE_DEVS) w,l x sqrt(1.25), area x1.25, W/L kept, input
mp1/mp2 m=13 excluded. Pre-run --check (no sim): generated core125 ff125
nominal deck diffed vs autonomy015 deck modulo raw-write path.

PRE-REGISTERED (written before any 016 sim):
 PRIOR core125 nominal D uV [autonomy015 TRANSISTOR_SIM]: tt27 -301.24,
  ff125 -424.40, ss125 -172.78, ssm40 -73.71, ffm40 +207.78; nominal
  all-corner PASS max|D|=424.40, excursion<=1.867V, P 0.80-0.98mW.
 PRIOR MC sigma ffm40: base 139.6 uV (013, n=5 seeds101-105, mean+266.44,
  |mean|+3s=685 FAIL), core2x 97.6 uV (014, n=5, mean-21.05, 314 PASS
  screen). Gate UNCHANGED: |D|<=500 uV.
 MC plan: core125 mismatch, seeds 101-111 (n=11) at BOTH ff125 and ffm40,
  same seed set per corner (paired across corners; seeds101-105 also pair
  with 013/014 ffm40 history). 22 sims.
 CRITERION (per corner, both must pass): |mean| + 3*sigma_sample <= 500 uV
  AND max|D| <= 500 uV. n=11 is a screen, not qualification (sigma
  estimate itself uncertain). Arithmetic expectation [ESTIMATE]: ff125
  mean~-424 leaves sigma<=25 uV; prior ffm40 sigma 98-140 uV predicts
  FAIL at ff125 and likely ffm40 (|mean|~208 leaves sigma<=97 uV).
  FAIL preserved honestly; no gate relaxation, no seed dropping: invalid
  (rc!=0 / non-finite D) sims count against cap and are reported; the
  1 reserve sim may rerun ONE invalid MC seed/corner once (name *_r1,
  original kept in ledger/results, rerun value used only if valid, both
  reported). A second invalid => that seed/corner missing, n reduced,
  paired stats on common valid seeds, verdict cannot be PASS.
 Recentring (only if budget allows after MC+any rerun; 1 sim):
  core1125 = same 8 devices w,l x sqrt(1.125), area x1.125, input m=13,
  nominal ff125 only. Rationale: monotonic area knob between base
  (ff125 -313 PRIOR) and core125 (-424.40); log-area interpolation
  [ESTIMATE] D~-372 uV, sigma allowance (500-372)/3~43 uV vs 25 uV for
  core125, at ~half the excess area (+~528 vs +1055 um2/OTA [ESTIMATE,
  linear in excess area]) and ~5% sigma penalty if core-dominated
  [ESTIMATE sqrt(1.25/1.125)]. Input-m counter-shift rejected: in7 was
  falsified at ss in 015. Direction confirmed if D > -424.40 (less
  negative); useful recentring if |D|<=380 uV. Nominal ff125 only:
  other corners + MC NOT run, candidate NOT qualified/adopted.
  If recentring sim invalid and reserve unused, one rerun (total<=24).
 Worst case 22+1+1=24/24. Production NOT approved."""
import json, math, re, statistics as st, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent          # autonomy016/circuit
REC = HERE.parents[1]                                   # recovery/
sys.path.insert(0, str(REC/"autonomy015/circuit/scripts"))
import run015 as R
R.HERE = HERE; R.CAP = 24
R.LEDGER = HERE/"ledger.json"; R.RESULTS = HERE/"results.json"
R.VARIANTS.update({"core125": (1.25, 13), "core1125": (1.125, 13)})
SEEDS = list(range(101, 112)); CORNERS = ["ff125", "ffm40"]

def valid_rows():
    return [r for r in R.results() if r.get("valid")]

def mc_value(corner, seed):
    """Valid D for seed/corner, preferring a valid rerun; else None."""
    rows = [r for r in valid_rows() if r.get("kind") == "paired_mc"
            and r["corner"] == corner and r["seed"] == seed]
    return rows[-1]["D_pair_mean_uv"] if rows else None

def stats(vals):
    m = st.mean(vals); s = st.stdev(vals) if len(vals) > 1 else float("nan")
    return dict(n=len(vals), mean_uv=round(m, 2), sigma_sample_uv=round(s, 2),
                absmean_plus_3sigma_uv=round(abs(m) + 3*s, 2),
                max_abs_uv=round(max(abs(v) for v in vals), 2),
                min_uv=round(min(vals), 2), max_uv=round(max(vals), 2),
                criterion_pass=bool(abs(m) + 3*s <= 500 and max(abs(v) for v in vals) <= 500))

def main():
    for corner in CORNERS:
        for s in SEEDS:
            R.chop_run(f"pair_core125_s{s}_{corner}", corner, "core125",
                       True, s, "paired_mc")
    # one reserve rerun for a single invalid MC seed/corner
    missing = [(c, s) for c in CORNERS for s in SEEDS if mc_value(c, s) is None]
    print("missing/invalid MC:", missing, "ledger", len(R.ledger()), flush=True)
    if len(missing) == 1 and len(R.ledger()) < R.CAP:
        c, s = missing[0]
        R.chop_run(f"pair_core125_s{s}_{c}_r1", c, "core125", True, s, "paired_mc")
        missing = [(c, s) for c in CORNERS for s in SEEDS if mc_value(c, s) is None]
    # recentring nominal, only if budget allows (keep <=24 incl. its rerun)
    if len(R.ledger()) < R.CAP:
        res = R.chop_run("core1125_ff125_nom", "ff125", "core1125",
                         False, None, "recentre_nominal")
        if not res.get("valid") and len(R.ledger()) < R.CAP:
            R.chop_run("core1125_ff125_nom_r1", "ff125", "core1125",
                       False, None, "recentre_nominal")
    else:
        print("recentring skipped: no budget (pre-registered)", flush=True)
    for c in CORNERS:
        vals = [mc_value(c, s) for s in SEEDS]
        print(c, vals)
        if all(v is not None for v in vals):
            print(c, json.dumps(stats(vals)), flush=True)
    print("ledger", len(R.ledger()), "/", R.CAP, flush=True)

if __name__ == "__main__":
    if "--check" in sys.argv:
        mine = R.chop_body("core125_ff125_nom", "ff125", False, None, "core125")
        ref = (REC/"autonomy015/circuit/decks/core125_ff125_nom.spice").read_text()
        norm = lambda x: re.sub(r"write \S+", "write RAW", x)
        print("core125 ff125 nominal deck identical to autonomy015 modulo raw path:",
              norm(mine) == norm(ref))
        if norm(mine) != norm(ref):
            import difflib
            print("\n".join(list(difflib.unified_diff(
                norm(ref).splitlines(), norm(mine).splitlines(), lineterm=""))[:40]))
        for v in ("core125", "core1125"):
            for c in CORNERS:
                b = R.chop_body(f"chk_{v}_{c}", c, True, 101, v)
                assert "sw_stat_mismatch=1" in b and ".options seed=101" in b
                print("gen ok", v, c, "mismatch+seed present")
    else:
        main()
