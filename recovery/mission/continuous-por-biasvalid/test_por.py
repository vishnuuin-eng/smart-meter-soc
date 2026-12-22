"""Offline POR / bias_valid gating checks. Python only.

0 ngspice / MC / build / synthesis / push. Reference model for REPORT.md
[P] proposal; proves contract logic + CHV26 [M] arithmetic only, not any
RTL/analog implementation. Labels: [M] measured/recorded, [E] estimate,
[P] proposal, [S] scenario arithmetic, [U] unknown -> None, abstain.
Run: python3 -m unittest test_por -v   (from this directory)
"""
import json
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- CHV26 measured anchors [M] (continuous-chv26-exec/REPORT.md) --------
# nb overshoot max-final, mV, chV node. Configs: base / ideal-feed /
# bg-alone / decap100p(probe only).
CHV_NB_MV = {
    ("typ", "1us"):   {"base": 332.2, "ideal": 38.3, "bgalone": 403.3, "decap": 0.0},
    ("ss", "1us"):    {"base": 406.7, "ideal": 47.7, "bgalone": 395.0, "decap": 0.0},
    ("ff", "1us"):    {"base": 374.6, "ideal": 10.2, "bgalone": 371.1, "decap": 0.0},
    ("typ", "100us"): {"base": 3.4,   "ideal": 0.0,  "bgalone": 2.0,   "decap": 0.0},
    ("ss", "100us"):  {"base": 0.0,   "ideal": 0.0,  "bgalone": 0.0,   "decap": 0.0},
    ("ff", "100us"):  {"base": 36.6,  "ideal": 0.0,  "bgalone": 35.7,  "decap": 0.0},
}
VREF_FINAL_V = 1.216            # [M] all corners 1.2162-1.2164
VREF_PEAK_1US_V = (2.32, 2.73)  # [M] range @1us ramp
NB_FINAL_V = {"typ": 1.459, "ss": 1.683, "ff": 1.235}   # [M] chv_base finals
ACCEPT_MV = 50.0                # [M] unchanged acceptance, all six channels
RAMPS = ("1us", "100us", "10ms")  # 10ms: no CHV26 data -> [U]

# Owner-fill / unknown parameters: never defaulted here.
VREF_BAND_V = None       # [U] P1 owner-fill (offline10 / CHV26 blocker)
DWELL_S = None           # [U] P1 owner-fill
POR_THRESHOLDS = None    # [U] offline11-decisions-b item 6E
TOPOLOGY_T = None        # [U] chV-only vs all-six real feed


def raw_acceptance(config):
    """Unchanged raw-node acceptance on measured corners/ramps only.
    Returns (verdict, worst_mv). 10ms ramp has no data -> cannot PASS."""
    worst = max(v[config] for v in CHV_NB_MV.values())
    if worst > ACCEPT_MV:
        return "FAIL", worst
    return "ABSTAIN_10MS_U", worst   # measured ramps pass; 10ms unknown


# ---- bias_valid FSM reference [P] -----------------------------------------
# Async deassert (por_raw / brownout / excursion), synchronous assert only
# after vref-in-band AND nb-in-band held continuously for the dwell.
STATES = ("OFF", "WAIT_VREF", "DWELL", "VALID", "BROWNOUT_HOLD")


def fsm_step(state, por_raw, brownout_warn, vref_in_band, nb_in_band,
             dwell_done):
    if por_raw:
        return "OFF"
    if brownout_warn and state in ("VALID", "DWELL", "WAIT_VREF"):
        return "BROWNOUT_HOLD"
    if state == "OFF":
        return "WAIT_VREF"
    if state == "BROWNOUT_HOLD":
        # Re-entry only via full re-qualification, never straight to VALID
        # (mirrors offline10 POR_FSM BROWNOUT -> WAIT_BIAS, no shortcut).
        return "WAIT_VREF" if not brownout_warn else "BROWNOUT_HOLD"
    if state == "WAIT_VREF":
        return "DWELL" if (vref_in_band and nb_in_band) else "WAIT_VREF"
    if state == "DWELL":
        if not (vref_in_band and nb_in_band):
            return "WAIT_VREF"          # dwell resets on any excursion
        return "VALID" if dwell_done else "DWELL"
    if state == "VALID":
        return "VALID" if (vref_in_band and nb_in_band) else "WAIT_VREF"
    raise ValueError(state)


def outputs(state):
    """Hold contract [P]: nothing validity-bearing leaves while not VALID.
    Relay coil only in VALID/FIELD_RUN (offline10 POR_OUTPUTS); DLMS
    mutation denied (extends offline10 brownout deny); test never here."""
    valid = state == "VALID"
    return {"bias_valid": valid,
            "conversion_valid": valid,
            "metrology_accumulate": valid,
            "relay_coil_en": valid,
            "relay_cmd_accept": valid,
            "dlms_mutation_allow": valid,
            "cal_trim_write_allow": valid,
            "test_en": False}


