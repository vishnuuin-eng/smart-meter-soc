"""Offline10 SEC(T-07)/DFT/POR implementation-ready spec checker.

Offline only. 0 live/ngspice/MC/synthesis/builds, no push, no RTL/FW change.
This is a *reference model + trace/vector checker* for the [P] specs in
REPORT.md, not an implementation and not evidence about existing RTL/FW
beyond the [M] anchors cited there.
Labels: [M] recorded anchor, [E] estimate, [P] proposal, [S] scenario
arithmetic, [U] unknown -> None, checker abstains, never filled.
"""
from itertools import product

# ---- [M] anchors (CURRENT_STATE / offline7-9 / rtl/soc_full.v / fw) -------
FW_BYTES_M, IMEM_BYTES_M, FW_RESERVE_B_M = 14718, 16384, 1666
DIE_MM_M, LOGIC_MM2_M, SRAM_MM2_M = 3.3, 1.037, 3.109
SCAN_AREA_KUM2_E, SCAN_BAND_KUM2_E = 51.9, (31.0, 124.0)      # offline7 [E]
DFT_PINS_P = {1: 4, 4: 10, 8: 18}                            # offline7 [P model]
DFT_SHIFT_S_S = {1: 1.85, 4: 0.46, 8: 0.23}                  # offline7 [S]
CPU_MARCH_S_S, MBIST_MS_S = (0.82, 3.28), 164                # offline7 [S]
HOLDUP_UF_EFF_M = 833                                        # offline7 anchor
MMIO_WINDOWS_M = {0x000: "metrology", 0x100: "rtc", 0x200: "uart",
                  0x300: "spi", 0x400: "lcd", 0x500: "relay",
                  0x600: "aes128", 0x700: "trng"}            # soc_full.v [M]
# soc_full decode is bus_addr[10:8] only [M]: all 8 windows occupied and
# 0x4000_0800 aliases metrology. A new window needs a decode change.
MMIO_FREE_WINDOWS_M = []

# ================= SEC T-07: deny-by-default authorization [P] ==============
# Roles 0 none,1 read,2 operator,3 admin/cal,4 factory (offline9 [P]).
COMMANDS = {  # cmd -> (min_role, mutating)  offline9, unchanged
    "read_energy": (1, False), "read_log": (2, False),
    "set_time": (2, True), "tariff_write": (2, True),
    "relay_control": (2, True), "cal_write": (3, True),
    "key_change": (3, True), "fw_update": (3, True),
    "factory_provision": (4, True), "trim_write": (4, True)}
LIFECYCLES = ("VIRGIN", "PROVISIONED_UNLOCKED", "LOCKED_FIELD", "DECOMMISSIONED")
FACTORY_CMDS = ("factory_provision", "trim_write")

# Deny reasons are an internal bitmask [P]; externally return one generic
# refusal so the reason is not an oracle. Order of checks is fixed.
DENY = {"DECOMMISSIONED": 1, "FACTORY_CLOSED_IN_FIELD": 2, "UNAUTHENTICATED": 4,
        "ROLE": 8, "COUNTER_NOT_FRESH": 16, "AUDIT_NOT_READY": 32,
        "UNKNOWN_COMMAND": 64, "BROWNOUT": 128}

def authz_decide(cmd, role, auth_ok, counter_fresh, lifecycle, audit_ready,
                 brownout=False):
    """Pure reference for REPORT S1.2. Returns (allow, deny_mask).
    brownout [P, new vs offline9]: mutations denied while WARN/BROWNOUT
    (relay freeze, offline8 S3); reads still allowed if otherwise valid."""
    if cmd not in COMMANDS:
        return False, DENY["UNKNOWN_COMMAND"]
    min_role, mutating = COMMANDS[cmd]
    mask = 0
    if lifecycle == "DECOMMISSIONED":
        mask |= DENY["DECOMMISSIONED"]
    if cmd in FACTORY_CMDS and lifecycle == "LOCKED_FIELD":
        mask |= DENY["FACTORY_CLOSED_IN_FIELD"]
    if not auth_ok:
        mask |= DENY["UNAUTHENTICATED"]
    if role < min_role:
        mask |= DENY["ROLE"]
    if mutating and not counter_fresh:
        mask |= DENY["COUNTER_NOT_FRESH"]
    if mutating and not audit_ready:
        mask |= DENY["AUDIT_NOT_READY"]
    if mutating and brownout:
        mask |= DENY["BROWNOUT"]
    return mask == 0, mask

