"""Representative circuit: NMOS simple current mirror.

GENERIC Level-1 model, NOT a GF180MCU (or any foundry) PDK model. Numbers
demonstrate the AEIC loop mechanics only; they are not silicon predictions.
lambda_eff = LAMBDA0 * (1um/L) is an explicit analytic assumption injected
into the model card per sizing, labelled [P] provisional.
"""
from __future__ import annotations
import math, re, shutil, subprocess
from pathlib import Path

PARAMS = {"kp_uA_V2": 200.0, "vth_V": 0.5, "lambda0_per_V_at_L1um": 0.05,
          "avth_mV_um": 15.0, "model": "generic ngspice Level-1, NOT a PDK model [P]"}
REQ = {"iref_uA": 100.0, "iout_uA": 100.0, "iout_tol_pct_train": 2.0,
       "iout_tol_pct_holdout": 2.5, "vout_V": 1.65, "rout_min_kohm": 500.0,
       "vov_max_V": 0.30, "vdd_V": 3.3}


def lambda_eff(L_um):
    return PARAMS["lambda0_per_V_at_L1um"] / L_um


def analytic(W_um, L_um, dvth_mV=0.0, kp_scale=1.0, lambda_scale=1.0):
    """Square-law prediction [E]. Ref diode-connected at Iref; out at Vout."""
    kp = PARAMS["kp_uA_V2"] * kp_scale
    lam = lambda_eff(L_um) * lambda_scale
    wl = W_um / L_um
    # Iref = 0.5*kp*wl*Vov^2*(1+lam*Vds_ref), Vds_ref=Vth+Vov -> solve approx
    # neglecting lam in ref first, then one fixed-point iteration.
    vov = math.sqrt(2 * REQ["iref_uA"] / (kp * wl))
    for _ in range(5):
        vov = math.sqrt(2 * REQ["iref_uA"] / (kp * wl * (1 + lam * (PARAMS["vth_V"] + vov))))
    vov_out = vov - dvth_mV / 1000.0
    iout = 0.5 * kp * wl * vov_out ** 2 * (1 + lam * REQ["vout_V"])
    rout_kohm = 1.0 / (lam * iout * 1e-6) / 1000.0
    return {"W_um": W_um, "L_um": L_um, "wl": round(wl, 4), "vov_V": round(vov, 5),
            "iout_uA": round(iout, 3), "iout_err_pct": round(100 * (iout / REQ["iout_uA"] - 1), 3),
            "rout_kohm": round(rout_kohm, 1), "area_um2": round(W_um * L_um, 2),
            "lambda_eff": round(lam, 5), "label": "[E] analytic square-law, generic model [P]"}


def mismatch_dvth_mV(W_um, L_um):
    """Pelgrom-style 1-sigma-ish deterministic offset used as holdout stress [P]."""
    return PARAMS["avth_mV_um"] / math.sqrt(W_um * L_um)


def check(metrics, tol_pct):
    fails = []
    if abs(metrics["iout_err_pct"]) > tol_pct:
        fails.append(f"iout_err {metrics['iout_err_pct']}% > {tol_pct}%")
    if metrics["rout_kohm"] < REQ["rout_min_kohm"]:
        fails.append(f"rout {metrics['rout_kohm']}kohm < {REQ['rout_min_kohm']}kohm")
    if metrics["vov_V"] > REQ["vov_max_V"]:
        fails.append(f"vov {metrics['vov_V']}V > {REQ['vov_max_V']}V (headroom)")
    return fails


def holdout_cases(W_um, L_um):
    """Holdout: never used by optimizer cost/constraint search on train set.
    Mismatch + lambda/kp corners. kp cancels in ratio (matched pair) - kept
    to prove that; mismatch and lambda do not cancel."""
    dv = mismatch_dvth_mV(W_um, L_um)
    cases = {
        "mismatch_plus": analytic(W_um, L_um, dvth_mV=+dv),
        "mismatch_minus": analytic(W_um, L_um, dvth_mV=-dv),
        "lambda_plus20": analytic(W_um, L_um, lambda_scale=1.2),
        "kp_minus10_matched": analytic(W_um, L_um, kp_scale=0.9),
        "mismatch_plus_lambda_plus20": analytic(W_um, L_um, dvth_mV=+dv, lambda_scale=1.2),
    }
    return {k: {**v, "fails": check(v, REQ["iout_tol_pct_holdout"])} for k, v in cases.items()}


def deck(W_um, L_um, tag):
    lam = lambda_eff(L_um)
    return f"""* AEIC loop demo NMOS current mirror {tag} - GENERIC Level-1, NOT PDK
.model nch nmos level=1 vto={PARAMS['vth_V']} kp={PARAMS['kp_uA_V2']}u lambda={lam:.6f} gamma=0
Vdd vdd 0 {REQ['vdd_V']}
Iref vdd ref {REQ['iref_uA']}u
M1 ref ref 0 0 nch W={W_um}u L={L_um}u
M2 out ref 0 0 nch W={W_um}u L={L_um}u
Vout out 0 {REQ['vout_V']}
.dc Vout 0.3 3.0 0.05
.control
run
print i(Vout)
.endc
.end
"""


