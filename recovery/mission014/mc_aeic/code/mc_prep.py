#!/usr/bin/env python3
"""MISSION014 MC prep: PDK mismatch audit, deck transform, protocol,
ready-to-run MC runner (gated), 2-deck smoke. Chopper C13 base decks
from mission013. NO large MC here: runner refuses n>=30 execution
while nominal cold corners FAIL the precondition (mc_stats).

PDK facts (verified in files, 2026-12-23):
  design.ngspice: .param sw_stat_global=0 / sw_stat_mismatch=0
    (defaults OFF despite header comment saying default 1/1)
  sm141064.ngspice: every corner lib (typical/ff/ss/fs/sf) includes
    fets_mm; sm141064.spice .lib fets_mm nfet_03v3/pfet_03v3 subckts:
    mis_vth/mis_k = agauss(0, 0.7071*par_{vth,k}*1e-6/sqrt(par_leff*
    par_weff), 1), delvto=mis_vth*sw_stat_mismatch,
    mulu0=1-mis_k*sw_stat_mismatch, par_weff=par*(w-par_w).
    => mismatch needs sw_stat_mismatch=1 redefined AFTER design
    include (prior decks put it line 3, before .lib) AND par=m so
    Pelgrom area uses total finger area.
  agauss is parse-time: one fresh ngspice process per draw; draw IDs
  are pre-registered identifiers, NOT reproducible RNG seeds (D-08).
Unmodelled in C13 deck: SC integrator switches ideal ron20 (7 S-devices
incl reset), Cs/Cd/Cf/Cl ideal caps (no PDK cap mismatch), Rnf/Rnb
ideal resistors, ideal bias current sources, ideal PWL clock drivers
+ fixed 1.6V branch rail. MC therefore qualifies MOS-device mismatch
only, conditional on those ideals (R8 flags them gate-critical).
"""
import hashlib, json, math, re, subprocess, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
M013 = REC / "mission013" / "chopper"
NGSPICE = "/home/hatch/workspace/tools/ngspice/bin/ngspice"
H_NS = 1220.7031
SMOKE_CAP = 2
CORNERS = {  # corner: (base deck, lib, temp_C, vdd_V, nominal D uV from 013)
    "tt27":  ("cand_tt_C13_bal3slow30.spice", "typical", 27, 3.3, 319.31),
    "ff125": ("cand_ff125_C13.spice", "ff", 125, 3.6, 349.88),
    "ffm40": ("cand_ffm40_C13.spice", "ff", -40, 3.6, 1444.94),
    "ssm40": ("cand_ssm40_C13.spice", "ss", -40, 3.0, 3050.40),
    "ss125": (None, "ss", 125, 3.0, None),   # not run in 013 (budget)
}
WORST_CORNER = "ssm40"     # D 3050uV = 6.1x gate; ffm40 1445 = 2.9x

def audit_deck(text):
    mos = [l for l in text.splitlines() if re.match(r"X\w+ .*fet_03v3", l)]
    bad = []
    for l in mos:
        m = re.search(r"\bm=([\d.]+)", l); p = re.search(r"\bpar=([\d.]+)", l)
        if not m or not p or float(m.group(1)) != float(p.group(1)):
            bad.append(l.strip())
    return {
        "mos_instances": len(mos),
        "par_eq_m_violations": bad,
        "par_eq_m_ok": not bad,
        "ideal_switches": re.findall(r"(?m)^(S\w+) .*sw(?:mod|chop)", text),
        "sw_stat_lines": re.findall(r"(?m)^\.param (sw_stat_\w+=\d+)", text),
        "lib_corner": (re.search(r"(?m)^\.lib \S+ (\w+)", text) or [None, None])[1],
        "temp_C": float(re.search(r"\.options temp=([-\d.]+)", text).group(1)),
        "vdd_V": float(re.search(r"(?m)^Vdd vdd 0 ([\d.]+)", text).group(1)),
        "phi_pulse_V": float(re.search(r"Vphi1 phi1 0 PULSE\(0 ([\d.]+)", text).group(1)),
    }

def make_mc_deck(base_text, name, draw_id, raw_path):
    """Mismatch-only MC deck: explicit sw_stat lines after design
    include (override PDK defaults), global=0 (corners cover process,
    no double-count), draw_id in title+comment, raw path rewritten."""
    t = base_text
    t = re.sub(r"(?m)^\S+$", name, t, count=1)  # title line
    assert ".param sw_stat" not in t, "base deck already sets sw_stat"
    t = t.replace(".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n",
                  ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
                  ".param sw_stat_mismatch=1\n.param sw_stat_global=0\n", 1)
    assert ".param sw_stat_mismatch=1" in t
    t = t.replace("* seed_id=None mismatch=0",
                  f"* draw_id={draw_id} mismatch=1 (agauss parse-time; "
                  f"draw_id is identifier, not reproducible RNG seed)")
    t = re.sub(r"write \S+\.raw", f"write {raw_path}", t)
    return t

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines()
              if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    return names, data.reshape(-1, nv + 1)[:, 1:]

