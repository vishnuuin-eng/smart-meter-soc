#!/usr/bin/env python3
"""Pinned evaluator for CP008 GF180 gm/ID LUT (smart-meter-side evidence,
NOT AEIC G0 qualification). Evaluator identity is load-bearing:
separable PCHIP (scipy PchipInterpolator, extrapolate=False), axis order
Vgs_or -> log10(L) -> Vds_or; log10 transform for id_per_w, gm_id, gds_id,
cgg_per_w; linear for vth_or, vdsat_or, gmbs_id. No extrapolation:
out-of-domain requests ABSTAIN with a typed reason, never a number.
Domain: nfet/pfet_03v3, typical/ss/ff, L 0.5-8um, Vds_or 0.2-3.3V,
Vgs_or 0.30-2.00V, Vsb=0, T=27C, W 2-1000um total effective width (width scaling holdout-validated;
fingered m/par=m, finger <=10um; single-finger large W has no valid model bin).
Noise/mismatch/cap-mismatch quantities are NOT in this LUT: abstain."""
import csv, os, math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq
import scipy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVALUATOR_ID = (f"separable-pchip-vgs>log10L>vds/scipy-{scipy.__version__}"
                "/log10[id_per_w,gm_id,gds_id,cgg_per_w]")
DEVICES = ("nfet_03v3", "pfet_03v3"); CORNERS = ("typical", "ss", "ff")
LS = np.array([0.5, 0.7, 1.0, 1.4, 2.0, 2.8, 4.0, 5.6, 8.0])
VDS = np.array([0.2, 0.3, 0.4, 0.55, 0.7, 1.0, 1.3, 1.65, 2.0, 2.5, 3.3])
LOGQ = ("id_per_w_a_um", "gm_id_per_v", "gds_id_per_v", "cgg_per_w_f_um")
LINQ = ("vth_or_v", "vdsat_or_v", "gmbs_id_per_v")
QUANTITIES = LOGQ + LINQ
W_RANGE_UM = (2.0, 1000.0)

def _abstain(reason, **kw):
    return dict(status="abstain", reason=reason, evaluator=EVALUATOR_ID, **kw)