def authz_exhaustive():
    total = viol = allow = 0
    for cmd, role, auth, fresh, lc, audit, bo in product(
            COMMANDS, range(5), (0, 1), (0, 1), LIFECYCLES, (0, 1), (0, 1)):
        total += 1
        ok, mask = authz_decide(cmd, role, auth, fresh, lc, audit, bo)
        allow += ok
        if ok:  # invariants an allowed request must satisfy
            min_role, mutating = COMMANDS[cmd]
            bad = (not auth or role < min_role or lc == "DECOMMISSIONED"
                   or (mutating and not (fresh and audit and not bo))
                   or (cmd in FACTORY_CMDS and lc == "LOCKED_FIELD"))
            viol += bool(bad)
        if ok != (mask == 0):
            viol += 1
    return {"combos": total, "violations": viol, "allowed": allow,
            "note": "offline9 space was 1600 (no brownout); 3200 here. "
                    "Policy logic only; no RTL/FW verified."}

# Mutation transaction ordering [P]: no side effect before every gate.
MUTATION_ORDER = ("RECEIVED", "AUTHZ_OK", "AUDIT_RESERVED",
                  "COUNTER_PERSISTED", "EXECUTED", "AUDIT_COMMITTED", "REPLIED")
def check_mutation_trace(events):
    """events: list of str. Allowed trace = prefix-respecting subsequence of
    MUTATION_ORDER ending REPLIED, or a DENIED terminator before EXECUTED.
    EXECUTED before AUTHZ_OK/AUDIT_RESERVED/COUNTER_PERSISTED = violation.
    Mirrors existing sec_store persist-before-reply pattern [M]."""
    idx = [MUTATION_ORDER.index(e) for e in events if e in MUTATION_ORDER]
    if idx != sorted(idx) or len(set(idx)) != len(idx):
        return False, "out-of-order or repeated phase"
    if "DENIED" in events:
        if "EXECUTED" in events:
            return False, "denied after execute: side effect on deny path"
        return True, "denied, no side effect"
    if events and events[-1] == "REPLIED":
        missing = [p for p in MUTATION_ORDER if p not in events]
        return (not missing), ("missing " + ",".join(missing)) if missing else "ok"
    return False, "unterminated trace"

def counter_fresh_check(rx_ic, rx_persisted_last, prov_seq, ic_prov_seq):
    """Freshness vs existing sec_store semantics [M]: 32-bit IC, replay of a
    persisted value refused, seq change (rekey) legitimately restarts,
    near-2^32 refuses (rekey, never wrap). rx_persisted_last=None = none."""
    if prov_seq != ic_prov_seq:
        return False, "stale provisioning seq"
    if rx_ic >= 2**32 - 1024:      # SEC_TX_RESERVE=1024 [M] class bound
        return False, "counter exhaustion: rekey, never wrap"
    if rx_persisted_last is not None and rx_ic <= rx_persisted_last:
        return False, "replay / not monotonic"
    return True, "fresh"

# ================= DFT interlock [P, offline8 S2 formalised] ================
def dft_outputs(lifecycle, secrets, auth_ok, zeroized, por_released,
                policy, test_req, efuse_prog_req):
    """Combinational enable reference. policy 'P1' hard-lock / 'P2'
    auth+zeroize (owner pick O8-SEC-1 [U]); anything else abstains."""
    if policy not in ("P1", "P2"):
        return None
    test_ok = bool(por_released and test_req and not secrets and (
        lifecycle == "VIRGIN"
        or (policy == "P2" and auth_ok and zeroized
            and lifecycle in ("PROVISIONED_UNLOCKED", "LOCKED_FIELD"))))
    efuse_ok = bool(por_released and efuse_prog_req and not test_ok
                    and lifecycle in ("VIRGIN", "PROVISIONED_UNLOCKED"))
    return {"scan_en": test_ok, "debug_en": test_ok, "mbist_en": test_ok,
            "analog_mux_en": test_ok, "efuse_prog_en": efuse_ok,
            "cpu_run": not test_ok, "relay_en": not test_ok,
            "secret_read_en": False}   # write-only slots, every state [P]

