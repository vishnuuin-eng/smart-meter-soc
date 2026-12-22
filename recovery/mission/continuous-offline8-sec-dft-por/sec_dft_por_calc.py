#!/usr/bin/env python3
"""Offline8 SEC/DFT/POR deepening. Offline only: 0 live/ngspice/MC/builds.

Labels: [M] file-verified from offline6/7 packages, [E] estimate,
[P] proposal/owner-to-freeze, [S] synthetic arithmetic on stated scenarios,
[U] unknown -> None, never filled. Residual-risk ratings are [P] analyst
judgement for decision support, NOT measured security levels.
"""
import itertools
import json
import os

# ---------------------------------------------------------------- anchors
ANCHORS_M = {
    "efuse_bits_32x8": 256,
    "b_hybrid_efuse_bits_trim32_rb32": 198,   # offline7: ROM slot1 + eFuse hash128 slot2
    "scan5pct_kum2_E": 51.9,
    "sram_pct_of_die": 28.6,
    "avdd_nom_v": 3.3,
    "holdup_50mA_5ms_dV0.3_effective_uF": 833.3,
    "owner_inputs_pending_from_offline7": 21,  # SEC-T1..7 + DFT-1..7 + POR-1..7
    "production_security": "FAIL (CRC != authentication) [M retained]",
    "coverage_pct": None,          # [U] no ATPG
    "relay_type": None,            # [U] latching vs monostable not in packages
    "rtc_backup_source": None,     # [U] battery/supercap/none (offline5-ip)
    "rtc_always_on_current_uA": None,  # [U]
    "save_storage_medium": None,   # [U] D-24 target medium/bandwidth
    "dlms_auth_scope": None,       # [U]
    "magnetic_tamper_sensor": None,  # [U]
}

