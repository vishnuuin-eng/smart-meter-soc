"""Mission047 part B: D-trim MC closure with corrected trim (lean deck plan).

Pre-registered before any 047 MC deck (2026-12-25):
- Candidate = Mission046 PSRR candidate verbatim (in14/L1.1, TG w6, branch w9,
  ccnd 2p+2k, Cnb1p, resistor combo_x4w1, Rnb diode-stack L2) EXCEPT trim
  reference PFET Xref_p m16->m11 (046 fix 1: LSB 51.5->74.8uV ss105 nominal).
  Applied to every new deck incl. OP decks that seed gen_ic.
- Reuse (labelled, deck-time): 046 nominal D0 ss/ff hot+cold and per-seed
  code0-hot MC ss/ff (results_trim_mc.json) and 046 m11 nominal LSB_hot
  ss/ff (results_trimscale.json). Justification: at code0 the trim DAC
  injects no unit current, D0 is m11-invariant -- nominal D0 identical
  m16 vs m11 in 046 (ss105 -1091.1, ff105 -1451.8 both) and replicated
  here for ss105. Trimmed decks (code!=0) are ALL new m11 decks.
- New nominal decks: tt code0 tt105/ttm40, code +/-16 at hot+cold for tt,
  code +/-16 cold for ss/ff  -> LSB_hot, LSB_cold, r=LSB_cold/LSB_hot per fam.
- Target rule centred047, frozen from NOMINAL only (no MC-seed fitting):
  T* solves nominal trimmed hot = -nominal trimmed cold with LSB(T):
  D_cold_trim_nom = D0_cold + (T*-D0_hot)*r  =>  T*=(-D0_cold+r*D0_hot)/(1+r).
  Rationale: 046 legacy target -(D0_cold-D0_hot)/2 ignores LSB_cold<LSB_hot;
  046 MC trimmed span ff 509uV << nominal code0 span 842uV, so legacy
  over-centres hot (mean -407, screen 542 FAIL). Legacy-rule outcome at m11
  is reported as labelled ESTIMATE (per-seed centred D + code-delta*LSB_nom),
  not measured decks.
- Code = clip(round((T*-D0_hot_seed)/LSB_hot_nominal),-31,31), cal at hot.
- MC mismatch (sw_stat_mismatch=1, global=0, as 046), seeds101-111,
  ss ss105->ssm40, ff ff105->ffm40, tt tt105->ttm40 (tt code0 MC new).
- Gate unchanged: screen |mean|+3sd<=500uV AND max|D|<=500uV per eval corner.
  Nominal is NEVER reported as MC. n=11 = screen, not yield.
- SAR sign-only check on code0 data vs linear model (labelled model):
  sar_search target T*-LSB/2, decisions + |sar-direct|.
Raw regenerable: delete trim/raw to shrink; rerun regenerates (cache on raw).
No zip/push (parent). Production HOLD."""
import pathlib, json, sys
B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M47 = B / "mission047"; M46DIR = B / "mission046_schematic"
sys.path.insert(0, str(M46DIR))
import run046 as M46
M46.M46 = M47
import sar_cal

FAMS = (("ss", "ss105", "ssm40"), ("ff", "ff105", "ffm40"), ("tt", "tt105", "ttm40"))
SEEDS = list(range(101, 112))
REF16 = "Xref_p pb_trim_p pb_trim_p vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16"

def patch_m11(name):
    p = M46.R.M / "decks" / f"{name}.spice"; t = p.read_text()
    assert REF16 in t, name
    p.write_text(t.replace(REF16, REF16.replace("m=16 par=16", "m=11 par=11")))

def deck(name, corner, code, seed=None):
    n = M46.d_deck_cc(name, corner, code, seed=seed); patch_m11(n); return n