def run_ngspice(W_um, L_um, outdir, tag):
    """Returns (metrics, status). NOT_RUN honestly if ngspice absent."""
    exe = shutil.which("ngspice")
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    deck_path = outdir / f"mirror_{tag}.spice"
    deck_path.write_text(deck(W_um, L_um, tag))
    if not exe:
        return None, "NOT_RUN_NO_NGSPICE"
    log_path = outdir / f"mirror_{tag}.log"
    r = subprocess.run([exe, "-b", str(deck_path)], capture_output=True, text=True, timeout=60)
    log_path.write_text(r.stdout + r.stderr)
    # parse DC sweep table rows: index  vout  i(vout)
    rows = []
    for line in (r.stdout + r.stderr).splitlines():
        m = re.match(r"\s*\d+\s+([0-9.eE+-]+)\s+(-?[0-9.eE+-]+)\s*$", line)
        if m:
            rows.append((float(m.group(1)), float(m.group(2))))
    if len(rows) < 10:
        return {"rows": rows, "returncode": r.returncode}, "FAIL_PARSE_OR_SIM"
    def i_at(v):
        return min(rows, key=lambda x: abs(x[0] - v))[1]
    iout_uA = -i_at(REQ["vout_V"]) * 1e6  # Vout source current sign: into + terminal
    di = (-i_at(1.8) + i_at(1.5))  # A over 0.3 V
    rout_kohm = (0.3 / di / 1000.0) if di > 0 else float("inf")
    return {"iout_uA": round(iout_uA, 3),
            "iout_err_pct": round(100 * (iout_uA / REQ["iout_uA"] - 1), 3),
            "rout_kohm": round(rout_kohm, 1), "n_sweep_points": len(rows),
            "deck": deck_path.name, "log": log_path.name,
            "label": "[M] ngspice-42 generic Level-1 model [P], not PDK/silicon"}, "RAN"


def characterize_lut(outdir):
    """gm/ID-style LUT from analytic device equation sampled + ngspice spot
    check is in loop; here analytic table with explicit valid range."""
    pts = []
    for vgs in [0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.9, 1.0]:
        vov = vgs - PARAMS["vth_V"]
        id_per_wl_uA = 0.5 * PARAMS["kp_uA_V2"] * vov ** 2
        gm_id = 2.0 / vov
        pts.append({"vgs_V": vgs, "vov_V": round(vov, 3),
                    "id_per_wl_uA": round(id_per_wl_uA, 3), "gm_id_per_V": round(gm_id, 3)})
    return {"points": pts, "valid_vgs_V": [pts[0]["vgs_V"], pts[-1]["vgs_V"]],
            "label": "[E] analytic square-law LUT, generic model [P]"}


def lut_lookup(lut, vgs):
    pts = lut["points"]
    if vgs < pts[0]["vgs_V"] or vgs > pts[-1]["vgs_V"]:
        return {"verdict": "ABSTAIN", "reason": "Vgs outside LUT range [U]; no extrapolation"}
    for a, b in zip(pts, pts[1:]):
        if a["vgs_V"] <= vgs <= b["vgs_V"]:
            t = (vgs - a["vgs_V"]) / (b["vgs_V"] - a["vgs_V"])
            return {"verdict": "INFO", "gm_id_per_V": round(a["gm_id_per_V"] + t * (b["gm_id_per_V"] - a["gm_id_per_V"]), 4),
                    "label": "[E] interpolated LUT"}
    return {"verdict": "INFO", "gm_id_per_V": pts[-1]["gm_id_per_V"], "label": "[E] LUT endpoint"}


def layout_geometry(W_um, L_um):
    """Toy geometry: two matched devices, common-centroid-ish ABBA fingers.
    Toy spacing check only - this is NOT DRC, and no LVS/PEX exists here."""
    fingers_per_dev = 4
    fw = W_um / fingers_per_dev
    pitch = L_um + 1.0  # poly pitch incl. toy spacing 1.0um
    rects, x = [], 0.0
    order = ["M1", "M2", "M2", "M1", "M1", "M2", "M2", "M1"]  # ABBA ABBA
    for i, dev in enumerate(order):
        rects.append({"device": dev, "layer": "poly", "x_um": round(x, 3), "y_um": 0.0,
                      "w_um": L_um, "h_um": round(fw, 3)})
        rects.append({"device": dev, "layer": "active", "x_um": round(x - 0.3, 3), "y_um": -0.3,
                      "w_um": round(L_um + 0.6, 3), "h_um": round(fw + 0.6, 3)})
        x += pitch
    width, height = x - 1.0 + L_um, fw + 0.6
    toy_spacing_ok = pitch - L_um >= 0.5
    return {"pattern": "ABBA common-centroid fingers (toy geometry)",
            "fingers_per_device": fingers_per_dev, "finger_w_um": round(fw, 3),
            "bbox_um": [round(width, 3), round(height, 3)],
            "bbox_area_um2": round(width * height, 2),
            "device_area_um2": round(2 * W_um * L_um, 2),
            "rectangles": rects,
            "toy_spacing_check": "PASS" if toy_spacing_ok else "FAIL",
            "drc_status": "NOT_RUN_NO_PDK_DECK",
            "lvs_status": "NOT_RUN_NO_PDK_DECK",
            "pex_status": "NOT_RUN_NO_PDK_DECK",
            "label": "[E] generated geometry; toy check is not DRC/LVS/PEX"}
