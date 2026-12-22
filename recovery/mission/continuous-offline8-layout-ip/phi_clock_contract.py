"""Phi clock generation + non-overlap distribution IP contract v0.1.
UNREGISTERED candidate equations [E], fenced, abstaining. This block is the
excluded [U] row in R0 (phi generation/drivers, no area row) - not covered by
POR/LDO/RTC/bandgap/comparator/switch/servo contracts. No spec invented:
phi phase 534 ns and non-overlap 76 ns are [M] from prior decks/reports;
fs, load C, jitter target, driver topology are [U]/owner until declared."""
PHI_PHASE_NS_M=534.0; NONOVERLAP_NS_M=76.0
def dead_time_budget(t_skew_ns=None,t_fall_ns=None,t_margin_ns=None,
                     t_nonoverlap_ns=NONOVERLAP_NS_M):
    """Require t_nonoverlap >= skew+fall+margin. Any undeclared term => ABSTAIN
    (returning a slack with a silently-zero term would fake the budget)."""
    if None in (t_skew_ns,t_fall_ns,t_margin_ns):
        return {"status":"ABSTAIN","reason":"skew/fall/margin undeclared [U]"}
    slack=t_nonoverlap_ns-(t_skew_ns+t_fall_ns+t_margin_ns)
    return {"status":"PASS" if slack>=0 else "FAIL","slack_ns":round(slack,3)}
def settling_window_ns(t_sample_offset_ns=None,phi_phase_ns=PHI_PHASE_NS_M,
                       t_nonoverlap_ns=NONOVERLAP_NS_M):
    """Usable settle time inside one phase after dead time, before sample."""
    if t_sample_offset_ns is None:
        return {"status":"ABSTAIN","reason":"sample offset undeclared [U]"}
    w=phi_phase_ns-t_nonoverlap_ns-t_sample_offset_ns
    return {"status":"PASS" if w>0 else "FAIL","window_ns":round(w,3),
            "note":"compare vs SC settling acceptance 500 uV - live evidence, not here"}
def driver_power_w(c_load_f=None,vdd_v=None,f_hz=None,alpha=1.0):
    """P=alpha*C*V^2*f per clock net. C/f undeclared => ABSTAIN (fs is [U]:
    phi phase alone does not fix period without phi1/phi2 symmetry declared)."""
    if None in (c_load_f,vdd_v,f_hz): return {"status":"ABSTAIN","reason":"C/V/f undeclared [U]"}
    if not (0<alpha<=1): return {"status":"FAIL","reason":"alpha outside (0,1]"}
    return {"status":"OK","p_w":alpha*c_load_f*vdd_v**2*f_hz}
def rise_time_ns(r_driver_ohm=None,c_load_f=None):
    """10-90% t_r = ln(9)*R*C for a lumped RC driver fence; distributed
    routing / level-shifter delay outside fence => abstain by declaration."""
    if None in (r_driver_ohm,c_load_f): return {"status":"ABSTAIN","reason":"R/C undeclared [U]"}
    import math; return {"status":"OK","t_r_ns":round(math.log(9)*r_driver_ohm*c_load_f*1e9,4)}
def jitter_aperture_uv(f_in_hz=None,amplitude_v=None,sigma_t_s=None):
    """Sinusoidal-input aperture error sigma_V=2*pi*f*A*sigma_t. Fence: sine
    input, small jitter; sigma-delta loop jitter sensitivity is a different
    (unregistered) model - do not substitute this row for it."""
    if None in (f_in_hz,amplitude_v,sigma_t_s):
        return {"status":"ABSTAIN","reason":"f/A/sigma_t undeclared [U]"}
    import math
    return {"status":"OK","sigma_uv":round(2*math.pi*f_in_hz*amplitude_v*sigma_t_s*1e6,4)}
def channel_skew_phase_deg(skew_s=None,f_hz=None):
    if None in (skew_s,f_hz): return {"status":"ABSTAIN","reason":"skew/f undeclared [U]"}
    return {"status":"OK","deg":round(360.0*skew_s*f_hz,6),
            "note":"3ch V/I/N skew -> power phase error; budget owner/[U]"}
CONTRACT={"ip":"phi_clock_gen_distribution","version":"0.1","registered":False,
 "known_M":{"phi_phase_ns":PHI_PHASE_NS_M,"nonoverlap_ns":NONOVERLAP_NS_M,
   "afe_power_mw_context":4.77,"sc_settling_acceptance_uv":500},
 "unknown_U":["fs/period + phi1-phi2 symmetry","per-net load C (switch gates+routing)",
   "jitter target + source (on-chip osc vs external)","driver/level-shifter topology",
   "area (R0 excluded row) + inside/outside keepout","supply domain + PSRR path D-31",
   "startup/sequencing vs POR/bias_valid","test/observability of phi"],
 "interface_P":["phi1,phi2,phi1d,phi2d (delayed, switch-class dependent)",
   "en, rst_n, clk_in/clk_sel","test mux (owner/DFT gate)"],
 "acceptance_P":["dead-time budget PASS at all corners (live, owner budget)",
   "extracted skew phi-star ch-V/I/N vs declared budget [U]",
   "identical-condition SC settling/SNDR-est A/B vs ideal-clock baseline",
   "FAILs retained: fnoicor=1, 20 mV - clock contract does not disposition them"]}