def run_one_long(name):
    # R.run_one with 3600s timeout (900s default killed ff decks under
    # shared-CPU contention in first 047 attempt -- infrastructure, not DUT)
    import shutil, subprocess, time
    R = M46.R
    raw = R.M / "raw" / f"{name}.raw"; log = R.M / "logs" / f"{name}.log"
    if raw.exists() and raw.stat().st_size > 1000:
        return name, 0, "cached"
    if name.startswith("op_") and log.exists() and "xmp1" in log.read_text(errors="ignore"):
        return name, 0, "cached"
    t0 = time.time()
    try:
        ng = shutil.which("ngspice") or str(pathlib.Path.home() / "workspace/tools/ngspice/bin/ngspice")
        r = subprocess.run([ng, "-b", str(R.M / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=3600)
        log.write_text(r.stdout + r.stderr)
        return name, r.returncode, f"{time.time()-t0:.0f}s"
    except subprocess.TimeoutExpired:
        return name, -99, "TIMEOUT"

def run_decks8(names):
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(8) as e:
        out = list(e.map(run_one_long, names))
    print([(n, s) for n, _, s in out], flush=True)
    return [(n, rc) for n, rc, _ in out if rc != 0]
M46.run_trim_decks = run_decks8   # 8-parallel: shared-CPU fair share (047)

def main():
    M46.setup_trim(); R = M46.R
    bad = []
    ops = []
    for c in ("ss105", "ssm40", "ff105", "ffm40", "tt105", "ttm40"):
        n = R.op_deck(c); M46.apply_resistor_mods(R.M / "decks" / f"{n}.spice", c)
        patch_m11(n); ops.append(n)
    bad += M46.run_trim_decks(ops)
    # ---- new nominal decks ----
    nom_names = [deck("d47_nom_code0_ss105", "ss105", 0),   # m11 replicate sanity
                 deck("d47_nom_code0_tt105", "tt105", 0),
                 deck("d47_nom_code0_ttm40", "ttm40", 0)]
    for c in ("ssm40", "ffm40", "tt105", "ttm40"):
        nom_names += [deck(f"d47_nom_codep16_{c}", c, 16),
                      deck(f"d47_nom_codem16_{c}", c, -16)]
    bad += M46.run_trim_decks(nom_names)
    nom = {n: R.D_of(n) for n in nom_names}
    for n, v in nom.items():
        print("NOM", n, v["D_uv"], v["idd_mA"], flush=True)
    # ---- assemble cal table: 046 reuse + new ----
    mc46 = json.loads((M46DIR / "results_trim_mc.json").read_text())
    ts46 = json.loads((M46DIR / "results_trimscale.json").read_text())
    cal = {}
    d0_nom = {"ss": (mc46["nominal"]["d_cand_code0_ss105"]["D_uv"],
                     mc46["nominal"]["d_cand_code0_ssm40"]["D_uv"]),
              "ff": (mc46["nominal"]["d_cand_code0_ff105"]["D_uv"],
                     mc46["nominal"]["d_cand_code0_ffm40"]["D_uv"]),
              "tt": (nom["d47_nom_code0_tt105"]["D_uv"],
                     nom["d47_nom_code0_ttm40"]["D_uv"])}
    lsb_hot = {"ss": ts46["lsb_uV"]["ss"], "ff": ts46["lsb_uV"]["ff"],
               "tt": round((nom["d47_nom_codep16_tt105"]["D_uv"] -
                            nom["d47_nom_codem16_tt105"]["D_uv"]) / 32, 2)}
    for fam, hot, cold in FAMS:
        d0h, d0c = d0_nom[fam]
        lsb_c = round((nom[f"d47_nom_codep16_{cold}"]["D_uv"] -
                       nom[f"d47_nom_codem16_{cold}"]["D_uv"]) / 32, 2)
        r = lsb_c / lsb_hot[fam]
        cal[fam] = dict(D0_hot_uV=d0h, D0_cold_uV=d0c, span_uV=round(d0c - d0h, 1),
                        lsb_hot_uV=lsb_hot[fam], lsb_cold_uV=lsb_c,
                        r_lsb_cold_hot=round(r, 4),
                        target_legacy_uV=round(-(d0c - d0h) / 2, 1),
                        target_centred_uV=round((-d0c + r * d0h) / (1 + r), 1))
        print("NOMCAL", fam, cal[fam], flush=True)
    out = dict(bad=bad, nominal_new=nom, cal=cal, families={},
               gate="screen |mean|+3sd<=500uV and max|D|<=500uV per eval corner",
               reuse="046 nominal D0 + code0 MC ss/ff + m11 LSB_hot ss/ff (code0 m11-invariant, nominal-verified)",
               note="nominal != MC; n=11 screen not yield; target frozen from nominal; legacy = estimate")
    # ---- MC ----
    for fam, hot, cold in FAMS:
        lsb = cal[fam]["lsb_hot_uV"]; T = cal[fam]["target_centred_uV"]
        if fam in ("ss", "ff"):
            d0 = {row["seed"]: row["code0_hot"]
                  for row in mc46["families"][fam]["per_seed"]}
        else:
            names = [deck(f"d47_tt_code0_s{s}_tt105", "tt105", 0, seed=s) for s in SEEDS]
            bad += M46.run_trim_decks(names)
            d0 = {s: R.D_of(f"d47_tt_code0_s{s}_tt105")["D_uv"] for s in SEEDS}
        codes, clipped = {}, []
        for s in SEEDS:
            raw_code = round((T - d0[s]) / lsb)
            codes[s] = max(-31, min(31, raw_code))
            if raw_code != codes[s]:
                clipped.append(dict(seed=s, raw_code=raw_code, clipped_to=codes[s]))
        names2 = [deck(f"d47_{fam}_trim_s{s}_{c}", c, codes[s], seed=s)
                  for s in SEEDS for c in (hot, cold)]
        bad += M46.run_trim_decks(names2)
        dt = {(s, c): R.D_of(f"d47_{fam}_trim_s{s}_{c}") for s in SEEDS for c in (hot, cold)}
        # legacy-rule estimate (labelled): code_leg from same d0, D shifted by
        # code delta x nominal LSB at each eval corner
        Tleg = cal[fam]["target_legacy_uV"]; leg = {}
        for s in SEEDS:
            cleg = max(-31, min(31, round((Tleg - d0[s]) / lsb)))
            leg[s] = dict(code=cleg,
                          D_hot_est=round(dt[s, hot]["D_uv"] + (cleg - codes[s]) * lsb, 1),
                          D_cold_est=round(dt[s, cold]["D_uv"] +
                                           (cleg - codes[s]) * cal[fam]["lsb_cold_uV"], 1))
        sar = []
        for s in SEEDS:
            sc, dec = sar_cal.sar_code_model(d0[s], lsb, T - lsb / 2)
            sar.append(dict(seed=s, sar_code=sc, direct_code=codes[s],
                            decisions=len(dec), agree_within1=bool(abs(sc - codes[s]) <= 1)))
        fam_out = dict(cal_corner=hot, eval_corners=[hot, cold], target_uV=T,
                       code_range=[min(codes.values()), max(codes.values())],
                       clipped=clipped,
                       headroom_codes=31 - max(abs(v) for v in codes.values()),
                       code0_hot_stats=R.stats([d0[s] for s in SEEDS]),
                       trim_hot=R.stats([dt[s, hot]["D_uv"] for s in SEEDS]),
                       trim_cold=R.stats([dt[s, cold]["D_uv"] for s in SEEDS]),
                       legacy_estimate=dict(target_uV=Tleg,
                           codes=[leg[s]["code"] for s in SEEDS],
                           trim_hot_est=R.stats([leg[s]["D_hot_est"] for s in SEEDS]),
                           trim_cold_est=R.stats([leg[s]["D_cold_est"] for s in SEEDS])),
                       sar_model_check=sar,
                       per_seed=[dict(seed=s, code=codes[s], code0_hot=d0[s],
                                      trim_hot=dt[s, hot]["D_uv"],
                                      trim_cold=dt[s, cold]["D_uv"],
                                      idd_hot_mA=dt[s, hot]["idd_mA"],
                                      nd_max_hot=max(dt[s, hot]["nd1a_max_V"], dt[s, hot]["nd2a_max_V"]),
                                      nd_min_hot=min(dt[s, hot]["nd1a_min_V"], dt[s, hot]["nd2a_min_V"]))
                                 for s in SEEDS])
        out["families"][fam] = fam_out
        print("MC", fam, "T*", T, "codes", [codes[s] for s in SEEDS], "clip", clipped,
              "hot", (fam_out["trim_hot"]["mean"], fam_out["trim_hot"]["sd"],
                      fam_out["trim_hot"]["screen"], fam_out["trim_hot"]["maxabs"],
                      fam_out["trim_hot"]["gate_pass"]),
              "cold", (fam_out["trim_cold"]["mean"], fam_out["trim_cold"]["sd"],
                       fam_out["trim_cold"]["screen"], fam_out["trim_cold"]["maxabs"],
                       fam_out["trim_cold"]["gate_pass"]),
              "legacy_est_screen", (fam_out["legacy_estimate"]["trim_hot_est"]["screen"],
                                    fam_out["legacy_estimate"]["trim_cold_est"]["screen"]),
              flush=True)
    out["bad"] = bad
    (M47 / "results_dtrim_mc.json").write_text(json.dumps(out, indent=1, allow_nan=False))
    print("saved results_dtrim_mc.json bad=", bad, flush=True)
    return out

if __name__ == "__main__":
    main(); print("DONE047")
