#!/usr/bin/env python3
"""MISSION016 MC execution stage: clamp+offset50 candidate.

Stage 0: 2 nominal hot decks ff125/ss125 (clamp2w10, branch offset +50ns).
Gate: both |D|<=350uV AND fold excursion<=2.1V (provisional) AND every
measured a/g/b terminal pair <3.3V (3.3V device class; abs-max UNKNOWN).
Stage 1 (only if gate passes): ff-40 mismatch MC n=30, draws
MC016-FFM40-000..029, transform per mc_aeic_area/protocol.json:
.param sw_stat_mismatch=1 + sw_stat_global=0 inserted after design include
(par=m already on every MOS line, audited), 1 fresh ngspice process/draw,
never rerun a draw ID to resample (agauss parse-time; IDs are identifiers,
not seeds). Early futility after first 10 attempted draws.
Hard cap 32 decks total incl invalid (2 nominal + 30 MC); no replacements
fit inside cap. Extraction identical to mission016/chopper run016
(pair-mean D, fold plateau pre-input min, excursion max, ripple, power,
terminal stress) plus clamp + input-TG a/g/b stress.
Writes only under mission016/mc/. Raw files deleted after extraction.
No push, no zip.
"""
import hashlib, json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent          # mission016/mc
REC = HERE.parents[1]                                   # recovery/
sys.path.insert(0, str(HERE.parent / "chopper" / "scripts"))
import run016 as R16                                     # extraction + deck gen helpers

CAP = 32
LEDGER = HERE / "ledger.json"
RESULTS = HERE / "results.json"
NGSPICE = "/home/hatch/workspace/tools/ngspice/bin/ngspice"
SPEC = dict(R16.CAND, br_ctr_offset_ns=50,
            mitigation=dict(kind="diode_stack", n=2, w=10, l=0.5))
NOMINAL_FFM40_D_UV = 275.45   # mission016/chopper clamp2w10_off50_ffm40 [M]
EXCURSION_LIMIT_V = 2.1       # provisional, per task (rating abs-max UNKNOWN)
FOLD_MIN_V = 0.30

# extra a/g/b triples beyond run016.DEVICES (body terminals excluded, same
# convention as run016: gate-to-body = rail swing by construction)
EXTRA_DEVICES = {
    "clamp_a0": ("v(xota.nd1a)", "v(xota.nd1a)", "v(xota.cla0)"),
    "clamp_a1": ("v(xota.cla0)", "v(xota.cla0)", "0"),
    "clamp_b0": ("v(xota.nd2a)", "v(xota.nd2a)", "v(xota.clb0)"),
    "clamp_b1": ("v(xota.clb0)", "v(xota.clb0)", "0"),
    "swi1n_in": ("vcm", "v(chop)", "v(xota.g1)"),
    "swi1p_in": ("vcm", "v(chop_b)", "v(xota.g1)"),
    "swi2n_in": ("v(n1)", "v(chop_b)", "v(xota.g1)"),
    "swi2p_in": ("v(n1)", "v(chop)", "v(xota.g1)"),
    "swi3n_in": ("v(n1)", "v(chop)", "v(xota.g2)"),
    "swi3p_in": ("v(n1)", "v(chop_b)", "v(xota.g2)"),
    "swi4n_in": ("vcm", "v(chop_b)", "v(xota.g2)"),
    "swi4p_in": ("vcm", "v(chop)", "v(xota.g2)"),
}

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []

def results_load():
    if RESULTS.exists():
        d = json.loads(RESULTS.read_text())
        return d.get("runs", []) if isinstance(d, dict) else d
    return []

def save_runs(runs, summary=None):
    out = {"mission": "MISSION016 MC execution stage (clamp+offset50)",
           "cap_decks": CAP, "runs": runs}
    if summary is not None:
        out["summary"] = summary
    RESULTS.write_text(json.dumps(out, indent=1))