# ------------------------------------------------- 1. threat traceability
# residual per option: H/M/L [P]. Options: A integrity-only, B_rom ROM-pinned
# hash, B_hyb ROM+eFuse hash128 (198b), C CMAC key128 eFuse, D external SE.
# Ratings assume the countermeasure column is implemented as contracted;
# today none of it is implemented/verified (evidence column says so).
THREATS = [
    # id, threat, asset, attacker access [P, gated SEC-T1], countermeasure [P],
    #     residual{A,B_rom,B_hyb,C,D}, verification method, evidence, owner gate
    ("T-01", "Unsigned/malicious firmware via update interface", "FW integrity, metrology",
     "board/update-port access", "RoT verify before execute (hash-pinned or CMAC); CRC alone rejected",
     dict(A="H", B_rom="L", B_hyb="L", C="L", D="L"),
     "negative tests: unsigned/bit-flipped image must not boot; boot-path code review",
     "[M] today CRC-only=FAIL; verify path [U]", "SEC-T1,T2,T7"),
    ("T-02", "Rollback to old vulnerable firmware", "FW integrity",
     "board/update-port access", "unary eFuse rollback counter, monotonic, checked pre-execute",
     dict(A="H", B_rom="L", B_hyb="M", C="M", D="M"),
     "lifecycle drill: replay N-1 image after counter advance must refuse",
     "[P] frontier sized offline7; counter RTL [U]", "SEC-T3,T4"),
    ("T-03", "Scan-chain extraction of keys/registers", "keys, energy registers",
     "board access to DFT pins", "DFT interlock sec.2: scan denied when locked/secrets present",
     dict(A="M", B_rom="M", B_hyb="M", C="H", D="L"),
     "exhaustive FSM invariant proof (this pkg) + RTL formal/negative test later",
     "[P] contract only; scan RTL [U]", "SEC-T1,DFT-1,O8-SEC-1"),
    ("T-04", "Debug halt / SRAM read of secrets", "keys in SRAM, session state",
     "board access to debug port", "debug lock same interlock as scan; zeroize before any auth-unlock",
     dict(A="M", B_rom="M", B_hyb="M", C="H", D="L"),
     "negative test per lifecycle state; zeroization readback check",
     "[P] contract only; debug port existence [U]", "SEC-T1,DFT-1,O8-SEC-1"),
    ("T-05", "eFuse secret readback via test/provisioning interface", "hash/key material",
     "board/test access", "secret slots write-only from any external interface; read path fused off at lock",
     dict(A="L", B_rom="L", B_hyb="M", C="H", D="L"),
     "interface audit + readback attempt in every lifecycle state",
     "[P]; eFuse macro read modes [U]", "SEC-T2,DFT-5-analog,O8-SEC-2"),
    ("T-06", "Provisioning cloning / fleet-key compromise", "fleet trust",
     "factory/test-house insider or key DB breach", "per-device keys (C/D) or one field rotation slot (B_hyb); ROM-only cannot rotate",
     dict(A="H", B_rom="H", B_hyb="M", C="M", D="M"),
     "provisioning audit; compromise-response drill (rotation actually exercised)",
     "[P]; custody [U]", "SEC-T5,T6"),
    ("T-07", "Unauthorised DLMS relay disconnect/connect, tariff/TOU change", "supply control, billing",
     "remote/comms access", "authenticated DLMS association + role separation; relay command audit log",
     dict(A="H", B_rom="H", B_hyb="H", C="H", D="H"),
     "protocol negative tests: unauthenticated/wrong-role commands refused+logged",
     "[U] DLMS auth scope not in packages; RoT options do NOT close this row",
     "O8-SEC-3"),
    ("T-08", "Energy-register tamper via torn/replayed brownout save", "billing registers",
     "supply manipulation (dip timing)", "atomic A/B save record: seq+CRC, torn write detectable, replay of older seq refused",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "dip-injection sweep across save window; torn/replayed record must be rejected",
     "[P] contract sec.3; save medium [U]", "POR-3,O8-POR-1"),
    ("T-09", "RTC time manipulation / silent wrong time (TOU fraud)", "time-of-use billing",
     "supply removal, set-time command, backup exhaustion",
     "authenticated set-time; time_valid=0 on backup exhaustion (offline5-ip), billing flags invalid-time intervals",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "backup-exhaustion test; unauthenticated set-time refused; invalid-time flag in load profile",
     "[P] RTC contract; backup source/current [U]", "POR-6,O8-POR-2"),
    ("T-10", "Voltage glitch skips boot verify / POR sequencing", "FW integrity",
     "board access, supply control", "verify result latched redundantly; por_n assert on bias-invalid dip; no execute before verify-done",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "fault-injection campaign on bench silicon (future, HW [U]); offline: sequencing review only",
     "[P]; glitch sensitivity [U], cannot be closed offline", "SEC-T1,O8-SEC-4"),
    ("T-11", "Calibration/trim manipulation -> under-registration", "metrology accuracy",
     "comms or DFT analog-mux access", "authenticated cal commands; analog mux denied/observable-whitelist when locked; cal constants integrity-checked",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "unauthenticated cal write refused; mux access matrix test per lifecycle",
     "[P]; observable list/leakage [U] (DFT-6)", "DFT-6,O8-SEC-3"),
    ("T-12", "Metrology bypass (neutral-current / magnetic tamper)", "energy measurement",
     "installation access", "neutral-current anti-tamper (prior work); magnetic sensor scope TBD",
     dict(A="M", B_rom="M", B_hyb="M", C="M", D="M"),
     "tamper-event logging test per IS 16444 scope [owner/licensed spec]",
     "neutral-current [M prior]; magnetic sensor [U]", "O8-SEC-5"),
    ("T-13", "Side-channel (power/EM) key recovery", "CMAC/SE keys",
     "board access + measurement equipment", "scope decision first; if in scope: masking/constant-time (C) or SE (D); hash-verify (B) has no device secret to leak",
     dict(A="L", B_rom="L", B_hyb="L", C="H", D="M"),
     "TVLA/leakage assessment (future lab); offline cannot evidence",
     "[U] scope undecided SEC-T1", "SEC-T1"),
    ("T-14", "Invasive decap/probing of eFuse/ROM", "keys, FW",
     "lab attacker, per-device cost", "scope decision; per-device keys bound blast radius to 1 meter (C/D); fleet hash (B) extraction enables fleet forgery only if signing key also held - it is not on device",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "none offline; residual accepted in writing or scope excluded",
     "[U] scope undecided SEC-T1", "SEC-T1,T5"),
    ("T-15", "FA/RMA return path reopens scan/fleet keys", "fleet trust, returned-unit data",
     "returns channel insider", "P1 hard-lock (no field/FA scan) or P2 auth-unlock only after zeroize+register seal; FA never restores field trust",
     dict(A="M", B_rom="M", B_hyb="M", C="H", D="M"),
     "lifecycle drill incl. FA unit re-entry attempt to field state must fail",
     "[P] sec.2; FA policy [U]", "O8-SEC-1,SEC-T6"),
    ("T-16", "Warm-reset SRAM remanence: secrets survive into test/next boot", "keys, session state",
     "board access, reset control", "zeroize on lock/test entry and on por assert path; secrets never in retention SRAM",
     dict(A="M", B_rom="M", B_hyb="M", C="H", D="L"),
     "reset-then-scan/readback negative test; SRAM content audit after each reset class",
     "[P] contract sec.2; SRAM retention domains [U]", "DFT-7,O8-SEC-1"),
    ("T-17", "Relay chatter / unintended disconnect on brownout", "supply continuity, contact life",
     "supply dips (not necessarily malicious)", "relay drive frozen during WARN/BROWNOUT; no actuation on holdup energy (sec.3); intent latched, executed after restore",
     dict(A="M", B_rom="M", B_hyb="M", C="M", D="M"),
     "dip-profile sweep: zero relay transitions inside warn..restore window",
     "[P] sec.3; relay type/coil [U]", "O8-POR-3"),
    ("T-18", "Pre-auth update-parser exploit (parser runs before verify)", "FW integrity",
     "update-port access", "minimal fixed-format header parsed pre-verify; full parse only after verify; parser fuzzing",
     dict(A="H", B_rom="M", B_hyb="M", C="M", D="M"),
     "host fuzz of header parser; code-size fit vs 1,666B reserve [M]",
     "parser [U]; reserve [M offline7]", "SEC-T2,T7"),
]