# ---- Startup dependency graph [P] ------------------------------------------
# Edge a -> b: a must be valid/settled before b may assert/be trusted.
# The design rule is that this graph is acyclic and bias_valid is a sink:
# nothing bias_valid gates may feed back into its own qualification path.
DEPS = {
    "vdd_ramp": [],
    "por_raw": ["vdd_ramp"],                    # crude supply supervisor,
    "indep_ref": ["vdd_ramp", "por_raw"],       #  NOT bandgap-derived [P]
    "window_cmp": ["indep_ref", "por_raw"],     # self-biased, por domain
    "dwell_timer": ["por_raw"],                 # indep. clock source [U]
    "bandgap_vref": ["vdd_ramp"],               # startup ckt: NOT gated by
    "ibp_ibn_feed": ["bandgap_vref"],           #  bias_valid (deadlock rule)
    "nb_bias_gen": ["ibp_ibn_feed"],
    "bias_valid": ["window_cmp", "dwell_timer", "bandgap_vref", "nb_bias_gen"],
    "adc_conversion": ["bias_valid"],
    "relay": ["bias_valid"],
    "dlms_mutation": ["bias_valid"],
}
# The forbidden cycle, for contrast: gating bandgap startup with bias_valid.
DEPS_CYCLIC = dict(DEPS, bandgap_vref=["vdd_ramp", "bias_valid"])


def has_cycle(deps):
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {n: WHITE for n in deps}

    def visit(n):
        colour[n] = GREY
        for m in deps.get(n, []):
            if colour.get(m, BLACK) == GREY:
                return True
            if colour.get(m, BLACK) == WHITE and visit(m):
                return True
        colour[n] = BLACK
        return False

    return any(colour[n] == WHITE and visit(n) for n in deps)


def effective_nb_threshold_mv(offset_mv, hyst_mv, ref_err_mv):
    """[S] Comparator errors eat the +-50mV budget: assert threshold must be
    tightened by |offset| + hyst/2 + |ref error| to guarantee the true
    node is within 50mV when bias_valid asserts. None input -> abstain."""
    if None in (offset_mv, hyst_mv, ref_err_mv):
        return None
    return ACCEPT_MV - abs(offset_mv) - abs(hyst_mv) / 2.0 - abs(ref_err_mv)


class TestChvAnchors(unittest.TestCase):
    def test_base_fails_raw_acceptance_at_1us_all_corners(self):
        for corner in ("typ", "ss", "ff"):
            self.assertGreater(CHV_NB_MV[(corner, "1us")]["base"], ACCEPT_MV)
        self.assertEqual(raw_acceptance("base"), ("FAIL", 406.7))

    def test_gating_does_not_change_raw_overshoot(self):
        # Central honesty check: bias_valid holds validity, the node still
        # overshoots 332-407mV [M]. Raw acceptance stays FAIL under
        # gating-only; only a clamp/filter/feed change can move it.
        verdict, worst = raw_acceptance("base")
        self.assertEqual(verdict, "FAIL")
        self.assertAlmostEqual(worst - ACCEPT_MV, 356.7, places=1)

    def test_ideal_feed_within_limit_measured_ramps_only(self):
        verdict, worst = raw_acceptance("ideal")
        self.assertEqual(verdict, "ABSTAIN_10MS_U")  # 10ms never measured
        self.assertEqual(worst, 47.7)                # ss 1us [M]
        self.assertAlmostEqual(ACCEPT_MV - worst, 2.3, places=1)  # margin

    def test_ff_100us_residue_margin(self):
        residue = CHV_NB_MV[("ff", "100us")]["base"]
        self.assertEqual(residue, 36.6)              # [M]
        self.assertAlmostEqual(ACCEPT_MV - residue, 13.4, places=1)

    def test_nb_final_spread_kills_fixed_absolute_window(self):
        spread_mv = (max(NB_FINAL_V.values()) - min(NB_FINAL_V.values())) * 1000
        self.assertAlmostEqual(spread_mv, 448.0, places=0)   # [S] from [M]
        self.assertGreater(spread_mv, 2 * ACCEPT_MV)
        # => a fixed +-50mV absolute nb window cannot pass all corners;
        # tracking reference or settle+dwell qualification is mandatory.

    def test_vref_final_stable_but_peak_far_out_of_any_band(self):
        self.assertGreater(VREF_PEAK_1US_V[0] - VREF_FINAL_V, 1.0)  # >1V [M]


