#!/usr/bin/env python3
"""MISSION012 AEIC agent contracts: failure-diagnosis, architecture, sizing.

Executable contracts (typed in/out, abstention outside applicability),
tested on independent analytic variation (mirror/diffpair holdout grid
with parameters disjoint from the worked examples). Analytic square-law
only -- NOT transistor simulation, no GF180 claim. Stdlib only.
"""
import math
from dataclasses import dataclass, field, asdict

K_B = 1.380649e-23

# ---------------------------------------------------------- diagnosis agent
@dataclass
class Diagnosis:
    label: str
    confidence: str            # HIGH | LOW | ABSTAIN
    missing_ablations: list = field(default_factory=list)
    next_experiment: str = ""
    def to_dict(self): return asdict(self)

class FailureDiagnosisAgent:
    """Contract: evidence dict -> Diagnosis. Never labels a root cause
    from a single observation; missing ablation => ABSTAIN + the exact
    experiment that would resolve it."""
    REQUIRED = {
        "chop_offset": ["zero_sig_uV", "chop_off_uV"],
        "servo_gain": ["loop_sign_measured", "dc_path_model"],
        "startup_rail": ["reset_state_known", "leakage_injected_A"],
        "bias_corner": ["nb_V_by_corner", "branch_current_by_corner"],
    }
    def diagnose(self, kind, ev):
        if kind not in self.REQUIRED:
            return Diagnosis("UNKNOWN_KIND", "ABSTAIN", [],
                             f"register a contract for {kind!r} first")
        missing = [k for k in self.REQUIRED[kind] if ev.get(k) is None]
        if missing:
            return Diagnosis("INSUFFICIENT_EVIDENCE", "ABSTAIN", missing,
                             "run ablation(s): " + ", ".join(missing))
        if kind == "chop_offset":
            b = abs(ev["base_uV"])
            if b == 0: return Diagnosis("NO_ERROR", "HIGH")
            sig_indep = abs(ev["zero_sig_uV"] - ev["base_uV"]) <= 0.25 * b
            chop_created = abs(ev["chop_off_uV"]) <= 0.15 * b
            bias_sens = ev.get("bias2x_uV") is not None and abs(ev["bias2x_uV"]) <= 0.5 * b
            nb_sens = ev.get("stiff_bias_uV") is not None and \
                abs(ev["stiff_bias_uV"] - ev["base_uV"]) > 0.5 * b
            if nb_sens:
                return Diagnosis("BIAS_NODE_TRACKING", "HIGH", [],
                                 "sweep nb per corner; check fold saturation")
            if sig_indep and chop_created and bias_sens:
                return Diagnosis("CHOP_CHARGE_SETTLING", "HIGH", [],
                                 "budget internal-node tau vs half-period")
            if not sig_indep:
                return Diagnosis("SIGNAL_DEPENDENT_NOT_CHOP_CHARGE", "HIGH")
            if not chop_created:
                return Diagnosis("PRESENT_WITHOUT_CHOP", "HIGH")
            return Diagnosis("UNRESOLVED_ABLATION_PATTERN", "LOW", [],
                             "add bias2x / stiff-bias ablation")
        if kind == "servo_gain":
            # 011 lesson: swapping ideal-integrator inputs cannot fix a
            # loop sign set by cap injection; Ldc DC-path trick peaks.
            if ev["dc_path_model"] == "Ldc" and ev.get("peaking"):
                return Diagnosis("MEASUREMENT_ARTIFACT_LDC_PEAKING", "HIGH", [],
                                 "re-measure with Rf DC path; sign separately")
            if ev["loop_sign_measured"] > 0:
                return Diagnosis("POSITIVE_LOOP_SIGN", "HIGH", [],
                                 "move sign to digital servo; do not swap "
                                 "integrator inputs (makes OTA feedback +)")
            return Diagnosis("SERVO_SIGN_OK", "HIGH")
        if kind == "startup_rail":
            if not ev["reset_state_known"]:
                return Diagnosis("STARTUP_STATE_UNDEFINED", "HIGH", [],
                                 "add reset across Cf + servo preset, then "
                                 "separate leakage droop from rail recovery")
            droop = ev["leakage_injected_A"] / ev.get("cf_F", 1e-12)  # V/s
            return Diagnosis("LEAKAGE_DROOP_QUANTIFIED", "HIGH", [],
                             f"out droop {droop:.3g} V/s; set update period")
        # bias_corner
        nb, ib = ev["nb_V_by_corner"], ev["branch_current_by_corner"]
        swing = max(nb.values()) - min(nb.values())
        starved = [c for c, i in ib.items() if i < 0.5 * max(ib.values())]
        if swing > 0.3 and starved:
            return Diagnosis("BIAS_STACK_VTH_TRACKING_FAILURE", "HIGH", [],
                             "partial-Vth tracking stack; constant-nb "
                             "window check per corner")
        return Diagnosis("BIAS_CORNER_OK", "LOW")

# -------------------------------------------------------- architecture agent
@dataclass
class ArchDecision:
    choice: str
    rejected: dict
    margins: dict
    abstain: bool = False
    def to_dict(self): return asdict(self)