def chop_extract(raw):
    """Identical D extraction to mission013 run013.chop_extract."""
    names, arr = parse_raw(raw); idx = {n: i for i, n in enumerate(names)}
    t = arr[:, 0]
    at = lambda node, ts: float(np.interp(ts, t, arr[:, idx[node]]))
    T = H_NS * 1e-9
    vs = [at("v(out)", n * T + 1140e-9) for n in range(12)]
    dx = [(x - 0.2 * math.copysign(1, x)) * 1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i] + dx[i + 1]) / 2 for i in range(0, 8, 2)]
    m = (t > 4 * T) & (t < 11 * T)
    return {"pair_avg_uV": [round(x, 2) for x in pair],
            "D_pair_mean_uV": round(sum(pair) / len(pair), 2),
            "idd_tran_mean_uA": round(float(-arr[m, idx["i(vdd)"]].mean() * 1e6), 2)}

def protocol(n_per_corner=30):
    """Pre-registered MC protocol. Primary worst corner first; secondary
    cold corner only after primary + nominal all-corner PASS."""
    def draws(corner):
        return [f"MC014-{corner.upper()}-{i:03d}" for i in range(n_per_corner)]
    return {
        "gate_uV": 500, "n_per_corner": n_per_corner,
        "primary_corner": WORST_CORNER,
        "primary_draw_ids": draws(WORST_CORNER),
        "secondary_corner": "ffm40",
        "secondary_draw_ids": draws("ffm40"),
        "planned_decks_primary": n_per_corner,
        "planned_decks_total_if_both_cold": 2 * n_per_corner,
        "deck_rule": "1 fresh ngspice process/draw (agauss parse-time); "
                     "sw_stat_mismatch=1, sw_stat_global=0 explicit; par=m audited",
        "seed_honesty": "draw IDs are pre-registered identifiers, not "
                        "reproducible RNG seeds (agauss/D-08); distribution "
                        "reproducible, individual draws not",
        "precondition": "nominal mismatch-off |D|<=350uV (500-150 margin) at "
                        "ALL 5 corners incl ss125 before any MC deck is spent",
        "acceptance": "per corner, no pooling: n>=30, 0 invalid, max|D|<=500, "
                      "|mean|+3sigma<=500; report mean/sigma/median/p5/p95/"
                      "min/max/mean CI95/sigma CI95/yield Wilson CI95",
        "stop_rules": ["precondition FAIL => 0 MC decks (current C13 state)",
                       "any draw abort => counted invalid, NOT_QUALIFIED, "
                       "no silent replacement; replacement needs new draw ID + note",
                       "no trimming/outlier removal; no pooling across corners",
                       "early futility: if first 10 draws max|D|>500, stop and "
                       "report NOT_QUALIFIED (saves decks, verdict unchanged)"],
        "unmodelled": ["SC integrator switches ideal ron20", "ideal caps/resistors",
                       "ideal bias sources", "ideal PWL drivers + fixed 1.6V rail"],
    }

def run_smoke():
    """2 tt27 mismatch draws: proves mismatch path executes + resamples
    per process + shift vs nominal 319uV. Smoke ONLY (n=2, no yield)."""
    base = (M013 / "decks" / CORNERS["tt27"][0]).read_text()
    ledger = []
    for i in range(SMOKE_CAP):
        draw_id = f"MC014-SMOKE-TT27-{i:03d}"
        name = f"smoke_tt27_mc_draw{i:02d}"
        deck = make_mc_deck(base, name, draw_id, HERE / "decks" / f"{name}.raw")
        (HERE / "decks" / f"{name}.spice").write_text(deck)
        t0 = time.time()
        r = subprocess.run([NGSPICE, "-b", str(HERE / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        wall = round(time.time() - t0, 1)
        (HERE / "logs" / f"{name}.log").write_text((r.stdout + r.stderr)[-8000:])
        ext = chop_extract(HERE / "decks" / f"{name}.raw") if r.returncode == 0 else {}
        ledger.append({"n": i + 1, "name": name, "draw_id": draw_id,
                       "corner": "tt27", "rc": r.returncode, "wall_s": wall,
                       "deck_sha256": hashlib.sha256(deck.encode()).hexdigest(),
                       **ext,
                       "shift_vs_nominal_uV": (round(ext["D_pair_mean_uV"] - 319.31, 2)
                                               if ext else None)})
        print(f"[smoke {i+1}/{SMOKE_CAP}] {name} rc={r.returncode} "
              f"D={ext.get('D_pair_mean_uV')} {wall}s", flush=True)
    (HERE / "ledger.json").write_text(json.dumps(
        {"cap": SMOKE_CAP, "used": len(ledger), "kind": "smoke_only_not_mc",
         "ledger": ledger}, indent=1))
    return ledger

if __name__ == "__main__":
    import sys
    if "--smoke" in sys.argv:
        print(json.dumps(run_smoke(), indent=1))
    elif "--run-mc" in sys.argv:
        # Ready-to-run path, hard-gated on precondition with CURRENT nominals.
        from mc_stats import precondition
        nominal = {k: v[4] for k, v in CORNERS.items()}
        allowed, detail = precondition(nominal)
        print(json.dumps({"mc_allowed": allowed, "precondition": detail}, indent=1))
        if not allowed:
            print("REFUSING large MC: nominal cold FAIL / ss125 missing. "
                  "Fix cold headroom first (013 next: swing x width <=6 decks).")
            sys.exit(2)
        print("Precondition met: implement draw loop via make_mc_deck + "
              "chop_extract + mc_stats.summarize per protocol.json")
    else:
        print(json.dumps(protocol(), indent=1))