def dft_exhaustive():
    total, viol = {}, {}
    for policy in ("P1", "P2"):
        t = v = 0
        for lc, sec, auth, zer, por, treq, ereq in product(
                LIFECYCLES, (0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 1)):
            t += 1
            o = dft_outputs(lc, sec, auth, zer, por, policy, treq, ereq)
            test = o["scan_en"]
            bad = (o["secret_read_en"]
                   or (test and (sec or not por or lc == "DECOMMISSIONED"))
                   or (test and policy == "P1" and lc != "VIRGIN")
                   or (test and policy == "P2" and lc != "VIRGIN"
                       and not (auth and zer))
                   or (o["efuse_prog_en"] and (test or lc in
                       ("LOCKED_FIELD", "DECOMMISSIONED")))
                   or (test and (o["cpu_run"] or o["relay_en"]))
                   or len({o[k] for k in ("scan_en", "debug_en", "mbist_en",
                                          "analog_mux_en")}) != 1)
            v += bool(bad)
        total[policy], viol[policy] = t, v
    return {"combos_per_policy": total, "violations": viol,
            "note": "offline8 space 1024/policy; 256 here (requests folded). "
                    "Contract logic only; RTL formal still required."}

DFT_FSM = {  # state -> {event: next} [P]; no TEST_ACTIVE->FIELD_RUN edge
    "FIELD_RUN": {"test_req": "TEST_REQ", "por_assert": "POR_HELD"},
    "TEST_REQ": {"gate_ok": "ZEROIZE", "gate_deny": "FIELD_RUN",
                 "por_assert": "POR_HELD"},
    "ZEROIZE": {"zeroized": "TEST_ACTIVE", "por_assert": "POR_HELD"},
    "TEST_ACTIVE": {"exit_req": "RESET_REQUIRED", "por_assert": "POR_HELD"},
    "RESET_REQUIRED": {"por_cycle": "BOOT_VERIFY"},
    "BOOT_VERIFY": {"verify_ok": "FIELD_RUN", "verify_fail": "LOCKED_OUT"},
    "LOCKED_OUT": {"por_cycle": "BOOT_VERIFY"},
    "POR_HELD": {"por_release": "BOOT_VERIFY"}}
def check_fsm_trace(fsm, states):
    for a, b in zip(states, states[1:]):
        if b not in fsm.get(a, {}).values():
            return False, f"illegal {a}->{b}"
    return True, "ok"

# ================= POR / brownout / RTC / relay [P, offline8 S3] ============
POR_FSM = {
    "OFF": {"ramp": "WAIT_BIAS"},
    "WAIT_BIAS": {"bias_valid_and_power_good": "BOOT_VERIFY",
                  "rail_fall": "OFF"},
    "BOOT_VERIFY": {"verify_ok": "FIELD_RUN", "verify_fail": "LOCKED_OUT"},
    "FIELD_RUN": {"brownout_warn": "WARN_SAVE", "por_assert": "BROWNOUT"},
    "WARN_SAVE": {"save_done": "WARN_SAVED", "por_assert": "BROWNOUT",
                  "rail_recover": "FIELD_RUN"},
    "WARN_SAVED": {"por_assert": "BROWNOUT", "rail_recover": "FIELD_RUN"},
    "BROWNOUT": {"rtc_on_backup": "BACKUP", "ramp": "WAIT_BIAS"},
    "BACKUP": {"backup_exhausted": "BACKUP_EXHAUSTED", "ramp": "WAIT_BIAS"},
    "BACKUP_EXHAUSTED": {"ramp": "WAIT_BIAS"},
    "LOCKED_OUT": {"por_cycle": "WAIT_BIAS"}}