def build_deck(name, corner_key, mismatch):
    """Adapted from run016.chop_run deck construction (identical candidate)."""
    corner, temp, vdd = R16.CORNERS[corner_key]
    spec = SPEC
    body = R16.BASE.replace("chop_tt27_inI2dnb21k", name)
    body = re.sub(r"(\.lib \S+) typical", rf"\1 {corner}", body)
    body = re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body = re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    body = body.replace("Rnb nb_cascn nx 21k", f"Rnb nb_cascn nx {spec['rnb_k']:g}k", 1)
    for old, new in [
        ("Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=12 par=12",
         f"Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m={spec['mpc_m']:g} par={spec['mpc_m']:g}"),
        ("Xmpc2 out na no no pfet_03v3 w=10u l=4u m=12 par=12",
         f"Xmpc2 out na no no pfet_03v3 w=10u l=4u m={spec['mpc_m']:g} par={spec['mpc_m']:g}"),
        ("Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",
         f"Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m={spec['mpref_m']:g} par={spec['mpref_m']:g}"),
        ("Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",
         f"Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m={spec['mpref_m']:g} par={spec['mpref_m']:g}")]:
        assert old in body, old
        body = body.replace(old, new, 1)
    body = body.replace(
        ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
        ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b")
    for line in re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n", body):
        body = body.replace(line, "", 1)
    body = body.replace(".ends ota_chop", R16.switch_net(spec) + ".ends ota_chop", 1)
    body = body.replace(
        "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop",
        "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b chbr chbr_b ota_chop")
    ilo, ihi = spec.get("in_swing", (0, vdd)); blo, bhi = spec["br_swing"]
    ip, ipb = R16.pwl_pair(ilo, ihi, spec["in_edge_ns"], spec["in_gap_ns"])
    bp, bpb = R16.pwl_pair(blo, bhi, 2, spec["gap_ns"],
                           ctr_ns=R16.CTR_NS + spec.get("br_ctr_offset_ns", 0))
    body = re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$", f"Vchop chop 0 {ip}", body)
    body = re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",
                  f"Vchopb chop_b 0 {ipb}\nVchbr chbr 0 {bp}\nVchbrb chbr_b 0 {bpb}", body)
    body = re.sub(r"(?m)^write \S+ .*$",
        f"write {HERE}/decks/{name}.raw i(vdd) v(out) v(n1) v(nb_cascn) "
        "v(xota.nd1a) v(xota.nd2a) v(xota.nd1c) v(xota.nd2c) v(xota.g1) v(xota.g2) "
        "v(xota.nt) v(xota.na) v(xota.no) v(xota.nb) v(pb_fold_in) v(pb_tail_in) "
        "v(chop) v(chop_b) v(chbr) v(chbr_b) v(xota.cla0) v(xota.clb0)", body)
    if mismatch:
        inc = ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
        assert inc in body
        body = body.replace(inc, inc + ".param sw_stat_mismatch=1\n"
                                        ".param sw_stat_global=0\n", 1)
    return body

def audit_deck(body):
    mos = [l for l in body.splitlines() if re.match(r"X\w+ .*fet_03v3", l)]
    bad = [l for l in mos
           if not (m := re.search(r"\bm=([\d.]+) par=([\d.]+)", l)) or m.group(1) != m.group(2)]
    return dict(mos_lines=len(mos), par_ne_m_lines=bad,
                sha256=hashlib.sha256(body.encode()).hexdigest())

def extra_stress(raw, vdd):
    names, arr = R16.parse_raw(raw); idx = {n: i for i, n in enumerate(names)}
    t = arr[:, 0]; T = R16.H_NS * 1e-9
    m = (t > 4 * T) & (t < 11 * T)
    def node(n):
        if n == "0": return np.zeros(int(m.sum()))
        if n == "vcm": return np.full(int(m.sum()), 1.65)
        return arr[m, idx[n]]
    out = {}
    for dev, (a, g, b) in EXTRA_DEVICES.items():
        va, vg, vb = node(a), node(g), node(b)
        out[dev] = dict(max_abs_Vg_a=round(float(np.abs(vg - va).max()), 3),
                        max_abs_Vg_b=round(float(np.abs(vg - vb).max()), 3),
                        max_abs_Va_b=round(float(np.abs(va - vb).max()), 3))
    return out