class TestFsm(unittest.TestCase):
    def run_trace(self, inputs, start="OFF"):
        state, seen = start, [start]
        for kw in inputs:
            state = fsm_step(state, **kw)
            seen.append(state)
        return seen

    OK = dict(por_raw=False, brownout_warn=False, vref_in_band=True,
              nb_in_band=True, dwell_done=True)
    OUT = dict(OK, vref_in_band=False, dwell_done=False)

    def test_happy_path_requires_dwell(self):
        seen = self.run_trace([dict(self.OK, dwell_done=False),
                               dict(self.OK, dwell_done=False),
                               dict(self.OK, dwell_done=True)])
        self.assertEqual(seen, ["OFF", "WAIT_VREF", "DWELL", "VALID"])

    def test_excursion_during_dwell_resets(self):
        seen = self.run_trace([dict(self.OK, dwell_done=False),
                               dict(self.OK, dwell_done=False),
                               dict(self.OUT),
                               dict(self.OK, dwell_done=True),
                               dict(self.OK, dwell_done=True)])
        self.assertNotIn("VALID", seen[:-1])
        self.assertEqual(seen[-2:], ["DWELL", "VALID"])

    def test_no_valid_while_out_of_band_exhaustive(self):
        # Every state x input combo: VALID reachable/held only in-band,
        # no por, no brownout.
        for state in STATES:
            for por in (0, 1):
                for bo in (0, 1):
                    for vb in (0, 1):
                        for nb in (0, 1):
                            for dw in (0, 1):
                                nxt = fsm_step(state, por, bo, vb, nb, dw)
                                if nxt == "VALID":
                                    self.assertTrue(vb and nb and not por
                                                    and not bo)

    def test_brownout_reentry_requalifies_never_shortcuts(self):
        seen = self.run_trace(
            [dict(self.OK, brownout_warn=True),
             dict(self.OK),                       # rail recovered
             dict(self.OK, dwell_done=False),
             dict(self.OK, dwell_done=True)], start="VALID")
        self.assertEqual(seen, ["VALID", "BROWNOUT_HOLD", "WAIT_VREF",
                                "DWELL", "VALID"])

    def test_por_assert_kills_valid_from_any_state(self):
        for state in STATES:
            self.assertEqual(fsm_step(state, True, False, True, True, True),
                             "OFF")

    def test_hold_outputs(self):
        for state in STATES:
            o = outputs(state)
            self.assertFalse(o["test_en"])
            if state != "VALID":
                self.assertFalse(any(v for k, v in o.items()
                                     if k != "test_en"))


class TestDeadlockAndBudget(unittest.TestCase):
    def test_proposed_dependency_graph_acyclic(self):
        self.assertFalse(has_cycle(DEPS))

    def test_gating_bandgap_with_bias_valid_is_a_cycle(self):
        self.assertTrue(has_cycle(DEPS_CYCLIC))

    def test_bias_valid_is_sink_for_gated_loads(self):
        for load in ("adc_conversion", "relay", "dlms_mutation"):
            self.assertIn("bias_valid", DEPS[load])
        # qualification path must not depend on any gated load
        qual = {"por_raw", "indep_ref", "window_cmp", "dwell_timer",
                "bandgap_vref", "ibp_ibn_feed", "nb_bias_gen"}
        for node in qual:
            self.assertNotIn("bias_valid", DEPS[node])

    def test_comparator_error_eats_ff_residue_margin(self):
        # [S] ff 100us residue leaves 13.4mV; a 10mV offset + 10mV hyst
        # comparator would need a 35mV assert threshold, i.e. it must NOT
        # assert on the 36.6mV residue until the node settles further.
        self.assertEqual(effective_nb_threshold_mv(10, 10, 0), 35.0)
        self.assertLess(effective_nb_threshold_mv(10, 10, 0), 36.6)
        self.assertIsNone(effective_nb_threshold_mv(None, 10, 0))

    def test_unknowns_abstain(self):
        self.assertIsNone(VREF_BAND_V)
        self.assertIsNone(DWELL_S)
        self.assertIsNone(POR_THRESHOLDS)
        self.assertIsNone(TOPOLOGY_T)

    def test_results_json_consistent(self):
        with open(os.path.join(HERE, "results.json")) as f:
            r = json.load(f)
        self.assertEqual(r["live_spend"], {"ngspice": 0, "mc": 0,
                                           "builds": 0, "synth": 0})
        self.assertEqual(r["raw_acceptance_gating_only"], "FAIL")
        self.assertEqual(r["acceptance_mv"], ACCEPT_MV)
        self.assertIsNone(r["owner_fill"]["vref_band_v"])
        self.assertEqual(r["chv_nb_mv"]["ss_1us"]["base"], 406.7)
        # proposed campaign budget arithmetic must sum exactly
        camp = r["verification_contract"]["budget_proposal"]
        self.assertEqual(sum(camp["decks_by_block"].values()),
                         camp["cap_total_decks"])


if __name__ == "__main__":
    unittest.main()