# Per-state output contract [P]: relay coil drive only in FIELD_RUN.
POR_OUTPUTS = {s: {"cpu_run": s == "FIELD_RUN",
                   "relay_coil_en": s == "FIELD_RUN",
                   "save_req": s == "WARN_SAVE",
                   "test_en": False,
                   "time_valid_may_be_1": s not in ("BACKUP_EXHAUSTED",)}
               for s in POR_FSM}

def check_por_trace(states, relay_pulses_in_states=(), saves_in_states=()):
    ok, why = check_fsm_trace(POR_FSM, states)
    if not ok:
        return ok, why
    for s in relay_pulses_in_states:   # offline8 finding 4 [S]
        if s != "FIELD_RUN":
            return False, f"relay actuation in {s}: forbidden (holdup energy)"
    # save-once latch: at most one save per WARN entry until recharge [P];
    # recharge-complete signal itself is [U] (O8-POR-1), so a second
    # WARN_SAVE entry in one trace without FIELD_RUN between is flagged.
    warn_entries = sum(1 for a, b in zip([None] + states, states)
                       if b == "WARN_SAVE" and a != "WARN_SAVE")
    if len(saves_in_states) > warn_entries:
        return False, "more saves than WARN entries (save-once latch)"
    if any(s != "WARN_SAVE" for s in saves_in_states):
        return False, "save outside WARN_SAVE"
    return True, "ok"

def save_record_pick(records):
    """Atomic A/B pick [P on offline8 rule]: records = dicts seq/crc_ok/
    committed/relay_intent. Newest committed+CRC-ok wins; torn/corrupt
    newest falls back to older valid (never replay a superseded seq once
    a newer valid exists); none valid -> None (fail closed, defaults [U])."""
    valid = [r for r in records if r.get("committed") and r.get("crc_ok")]
    if not valid:
        return None
    return max(valid, key=lambda r: r["seq"])

def por_window(vnom=3.3, vmin_op=None, ripple_pp=None, hyst=None,
               warn_sep=None, tol=None):
    """Offline7/9 inequality; any [U] input -> ABSTAIN, never a threshold."""
    vals = dict(vmin_op=vmin_op, ripple_pp=ripple_pp, hyst=hyst,
                warn_sep=warn_sep, tol=tol)
    missing = [k for k, v in vals.items() if v is None]
    if missing:
        return {"verdict": "ABSTAIN", "missing_U": missing, "slack_V": None}
    slack = (vnom - vmin_op) - ripple_pp - hyst - warn_sep - tol
    return {"verdict": "PASS" if slack >= 0 else "FAIL",
            "slack_V": round(slack, 3)}

def holdup_nominal_uf(derating=None):
    if derating is None:
        return None                      # POR-4 [U]
    return round(HOLDUP_UF_EFF_M / derating)