def run_one(name, corner_key, kind, mismatch, draw_id=None):
    """Run one deck, counted in ledger before/after; never rerun a name."""
    led = ledger_load()
    assert all(e["name"] != name for e in led), f"{name} already in ledger, refusing rerun"
    assert len(led) < CAP, f"CAP {CAP} reached, refusing {name}"
    corner, temp, vdd = R16.CORNERS[corner_key]
    body = build_deck(name, corner_key, mismatch)
    audit = audit_deck(body)
    assert not audit["par_ne_m_lines"], audit
    (HERE / "decks" / f"{name}.spice").write_text(body)
    t0 = time.time()
    try:
        r = subprocess.run([NGSPICE, "-b", str(HERE / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time() - t0
    led = ledger_load()
    led.append(dict(n=len(led) + 1, name=name, kind=kind, draw_id=draw_id,
                    corner=corner_key, mismatch=mismatch, rc=rc,
                    wall_s=round(wall, 1), deck_sha256=audit["sha256"]))
    LEDGER.write_text(json.dumps(led, indent=1))
    (HERE / "logs" / f"{name}.log").write_text(out[-8000:])
    res = dict(name=name, draw_id=draw_id, kind=kind, corner=corner_key,
               lib=corner, temp_C=temp, vdd_V=vdd, mismatch=mismatch, rc=rc,
               deck_audit=audit)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k: float(v) for k, v in mm}
    if "i(vdd)" in res["op"]:
        res["power_op_mW"] = round(-res["op"]["i(vdd)"] * vdd * 1e3, 4)
    raw = HERE / "decks" / f"{name}.raw"
    try:
        res.update(R16.chop_extract(raw, SPEC["br_ctr_offset_ns"], vdd))
        res["terminal_stress_extra_V"] = extra_stress(raw, vdd)
        allstress = {**res["terminal_stress_V"], **res["terminal_stress_extra_V"]}
        res["all_device_incl_clamp_input_max_abs_Vg_term_V"] = max(
            max(s["max_abs_Vg_a"], s["max_abs_Vg_b"]) for s in allstress.values())
        res["all_device_incl_clamp_input_max_abs_Va_b_V"] = max(
            s["max_abs_Va_b"] for s in allstress.values())
        res["fold_plateau_min_V"] = res["fold_preinput_V"][0]
        if "idd_tran_mean_uA" in res:
            res["power_tran_mW"] = round(res["idd_tran_mean_uA"] * vdd / 1000, 4)
        res["valid"] = bool(rc == 0 and math.isfinite(res["D_pair_mean_uv"]))
    except Exception as e:
        res["parse_error"] = repr(e); res["valid"] = False
    if raw.exists():
        raw.unlink()
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s "
          f"D={res.get('D_pair_mean_uv')} exc={res.get('fold_excursion_max_V')} "
          f"foldmin={res.get('fold_plateau_min_V')} "
          f"Vgterm={res.get('all_device_incl_clamp_input_max_abs_Vg_term_V')} "
          f"Vab={res.get('all_device_incl_clamp_input_max_abs_Va_b_V')} "
          f"rip={res.get('ripple_pk_mv')} P={res.get('power_tran_mW')}", flush=True)
    return res

def stats(vals):
    a = np.array(vals, dtype=float); n = len(a)
    mean = float(a.mean()); sigma = float(a.std(ddof=1)) if n > 1 else 0.0
    # t / chi2 factors: scipy if present, else n=30 protocol constants
    try:
        from scipy import stats as st
        tcrit = float(st.t.ppf(0.975, n - 1))
        sig_lo = sigma * math.sqrt((n - 1) / float(st.chi2.ppf(0.975, n - 1)))
        sig_hi = sigma * math.sqrt((n - 1) / float(st.chi2.ppf(0.025, n - 1)))
    except Exception:
        tcrit = 2.045 if n == 30 else float("nan")
        sig_lo, sig_hi = 0.796 * sigma, 1.344 * sigma
    k = int(np.sum(np.abs(a) <= 500)); z = 1.96; ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return dict(
        n=n, mean_uV=round(mean, 2), sigma_uV=round(sigma, 2),
        median_uV=round(float(np.median(a)), 2),
        p5_uV=round(float(np.percentile(a, 5)), 2),
        p95_uV=round(float(np.percentile(a, 95)), 2),
        min_uV=round(float(a.min()), 2), max_uV=round(float(a.max()), 2),
        max_abs_D_uV=round(float(np.abs(a).max()), 2),
        abs_mean_plus_3sigma_uV=round(abs(mean) + 3 * sigma, 2),
        mean_pm_3sigma_uV=[round(mean - 3 * sigma, 2), round(mean + 3 * sigma, 2)],
        mean_CI95_halfwidth_uV=round(tcrit * sigma / math.sqrt(n), 2),
        sigma_CI95_uV=[round(sig_lo, 2), round(sig_hi, 2)],
        abs_mean_plus_3sigma_CIupper_uV=round(abs(mean) + 3 * sig_hi, 2),
        yield_absD_le_500=f"{k}/{n}",
        yield_Wilson_CI95=[round(max(0.0, cen - half), 3), round(min(1.0, cen + half), 3)],
        shift_mean_vs_nominal_ffm40_uV=round(mean - NOMINAL_FFM40_D_UV, 2))

def main():
    runs = results_load()
    done = {r["name"]: r for r in runs}
    # ---- stage 0: nominal hot corners ----
    for corner in ("ff125", "ss125"):
        name = f"clamp2w10_off50_{corner}_nom"
        if name not in done:
            runs.append(run_one(name, corner, "nominal_hot", mismatch=False))
            save_runs(runs); done = {r["name"]: r for r in runs}
    nom = [done[f"clamp2w10_off50_{c}_nom"] for c in ("ff125", "ss125")]
    gate = {}
    for r in nom:
        gate[r["corner"]] = dict(
            valid=r["valid"], D_uV=r.get("D_pair_mean_uv"),
            absD_le_350=bool(r["valid"] and abs(r["D_pair_mean_uv"]) <= 350),
            excursion_V=r.get("fold_excursion_max_V"),
            excursion_le_2p1_provisional=bool(
                r["valid"] and r["fold_excursion_max_V"] <= EXCURSION_LIMIT_V),
            max_Vg_term_V=r.get("all_device_incl_clamp_input_max_abs_Vg_term_V"),
            max_Va_b_V=r.get("all_device_incl_clamp_input_max_abs_Va_b_V"),
            terminals_lt_3p3=bool(r["valid"] and
                r["all_device_incl_clamp_input_max_abs_Vg_term_V"] < 3.3 and
                r["all_device_incl_clamp_input_max_abs_Va_b_V"] < 3.3))
    gate_pass = all(g["absD_le_350"] and g["excursion_le_2p1_provisional"]
                    and g["terminals_lt_3p3"] for g in gate.values())
    summary = dict(nominal_hot_gate=gate, nominal_hot_gate_pass=gate_pass,
                   excursion_limit_V_provisional=EXCURSION_LIMIT_V,
                   mc_run=False, decks_used=len(ledger_load()), cap=CAP)
    if not gate_pass:
        summary["verdict"] = "NOMINAL_HOT_FAIL_MC_NOT_RUN"
        save_runs(runs, summary); print(json.dumps(summary, indent=1)); return
    # ---- stage 1: ff-40 mismatch MC n=30 ----
    summary["mc_run"] = True
    futility = None
    for i in range(30):
        name = f"mc016_ffm40_draw{i:03d}"
        if name not in done:
            runs.append(run_one(name, "ffm40", "mc_stage1_ffm40", mismatch=True,
                                draw_id=f"MC016-FFM40-{i:03d}"))
            save_runs(runs, summary); done = {r["name"]: r for r in runs}
        if i == 9:  # early futility on first 10 attempted
            first = [done[f"mc016_ffm40_draw{j:03d}"] for j in range(10)]
            valid = [r for r in first if r["valid"]]
            ds = [r["D_pair_mean_uv"] for r in valid]
            s10 = stats(ds) if len(ds) > 1 else None
            checks = dict(
                invalid_first10=10 - len(valid),
                max_abs_D_first10_uV=max((abs(d) for d in ds), default=None),
                mean10_uV=s10["mean_uV"] if s10 else None,
                sigma10_uV=s10["sigma_uV"] if s10 else None,
                excursion_max_first10_V=max((r["fold_excursion_max_V"] for r in valid), default=None),
                fold_min_first10_V=min((r["fold_plateau_min_V"] for r in valid), default=None))
            reasons = []
            if checks["invalid_first10"] > 3: reasons.append(">3 invalid in first 10")
            if ds and checks["max_abs_D_first10_uV"] > 500: reasons.append("first10 max|D|>500uV")
            if valid and checks["excursion_max_first10_V"] > EXCURSION_LIMIT_V:
                reasons.append("first10 excursion>2.1V provisional")
            if valid and checks["fold_min_first10_V"] < FOLD_MIN_V:
                reasons.append("first10 fold<0.30V")
            if s10 and s10["sigma_uV"] > 139.2: reasons.append("sigma10>139.2uV")
            if s10 and abs(s10["mean_uV"]) > 350: reasons.append("|mean10|>350uV")
            futility = dict(checks=checks, stop=bool(reasons), reasons=reasons)
            summary["early_futility_first10"] = futility
            save_runs(runs, summary)
            print("FUTILITY", json.dumps(futility), flush=True)
            if reasons:
                break
    mc = [r for r in runs if r["kind"] == "mc_stage1_ffm40"]
    valid = [r for r in mc if r["valid"]]
    ds = [r["D_pair_mean_uv"] for r in valid]
    exc = [r["fold_excursion_max_V"] for r in valid]
    fold = [r["fold_plateau_min_V"] for r in valid]
    st = stats(ds) if len(ds) > 1 else None
    accept = dict(
        n_attempted=len(mc), n_valid=len(valid), n_invalid=len(mc) - len(valid),
        max_abs_D_le_500=bool(ds and max(abs(d) for d in ds) <= 500),
        abs_mean_plus_3sigma_le_500=bool(st and st["abs_mean_plus_3sigma_uV"] <= 500),
        fold_min_ge_0p30_all=bool(fold and min(fold) >= FOLD_MIN_V),
        excursion_le_2p1_provisional_all=bool(exc and max(exc) <= EXCURSION_LIMIT_V))
    qualified = bool(len(valid) >= 30 and all(
        accept[k] for k in ("max_abs_D_le_500", "abs_mean_plus_3sigma_le_500",
                            "fold_min_ge_0p30_all", "excursion_le_2p1_provisional_all")))
    summary.update(
        mc_corner="ffm40 (ff, -40C, Vdd 3.6V), mismatch-only",
        mc_stats_D=st,
        mc_excursion_V=dict(max=round(max(exc), 4) if exc else None,
                            p95=round(float(np.percentile(exc, 95)), 4) if exc else None,
                            min=round(min(exc), 4) if exc else None),
        mc_fold_plateau_min_V=dict(min=round(min(fold), 4) if fold else None,
                                   max=round(max(fold), 4) if fold else None),
        mc_power_tran_mW=dict(
            min=min((r["power_tran_mW"] for r in valid), default=None),
            max=max((r["power_tran_mW"] for r in valid), default=None)),
        mc_ripple_pk_mV_max=max((r["ripple_pk_mv"] for r in valid), default=None),
        acceptance=accept,
        verdict=("MC_STAGE1_FFM40_PASS_PROVISIONAL_EXCURSION" if qualified
                 else "MC_STAGE1_FFM40_NOT_QUALIFIED"),
        decks_used=len(ledger_load()))
    save_runs(runs, summary)
    print(json.dumps(summary, indent=1))

if __name__ == "__main__":
    main()