OPTIONS = ["A", "B_rom", "B_hyb", "C", "D"]


def threat_summary():
    out = {}
    for opt in OPTIONS:
        ratings = [t[5][opt] for t in THREATS]
        out[opt] = {r: ratings.count(r) for r in "HML"}
    out["rows"] = len(THREATS)
    out["rows_high_under_every_option"] = [
        t[0] for t in THREATS if all(t[5][o] == "H" for o in OPTIONS)]
    out["rows_no_option_closes_below_M"] = [
        t[0] for t in THREATS if all(t[5][o] in "HM" for o in OPTIONS)]
    return out


# --------------------------------------- 2. DFT test-mode security interlock
LIFECYCLES = ["VIRGIN", "PROVISIONED_UNLOCKED", "LOCKED_FIELD", "DECOMMISSIONED"]


def interlock(lifecycle, scan_req, debug_req, mbist_req, mux_req,
              auth_ok, por_released, secrets_present, zeroized, policy="P1"):
    """Contract [P]. policy P1=hard lock (no test after lock, ever);
    P2=auth-unlock permitted only after zeroization (secrets gone).
    Returns output dict. Deny-by-default: any doubt -> all test enables 0."""
    test_req = scan_req or debug_req or mbist_req or mux_req
    virgin_open = lifecycle == "VIRGIN" and not secrets_present
    p2_open = (policy == "P2" and lifecycle in ("LOCKED_FIELD", "PROVISIONED_UNLOCKED")
               and auth_ok and zeroized and not secrets_present)
    allowed = bool(por_released and test_req and (virgin_open or p2_open))
    return {
        "scan_en": bool(allowed and scan_req),
        "debug_en": bool(allowed and debug_req),
        "mbist_en": bool(allowed and mbist_req),
        "mux_en": bool(allowed and mux_req),
        # eFuse programming never concurrent with any test enable, and never
        # in field/decommissioned states:
        "efuse_prog_en": bool(por_released and not allowed and not test_req
                              and lifecycle in ("VIRGIN", "PROVISIONED_UNLOCKED")),
        # relay drive and CPU run are mutually exclusive with test mode:
        "relay_drive_en": bool(por_released and not allowed
                               and lifecycle == "LOCKED_FIELD"),
        "cpu_run_en": bool(por_released and not allowed
                           and lifecycle in ("LOCKED_FIELD", "PROVISIONED_UNLOCKED")),
        "secrets_readable": False,  # secret slots write-only, all states [P]
    }