class ArchitectureAgent:
    """Contract: spec dict -> ArchDecision with every rejected option
    quantified. Abstains when the spec is internally impossible."""
    def pga(self, total_nd_uV, downstream_nd_uV, gains=(1, 2, 4, 8, 16),
            fs_mVpk=400.0, imax_mVpk=42.43):
        rejected, feasible = {}, []
        for g in gains:
            down = downstream_nd_uV / g
            if down >= total_nd_uV:
                rejected[g] = (f"downstream alone {down:.4f}uV >= total "
                               f"{total_nd_uV}uV (noiseless PGA still fails)")
            elif g * imax_mVpk > 0.9 * fs_mVpk:
                rejected[g] = f"Imax out {g*imax_mVpk:.0f}mVpk > 0.9FS"
            else:
                feasible.append((g, math.sqrt(total_nd_uV**2 - down**2)))
        if not feasible:
            return ArchDecision("ABSTAIN_NO_GAIN_MEETS_SPEC", rejected, {}, True)
        g, pga_max = feasible[0]      # smallest gain = most headroom
        return ArchDecision(f"PGAx{g}_DIGITAL_SERVO", rejected,
                            {"pga_nd_max_uV": round(pga_max, 6),
                             "imax_out_mVpk": round(g * imax_mVpk, 2),
                             "crest_headroom_x": round(fs_mVpk / (g * imax_mVpk), 3)})
    def nb_strategy(self, pass_windows_V):
        """pass_windows_V: {corner:(lo,hi)} nb range passing |D| gate.
        Constant nb feasible iff intersection non-empty with margin."""
        lo = max(w[0] for w in pass_windows_V.values())
        hi = min(w[1] for w in pass_windows_V.values())
        if hi - lo >= 0.05:
            return ArchDecision("CONSTANT_NB", {},
                                {"window_V": [round(lo, 3), round(hi, 3)]})
        return ArchDecision("PARTIAL_VTH_TRACKING_STACK",
                            {"CONSTANT_NB": f"intersection [{lo:.3f},{hi:.3f}]V "
                                            f"width {hi-lo:.3f}V < 50mV margin"},
                            {"intersection_V": [round(lo, 3), round(hi, 3)]})

# -------------------------------------------------------------- sizing agent
@dataclass
class Sizing:
    block: str
    params: dict
    predicted: dict
    abstain: bool = False
    reason: str = ""
    def to_dict(self): return asdict(self)

class SizingAgent:
    """Square-law sizing with applicability abstention.
    Applicability: strong inversion Vov in [0.08, 0.40] V, L >= 0.35 um
    (analytic model, not a PDK rule), Vds >= Vov + 50 mV."""
    def _guard(self, vov, length_um, vds=None):
        if not 0.08 <= vov <= 0.40:
            return f"Vov {vov}V outside strong-inversion analytic range"
        if length_um < 0.35:
            return f"L {length_um}um below analytic-model floor"
        if vds is not None and vds < vov + 0.05:
            return "Vds < Vov+50mV: saturation assumption invalid"
        return ""
    def mirror(self, i_out_A, ratio, vov_V, length_um, mu_cox_A_V2,
               lam_per_V, avt_mV_um, vds_V=None):
        r = self._guard(vov_V, length_um, vds_V)
        if r: return Sizing("mirror", {}, {}, True, r)
        i_ref = i_out_A / ratio
        wl_ref = 2 * i_ref / (mu_cox_A_V2 * vov_V**2)
        w_ref = wl_ref * length_um
        wl_out, w_out = wl_ref * ratio, w_ref * ratio
        rout = 1.0 / (lam_per_V * i_out_A)
        # Pelgrom: sigma_dVth of pair; current mismatch via gm/I=2/Vov
        sig_vth = avt_mV_um / math.sqrt(w_ref * length_um) * \
            math.sqrt(1 + 1.0 / ratio)
        sig_i_pct = 100 * (2 / vov_V) * sig_vth / 1000
        return Sizing("mirror",
                      {"W_ref_um": round(w_ref, 4), "W_out_um": round(w_out, 4),
                       "L_um": length_um, "ratio": ratio},
                      {"I_ref_uA": round(i_ref * 1e6, 4),
                       "Rout_kohm": round(rout / 1e3, 2),
                       "sigma_I_pct": round(sig_i_pct, 4),
                       "area_um2": round((w_ref + w_out) * length_um, 3)})
    def diffpair(self, i_tail_A, vov_V, length_um, mu_cox_A_V2,
                 avt_mV_um, temp_K=300.0, gamma=0.67):
        r = self._guard(vov_V, length_um)
        if r: return Sizing("diffpair", {}, {}, True, r)
        i_d = i_tail_A / 2
        wl = 2 * i_d / (mu_cox_A_V2 * vov_V**2)
        w = wl * length_um
        gm = 2 * i_d / vov_V
        # input-referred thermal noise PSD of pair (2 devices)
        en = math.sqrt(2 * 4 * K_B * temp_K * gamma / gm)
        sig_vos = avt_mV_um / math.sqrt(w * length_um) * math.sqrt(2)
        return Sizing("diffpair",
                      {"W_each_um": round(w, 4), "L_um": length_um},
                      {"gm_uS": round(gm * 1e6, 3),
                       "en_nV_sqrtHz": round(en * 1e9, 3),
                       "sigma_Vos_mV": round(sig_vos, 4),
                       "area_um2": round(2 * w * length_um, 3)})

def forward_mirror_id(w_um, l_um, vov_V, mu_cox):
    """Independent forward check used by holdout tests."""
    return 0.5 * mu_cox * (w_um / l_um) * vov_V**2