# ================= Budgets: recorded numbers only ===========================
def budget_ledger(fw_additions_b=None, area_additions_kum2=None,
                  dft_pins=None, pad_budget=None):
    """Additions are [U] until measured (no build/synth this task).
    Ledger abstains on any None instead of claiming fit."""
    die = DIE_MM_M ** 2
    out = {"die_mm2_S": round(die, 2), "logic_mm2_M": LOGIC_MM2_M,
           "sram_mm2_M": SRAM_MM2_M,
           "sram_pct_die_S": round(100 * SRAM_MM2_M / die, 1),
           "logic_plus_sram_mm2_S": round(LOGIC_MM2_M + SRAM_MM2_M, 3),
           "die_remainder_mm2_S": round(die - LOGIC_MM2_M - SRAM_MM2_M, 3),
           "die_remainder_note": "AFE keepout/pads/routing/unknowns live "
                                 "here; die slack is null [U], NOT this number",
           "scan_kum2_E": SCAN_AREA_KUM2_E,
           "scan_pct_logic_S": round(100 * SCAN_AREA_KUM2_E / 1000
                                     / LOGIC_MM2_M, 2),
           "scan_pct_die_S": round(100 * SCAN_AREA_KUM2_E / 1000 / die, 2),
           "fw_bytes_M": FW_BYTES_M, "fw_reserve_B_M": FW_RESERVE_B_M,
           "fw_reserve_pct_imem_S": round(100 * FW_RESERVE_B_M
                                          / IMEM_BYTES_M, 1)}
    if fw_additions_b is None or any(v is None for v in
                                     fw_additions_b.values()):
        out["fw_verdict"] = "ABSTAIN: addition sizes [U] (no build)"
        out["fw_additions_b_U"] = fw_additions_b
    else:
        total = sum(fw_additions_b.values())
        out["fw_additions_total_B"] = total
        out["fw_verdict"] = ("FITS_RESERVE" if total <= FW_RESERVE_B_M
                             else "EXCEEDS_RESERVE")
    if area_additions_kum2 is None or any(
            v is None for v in area_additions_kum2.values()):
        out["area_verdict"] = "ABSTAIN: interlock/POR/MBIST area [U] (no synth)"
    else:
        out["area_additions_total_kum2"] = sum(area_additions_kum2.values())
        out["area_verdict"] = "SUMMED_ONLY: die slack null, no fit claim"
    out["dft_pins_P"] = dft_pins
    out["pin_verdict"] = ("ABSTAIN: pad budget [U] (DFT-3)"
                          if pad_budget is None or dft_pins is None else
                          "FITS" if dft_pins <= pad_budget else "EXCEEDS")
    return out