def naive_interlock(lifecycle, scan_req, debug_req, mbist_req, mux_req,
                    auth_ok, por_released, secrets_present, zeroized, policy="P1"):
    """Failing-first baseline: requests wired straight through (what the
    contract must beat). Relay/CPU left running."""
    return {"scan_en": scan_req, "debug_en": debug_req, "mbist_en": mbist_req,
            "mux_en": mux_req, "efuse_prog_en": por_released,
            "relay_drive_en": por_released, "cpu_run_en": por_released,
            "secrets_readable": bool(scan_req or debug_req)}


def invariant_violations(fn, policy="P1"):
    """Exhaustive enumeration; returns (combos, violation_count, examples)."""
    combos = violations = 0
    examples = []
    for lc, reqs, auth, por, secrets, zero in itertools.product(
            LIFECYCLES, itertools.product([False, True], repeat=4),
            [False, True], [False, True], [False, True], [False, True]):
        combos += 1
        o = fn(lc, *reqs, auth, por, secrets, zero, policy)
        test_en = o["scan_en"] or o["debug_en"] or o["mbist_en"] or o["mux_en"]
        bad = []
        if test_en and secrets:
            bad.append("test_en with secrets present")
        if test_en and lc in ("LOCKED_FIELD", "DECOMMISSIONED") and policy == "P1":
            bad.append("test_en after lock (P1)")
        if test_en and lc == "DECOMMISSIONED":
            bad.append("test_en decommissioned")
        if test_en and not por:
            bad.append("test_en during POR assert")
        if test_en and o["efuse_prog_en"]:
            bad.append("efuse prog concurrent with test")
        if test_en and o["relay_drive_en"]:
            bad.append("relay drive during test")
        if test_en and o["cpu_run_en"]:
            bad.append("cpu run during test")
        if o["secrets_readable"]:
            bad.append("secrets readable")
        if o["efuse_prog_en"] and lc in ("LOCKED_FIELD", "DECOMMISSIONED"):
            bad.append("efuse prog in field/decommissioned")
        if bad:
            violations += 1
            if len(examples) < 3:
                examples.append({"lifecycle": lc, "reqs": reqs, "auth": auth,
                                 "por": por, "secrets": secrets, "zeroized": zero,
                                 "bad": bad})
    return combos, violations, examples


def exit_transition(state, event):
    """Test-mode exit contract [P]: no return to field run in same boot.
    TEST_ACTIVE --exit_req--> RESET_REQUIRED --por_cycle--> BOOT_VERIFY.
    Any other exit attempt stays put with run_en=0."""
    table = {("TEST_ACTIVE", "exit_req"): "RESET_REQUIRED",
             ("RESET_REQUIRED", "por_cycle"): "BOOT_VERIFY",
             ("BOOT_VERIFY", "verify_ok"): "FIELD_RUN",
             ("BOOT_VERIFY", "verify_fail"): "LOCKED_OUT"}
    return table.get((state, event), state)


# --------------------------------------------- 3. POR/RTC/relay sequencing
def cap_charge_uC(cap_uF, dV):
    return cap_uF * dV  # uF*V = uC


def relay_vs_holdup():
    """[S] scenarios: relay coil pulse charge vs board-cap holdup charge.
    Relay type/coil current/pulse width are [U]; scenarios span classes."""
    rows = {}
    for cap, dV in [(470, 0.3), (833.3, 0.3), (1000, 0.3), (470, 0.5)]:
        rows[f"cap{cap}uF_dV{dV}"] = {"charge_uC_[S]": round(cap_charge_uC(cap, dV), 1)}
    for i_mA, t_ms in [(10, 10), (50, 10), (50, 30), (100, 30), (100, 100)]:
        q = i_mA * t_ms  # mA*ms = uC
        rows[f"relay_{i_mA}mA_{t_ms}ms"] = {
            "charge_uC_[S]": q,
            "x_470uF_dV0.3_charge": round(q / cap_charge_uC(470, 0.3), 2),
            "x_D24_save_50mA_5ms_charge": round(q / 250.0, 2)}
    return rows