class Gf180GmIdLut:
    def __init__(self, csv_path=f"{ROOT}/data/lut_raw.csv"):
        raw = {}
        with open(csv_path) as f:
            for r in csv.DictReader(f):
                raw.setdefault((r["device"], r["corner"]), []).append(r)
        self.tables = {}
        for key, rows in raw.items():
            vgs = sorted({float(r["vgs_or_v"]) for r in rows})
            self.vgs = np.array(vgs)
            tab = {q: np.zeros((len(LS), len(VDS), len(vgs))) for q in QUANTITIES}
            for r in rows:
                i = int(np.where(LS == float(r["l_um"]))[0][0])
                j = int(np.where(VDS == float(r["vds_or_v"]))[0][0])
                k = vgs.index(float(r["vgs_or_v"]))
                id_a = abs(float(r["id"])); w = 10.0
                vals = dict(id_per_w_a_um=id_a/w,
                            gm_id_per_v=float(r["gm"])/id_a,
                            gds_id_per_v=float(r["gds"])/id_a,
                            cgg_per_w_f_um=float(r["cgg"])/w,
                            vth_or_v=abs(float(r["vth"])),
                            vdsat_or_v=abs(float(r["vdsat"])),
                            gmbs_id_per_v=float(r["gmbs"])/id_a)
                for q in QUANTITIES: tab[q][i, j, k] = vals[q]
            for q in LOGQ:
                assert np.all(tab[q] > 0), (key, q)
                tab[q] = np.log10(tab[q])
            self.tables[key] = tab
            self._vgs_interp = getattr(self, "_vgs_interp", {})
            self._vgs_interp[key] = {q: [[PchipInterpolator(self.vgs, tab[q][i, j],
                extrapolate=False) for j in range(len(VDS))]
                for i in range(len(LS))] for q in QUANTITIES}

    def _check(self, device, corner, l_um, vds_or_v, vsb_v, temp_c):
        if device not in DEVICES: return _abstain("unknown_device")
        if corner not in CORNERS: return _abstain("unknown_corner")
        for name, x in (("l_um", l_um), ("vds_or_v", vds_or_v),
                        ("vsb_v", vsb_v), ("temp_c", temp_c)):
            if not np.isfinite(x): return _abstain(f"nonfinite_input:{name}")
        if vsb_v != 0.0: return _abstain("vsb_nonzero_unsupported")
        if temp_c != 27.0: return _abstain("temperature_unsupported")
        if not LS[0] <= l_um <= LS[-1]: return _abstain("out_of_range:l_um")
        if not VDS[0] <= vds_or_v <= VDS[-1]:
            return _abstain("out_of_range:vds_or_v")
        return None

    def _interp(self, key, q, l_um, vds_or_v, vgs_or_v):
        # separable PCHIP: Vgs per (L,Vds) node -> log10(L) -> Vds
        a = np.array([[self._vgs_interp[key][q][i][j](vgs_or_v)
                       for j in range(len(VDS))] for i in range(len(LS))])
        b = np.array([PchipInterpolator(np.log10(LS), a[:, j],
                      extrapolate=False)(math.log10(l_um))
                      for j in range(len(VDS))])
        return float(PchipInterpolator(VDS, b, extrapolate=False)(vds_or_v))

    def predict(self, device, corner, *, l_um, vds_or_v, vgs_or_v,
                w_um=None, vsb_v=0.0, temp_c=27.0, quantities=None):
        bad = self._check(device, corner, l_um, vds_or_v, vsb_v, temp_c)
        if bad: return bad
        if not np.isfinite(vgs_or_v): return _abstain("nonfinite_input:vgs_or_v")
        if not self.vgs[0] <= vgs_or_v <= self.vgs[-1]:
            return _abstain("out_of_range:vgs_or_v")
        if w_um is not None and not W_RANGE_UM[0] <= w_um <= W_RANGE_UM[1]:
            return _abstain("out_of_range:w_um_unvalidated_scaling")
        qs = quantities or QUANTITIES
        for q in qs:
            if q not in QUANTITIES:
                return _abstain(f"unsupported_quantity:{q}")
        tab = self.tables[(device, corner)]; out = {}
        for q in qs:
            v = self._interp((device, corner), q, l_um, vds_or_v, vgs_or_v)
            out[q] = 10**v if q in LOGQ else v
        if "gm_id_per_v" in out and "gds_id_per_v" in out:
            out["intrinsic_gain"] = out["gm_id_per_v"]/out["gds_id_per_v"]
        if w_um is not None and "id_per_w_a_um" in out:
            out["id_a"] = out["id_per_w_a_um"]*w_um
            out["gm_s"] = out["gm_id_per_v"]*out["id_a"]
            if "cgg_per_w_f_um" in out:
                out["ft_hz"] = out["gm_s"]/(2*math.pi*out["cgg_per_w_f_um"]*w_um)
        return dict(status="ok", evaluator=EVALUATOR_ID, values=out)

    def inverse_gm_id(self, device, corner, *, gm_id_target_per_v, l_um,
                      vds_or_v, id_target_a=None, vsb_v=0.0, temp_c=27.0):
        bad = self._check(device, corner, l_um, vds_or_v, vsb_v, temp_c)
        if bad: return bad
        if not np.isfinite(gm_id_target_per_v) or gm_id_target_per_v <= 0:
            return _abstain("nonfinite_or_nonpositive:gm_id_target_per_v")
        f = lambda v: self.predict(device, corner, l_um=l_um,
                        vds_or_v=vds_or_v, vgs_or_v=v,
                        quantities=("gm_id_per_v",))["values"]["gm_id_per_v"]
        grid = np.linspace(self.vgs[0], self.vgs[-1], 35)
        vals = np.array([f(v) for v in grid])
        if not np.all(np.diff(vals) < 0):
            return _abstain("nonmonotonic_gm_id_vs_vgs")
        if not vals[-1] <= gm_id_target_per_v <= vals[0]:
            return _abstain("gm_id_target_out_of_range",
                            gm_id_range=[float(vals[-1]), float(vals[0])])
        vgs = brentq(lambda v: f(v)-gm_id_target_per_v,
                     self.vgs[0], self.vgs[-1], xtol=1e-10)
        r = self.predict(device, corner, l_um=l_um, vds_or_v=vds_or_v,
                         vgs_or_v=vgs)
        r["values"]["vgs_or_v"] = float(vgs)
        if id_target_a is not None:
            w = id_target_a/r["values"]["id_per_w_a_um"]
            r["values"]["w_um_for_id_target"] = float(w)
            if not W_RANGE_UM[0] <= w <= W_RANGE_UM[1]:
                return _abstain("w_um_for_id_target_out_of_validated_range",
                                w_um=float(w))
        return r

if __name__ == "__main__":
    lut = Gf180GmIdLut()
    print(EVALUATOR_ID)
    print(lut.inverse_gm_id("pfet_03v3", "typical", gm_id_target_per_v=15.0,
                            l_um=2.0, vds_or_v=1.0, id_target_a=48e-6))
    print(lut.predict("nfet_03v3", "typical", l_um=8.0, vds_or_v=1.65,
                      vgs_or_v=0.9, w_um=200.0))
    print(lut.predict("nfet_03v3", "typical", l_um=2.0, vds_or_v=1.65,
                      vgs_or_v=0.9, quantities=("flicker_noise",)))