def directed_vectors():
    """Directed SEC/DFT/POR vectors for RTL/FW testbenches [P]. Each row is
    checker-evaluated here so the shipped vectors cannot drift from spec."""
    sec = [
        # name, cmd, role, auth, fresh, lifecycle, audit, brownout
        ("relay_ok", "relay_control", 2, 1, 1, "LOCKED_FIELD", 1, 0),
        ("relay_noauth", "relay_control", 2, 0, 1, "LOCKED_FIELD", 1, 0),
        ("relay_role1", "relay_control", 1, 1, 1, "LOCKED_FIELD", 1, 0),
        ("relay_replay", "relay_control", 2, 1, 0, "LOCKED_FIELD", 1, 0),
        ("relay_audit_full", "relay_control", 2, 1, 1, "LOCKED_FIELD", 0, 0),
        ("relay_brownout", "relay_control", 2, 1, 1, "LOCKED_FIELD", 1, 1),
        ("read_brownout_ok", "read_energy", 1, 1, 0, "LOCKED_FIELD", 0, 1),
        ("cal_operator_denied", "cal_write", 2, 1, 1, "LOCKED_FIELD", 1, 0),
        ("key_change_admin_ok", "key_change", 3, 1, 1, "LOCKED_FIELD", 1, 0),
        ("trim_field_factory_denied", "trim_write", 4, 1, 1, "LOCKED_FIELD", 1, 0),
        ("trim_virgin_factory_ok", "trim_write", 4, 1, 1, "VIRGIN", 1, 0),
        ("decommissioned_read_denied", "read_energy", 4, 1, 1, "DECOMMISSIONED", 1, 0),
        ("unknown_cmd", "erase_all", 4, 1, 1, "VIRGIN", 1, 0)]
    out = {"sec": [], "dft_fsm_traces": [], "por_traces": [],
           "mutation_traces": []}
    for name, cmd, role, auth, fresh, lc, audit, bo in sec:
        ok, mask = authz_decide(cmd, role, auth, fresh, lc, audit, bo)
        out["sec"].append({"name": name, "cmd": cmd, "role": role,
                           "auth_ok": bool(auth), "counter_fresh": bool(fresh),
                           "lifecycle": lc, "audit_ready": bool(audit),
                           "brownout": bool(bo), "expect_allow": ok,
                           "expect_deny_mask": mask})
    for name, states in [
            ("dft_happy_exit_via_reset",
             ["FIELD_RUN", "TEST_REQ", "ZEROIZE", "TEST_ACTIVE",
              "RESET_REQUIRED", "BOOT_VERIFY", "FIELD_RUN"]),
            ("dft_scan_then_resume_illegal",
             ["FIELD_RUN", "TEST_REQ", "ZEROIZE", "TEST_ACTIVE", "FIELD_RUN"]),
            ("dft_por_kills_test",
             ["TEST_ACTIVE", "POR_HELD", "BOOT_VERIFY", "LOCKED_OUT"])]:
        ok, why = check_fsm_trace(DFT_FSM, states)
        out["dft_fsm_traces"].append({"name": name, "states": states,
                                      "expect_ok": ok, "why": why})
    for name, states, pulses, saves in [
            ("por_warn_save_restore_intent",
             ["FIELD_RUN", "WARN_SAVE", "WARN_SAVED", "BROWNOUT", "BACKUP",
              "WAIT_BIAS", "BOOT_VERIFY", "FIELD_RUN"], ["FIELD_RUN"],
             ["WARN_SAVE"]),
            ("por_relay_on_holdup_illegal",
             ["FIELD_RUN", "WARN_SAVE", "BROWNOUT"], ["WARN_SAVE"],
             ["WARN_SAVE"]),
            ("por_backup_exhausted_time_invalid",
             ["BROWNOUT", "BACKUP", "BACKUP_EXHAUSTED", "WAIT_BIAS",
              "BOOT_VERIFY", "FIELD_RUN"], [], []),
            ("por_double_save_one_warn_illegal",
             ["FIELD_RUN", "WARN_SAVE", "WARN_SAVED", "BROWNOUT"], [],
             ["WARN_SAVE", "WARN_SAVE"])]:
        ok, why = check_por_trace(states, pulses, saves)
        out["por_traces"].append({"name": name, "states": states,
                                  "relay_pulses_in": pulses,
                                  "saves_in": saves, "expect_ok": ok,
                                  "why": why})
    for name, events in [
            ("mutation_happy", list(MUTATION_ORDER)),
            ("mutation_denied_no_side_effect", ["RECEIVED", "DENIED"]),
            ("mutation_execute_before_persist_illegal",
             ["RECEIVED", "AUTHZ_OK", "EXECUTED", "COUNTER_PERSISTED",
              "AUDIT_RESERVED", "AUDIT_COMMITTED", "REPLIED"]),
            ("mutation_reply_before_audit_illegal",
             ["RECEIVED", "AUTHZ_OK", "AUDIT_RESERVED", "COUNTER_PERSISTED",
              "EXECUTED", "REPLIED"])]:
        ok, why = check_mutation_trace(events)
        out["mutation_traces"].append({"name": name, "events": events,
                                       "expect_ok": ok, "why": why})
    return out

def run_all():
    return {"sec_exhaustive": authz_exhaustive(),
            "dft_exhaustive": dft_exhaustive(),
            "por_window_owner_absent": por_window(),
            "holdup_nominal_uF_S": {str(f): holdup_nominal_uf(f)
                                    for f in (0.7, 0.5)},
            "budget": budget_ledger(
                fw_additions_b={"authz_dispatch": None, "audit_log": None,
                                "key_change_set": None, "cpu_march": None},
                area_additions_kum2={"scan_E": SCAN_AREA_KUM2_E,
                                     "interlock_fsm": None,
                                     "mbist_controller": None,
                                     "por_analog": None},
                dft_pins=None, pad_budget=None),
            "mmio_windows_M": {hex(k): v for k, v in MMIO_WINDOWS_M.items()},
            "mmio_free_windows_M": MMIO_FREE_WINDOWS_M,
            "fit_claimed": False, "adoption_claimed": False,
            "live_spend": {"ngspice": 0, "mc": 0, "builds": 0, "synth": 0}}

if __name__ == "__main__":
    import json
    print(json.dumps(run_all(), indent=1))
    with open("vectors.json", "w") as f:
        json.dump(directed_vectors(), f, indent=1)
    with open("results.json", "w") as f:
        json.dump(run_all(), f, indent=1)