def rtc_backup_life():
    """[S] supercap: usable Q=C*dV; battery: Q=mAh. I_rtc budget [U],
    scenarios 1/5/20 uA span always-on classes, not a chosen budget."""
    rows = {}
    for cap_F, dV in [(0.1, 1.0), (0.47, 1.0), (1.0, 1.0), (1.0, 1.5)]:
        q_C = cap_F * dV
        rows[f"supercap_{cap_F}F_dV{dV}"] = {
            f"days_at_{i}uA_[S]": round(q_C / (i * 1e-6) / 86400, 2)
            for i in (1, 5, 20)}
    for mAh in (40, 220, 1000):  # coin/small-cell classes [S], part [U]
        q_C = mAh * 3.6
        rows[f"battery_{mAh}mAh"] = {
            f"days_at_{i}uA_[S]": round(q_C / (i * 1e-6) / 86400, 1)
            for i in (1, 5, 20)}
    # switchover ride-through decoupling: C = I*t_gap/dV_allow
    rows["switchover_decoupling_uF_[S]"] = {
        f"I{i}uA_gap{g}ms_dV50mV": round(i * 1e-6 * g * 1e-3 / 0.05 * 1e6, 3)
        for i in (1, 5, 20) for g in (1, 10)}
    return rows


def save_and_recharge():
    """[S] D-24 save-record write time vs bandwidth class (medium [U]);
    cap recharge time between repeated dips vs charge-current class [U]."""
    rows = {"save_write_ms_[S]": {}, "recharge_s_[S]": {}}
    for rec_B in (32, 64, 256):
        for bw_kBps in (10, 100, 1000):
            rows["save_write_ms_[S]"][f"rec{rec_B}B_{bw_kBps}kBps"] = \
                round(rec_B / (bw_kBps * 1000) * 1000, 3)
    for cap_uF, dV in [(470, 0.3), (1000, 0.3), (1667, 0.3)]:
        for i_mA in (10, 50, 200):
            rows["recharge_s_[S]"][f"cap{cap_uF}uF_dV{dV}_Ichg{i_mA}mA"] = \
                round(cap_charge_uC(cap_uF, dV) / (i_mA * 1000), 4)
    # sensitivity elasticities of C = I*t/dV [exact arithmetic]
    rows["cap_sensitivity_[S]"] = {
        "I_or_t_plus10pct_C_change_pct": 10.0,
        "dV_minus10pct_C_change_pct": round((1 / 0.9 - 1) * 100, 2),
        "dV_minus25pct_C_change_pct": round((1 / 0.75 - 1) * 100, 2),
        "usable_energy_frac_3.3to3.0V_pct_of_stored":
            round((1 - (3.0 / 3.3) ** 2) * 100, 2),
    }
    return rows


# ------------------------------------------------------------- proposals
OWNER_INPUTS_NEW = [
    {"id": "O8-SEC-1", "input": "FA/test policy: P1 hard-lock (no scan/debug after lock, incl. FA) vs P2 auth-unlock after zeroize+seal; who holds unlock auth",
     "unit": "enum", "unlocks": "interlock policy bit; T-03/04/15/16 residual",
     "if_missing": "contract defaults P1 deny; FA diagnosability = none, stated"},
    {"id": "O8-SEC-2", "input": "eFuse macro read modes: is secret-slot readback maskable/fusable? (foundry doc)",
     "unit": "document", "unlocks": "T-05 closure for B_hyb/C",
     "if_missing": "T-05 stays M/H for eFuse-secret options"},
    {"id": "O8-SEC-3", "input": "DLMS/comms auth scope: association security, roles for relay/tariff/cal commands, audit log requirement",
     "unit": "enum+list", "unlocks": "T-07/T-11 (H under every RoT option today)",
     "if_missing": "production security FAIL stands regardless of SEC-T2 pick"},
    {"id": "O8-SEC-4", "input": "fault-injection (glitch) in threat scope yes/no (refines SEC-T1)",
     "unit": "bool", "unlocks": "T-10 countermeasure depth + bench campaign need",
     "if_missing": "T-10 residual M accepted silently - not acceptable, needs signature"},
    {"id": "O8-SEC-5", "input": "tamper scope: magnetic/other sensors beyond neutral-current; event-log retention",
     "unit": "list", "unlocks": "T-12 closure, AFE/board scope",
     "if_missing": "T-12 stays M; IS 16444 tamper claim unmade"},
    {"id": "O8-POR-1", "input": "D-24 save record: contents/bytes, storage medium + write bandwidth/endurance, atomic A/B accepted?",
     "unit": "bytes, medium", "unlocks": "T-08 contract; save-time vs warn lead (POR-3)",
     "if_missing": "save time spans 0.032-25.6 ms [S]; warn separation unsizable"},
    {"id": "O8-POR-2", "input": "RTC backup: source class, always-on current budget, required backup duration, invalid-time billing policy",
     "unit": "enum, uA, days", "unlocks": "T-09; supercap-vs-battery sizing table",
     "if_missing": "backup life spans 0.58 d - 11 yr [S]; no pick possible"},
    {"id": "O8-POR-3", "input": "relay: latching vs monostable, coil I x pulse, safe-state on power loss (hold last vs disconnect), restore policy",
     "unit": "enum, mA, ms", "unlocks": "T-17; brownout sequencing contract",
     "if_missing": "contract freezes relay drive on warn; safe-state undefined = freeze blocker"},
]

PROPOSALS = [
    {"id": "O8-THREAT-DECIDE", "kind": "offline", "approved": False,
     "cap": "0 live; owner dispositions 18-row matrix (accept/mitigate/out-of-scope per row) + O8-SEC-1..5",
     "prereq": "none (parallel to O7-SEC-DECIDE, not additive)",
     "stop": "row left blank stays at stated residual; no silent acceptance",
     "acceptance": "every H row has named countermeasure owner or signed acceptance"},
    {"id": "O8-INTERLOCK-SPEC", "kind": "offline", "approved": False,
     "cap": "0 live; convert sec.2 FSM+invariants to RTL-ready spec + formal property list (no RTL written)",
     "prereq": "O8-SEC-1 policy pick + DFT-1 scope",
     "stop": "policy unpicked -> P1 spec only, P2 marked unapproved variant",
     "acceptance": "properties match exhaustive enumeration in this package"},
    {"id": "O8-POR-SEQ-DECIDE", "kind": "offline", "approved": False,
     "cap": "0 live; owner fills O8-POR-1..3 + POR-1..7; rerun sec.3 tables on stated numbers",
     "prereq": "relay part class + save medium named",
     "stop": "relay safe-state undefined -> sequencing contract stays [P] draft",
     "acceptance": "relay-on-holdup explicitly forbidden or cap resized by owner numbers"},
    {"id": "O8-DIP-BENCH", "kind": "live-bench", "approved": False,
     "cap": "max 1 bench day, dip/glitch sweep on existing HW only; 0 ngspice/MC",
     "prereq": "HW exists [U today] + O8-SEC-4 scope yes + POR numbers",
     "stop": "no HW -> BLOCKED, do not substitute simulation claim",
     "acceptance": "T-08/T-10/T-17 dip windows measured; torn-save rejection shown"},
]


def build():
    combos_n, viol_n, ex_n = invariant_violations(naive_interlock)
    combos1, viol1, _ = invariant_violations(interlock, "P1")
    combos2, viol2, _ = invariant_violations(interlock, "P2")
    return {
        "label": "OFFLINE8_SEC_DFT_POR",
        "live_evals": 0, "approved": False, "freeze_signed": False,
        "anchors": ANCHORS_M,
        "threat_matrix_[P_ratings]": [
            {"id": t[0], "threat": t[1], "asset": t[2], "attacker": t[3],
             "countermeasure_[P]": t[4], "residual_[P]": t[5],
             "verification": t[6], "evidence": t[7], "owner_gate": t[8]}
            for t in THREATS],
        "threat_summary_[P]": threat_summary(),
        "interlock_exhaustive_[S]": {
            "combos_per_policy": combos1,
            "naive_wired_through_violating_combos": viol_n,
            "naive_examples": ex_n,
            "contract_P1_hard_lock_violating_combos": viol1,
            "contract_P2_auth_zeroize_violating_combos": viol2,
        },
        "relay_vs_holdup_[S]": relay_vs_holdup(),
        "rtc_backup_[S]": rtc_backup_life(),
        "save_recharge_sensitivity_[S]": save_and_recharge(),
        "owner_inputs_new_exact": OWNER_INPUTS_NEW,
        "owner_inputs_carried_pending": 21,
        "proposals_not_approved": PROPOSALS,
        "fails_retained": ["production security FAIL (CRC != authentication)",
                           "fnoicor=1 FAIL", "20 mV FAIL", "REG C05 MC FAIL",
                           "DRT not converged (259)", "AFE fit unproven",
                           "coverage_pct null", "die_slack_claim null"],
        "die_slack_claim": None,
    }


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "proposal.json"), "w") as f:
        json.dump(build(), f, indent=1)
    print("wrote proposal.json")
