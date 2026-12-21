#!/usr/bin/env python3
"""Smart-meter critical-path backlog update — OFFLINE data (offline5).

Delta over continuous-offline2-smart (mfg/security/ESD contracts +
critical-path update + bounded proposals M1-M3/S1-S3/E1-E2),
offline3-smart (D-31, chV, ADC cal feasibility) and offline4
(area levers vs R0, POR v0.2, dxmax triple-gate UNREGISTERED).
This file encodes the security / manufacturing / DFT / calibration
dependency graph so cycle / freeze-blocker / longest-chain claims in
REPORT.md are computed, not asserted. Durations are [U]: chains are
ordinal (edge counts), never calendar forecasts. Every proposal is
NOT APPROVED; 0 live spent in this slice. B177 / branch-chop 170+32
remain unapproved proposals, carried unchanged.
"""
from __future__ import annotations

# id: (workstream, title, freeze_visible, owner_gate, status)
NODES = {
    # --- security ---
    "SEC-T":   ("security", "Threat model + RoT option A/B/C/D pick", True, True, "open"),
    "SEC-BOOT":("security", "Boot/overlay format freeze (OVL2 once)", True, False, "open"),
    "SEC-PROV":("security", "Provisioning + lifecycle lock ordering", True, False, "open"),
    "SEC-CAL": ("security", "Cal/key authenticated storage (wrapping)", True, False, "open"),
    "SEC-NEG": ("security", "Negative-test suite (S3, host)", False, False, "proposal"),
    "SEC-FIT": ("security", "Verify-crypto fit vs 1666B reserve (S1)", True, False, "proposal"),
    # --- manufacturing / DFT ---
    "DFT-SCOPE":("dft", "DFT scope: scan/MBIST/analog-test/none", True, True, "open"),
    "DFT-FEAS": ("dft", "DFT insertion feasibility, synth-only (M2)", True, False, "proposal"),
    "MFG-TRIM-STORE": ("manufacturing", "Trim storage OTP/eFuse/NOR-auth pick", True, True, "open"),
    "MFG-SORT": ("manufacturing", "Wafer-sort + final-test program", False, False, "open"),
    "MFG-DFM":  ("manufacturing", "DFM/yield + foundry/assembly/test engage (A7/A8)", False, True, "open"),
    "MFG-PKG":  ("manufacturing", "Package/pinout variant + bond diagram (E2)", False, True, "open"),
    "ESD-EVID": ("manufacturing", "ESD/latch-up evidence table (E1)", False, False, "proposal"),
    "IO-PAD":   ("manufacturing", "Pad/IO electrical completion (M1)", False, False, "proposal"),
    # --- calibration ---
    "CAL-COLD": ("calibration", "Cold offset/cal pick (B triple gate)", True, True, "open"),
    "CAL-DRIFT":("calibration", "DC drift gate value (owner-set)", True, True, "open"),
    "CAL-FLOW": ("calibration", "Factory cal flow + record integrity", False, False, "open"),
    "CAL-TRIM": ("calibration", "Bandgap sigma -> trim range/step (needs MC)", False, False, "blocked"),
    "CAL-MODEL":("calibration", "Trim/cal factory-flow model (M3)", False, False, "proposal"),
    # --- shared predecessors / successors ---
    "B177":    ("analog", "B redesign triple live cap177 (UNAPPROVED)", False, True, "proposal"),
    "CHOP":    ("analog", "Branch-chop/CDS 170+32 + flicker policy (UNAPPROVED)", True, True, "proposal"),
    "POR":     ("analog", "POR thresholds/warn contract numbers (v0.2 form done)", True, True, "open"),
    "BASELINE":("physical", "AFE baseline record D1-D4 signature", False, True, "open"),
    "FREEZE":  ("physical", "RTL freeze signing (A2) + A0 launch", True, True, "open"),
    "DRT":     ("physical", "Detailed routing convergence (259 preserved)", False, False, "blocked"),
    "TAPEOUT-READY": ("physical", "Tapeout-readiness (ordinal sink, not a date)", False, True, "open"),
}
# edge a -> b : a must settle before b can close
EDGES = [
    ("SEC-T", "SEC-BOOT"), ("SEC-T", "SEC-PROV"), ("SEC-T", "SEC-CAL"),
    ("SEC-T", "SEC-FIT"), ("SEC-FIT", "SEC-BOOT"),
    ("SEC-BOOT", "FREEZE"), ("SEC-PROV", "DFT-SCOPE"),  # lock vs test access
    ("SEC-CAL", "CAL-FLOW"), ("SEC-CAL", "MFG-TRIM-STORE"),
    ("SEC-T", "SEC-NEG"),  # host negative tests can post-date freeze
    ("DFT-SCOPE", "DFT-FEAS"), ("DFT-SCOPE", "FREEZE"),
    ("DFT-FEAS", "MFG-SORT"), ("DFT-SCOPE", "MFG-SORT"),
    ("MFG-TRIM-STORE", "CAL-TRIM"), ("MFG-TRIM-STORE", "MFG-SORT"),
    ("CAL-TRIM", "MFG-SORT"), ("CAL-MODEL", "CAL-FLOW"),
    ("CAL-COLD", "CAL-FLOW"), ("CAL-DRIFT", "CAL-FLOW"),
    ("B177", "CAL-COLD"), ("CHOP", "FREEZE"), ("POR", "FREEZE"),
    ("CAL-FLOW", "TAPEOUT-READY"), ("MFG-SORT", "TAPEOUT-READY"),
    ("MFG-DFM", "TAPEOUT-READY"), ("MFG-PKG", "TAPEOUT-READY"),
    ("ESD-EVID", "TAPEOUT-READY"), ("IO-PAD", "MFG-PKG"),
    ("BASELINE", "TAPEOUT-READY"), ("FREEZE", "DRT"),
    ("DRT", "TAPEOUT-READY"),
]

# Bounded proposals: all NOT APPROVED, caps are ceilings, unspent expires.
# Carried caps are copied from offline2/3/4 reports; new ones are 0-live.
PROPOSALS = [
    {"id": "B177", "cap": "177 ngspice (30+147 gated)", "approved": False,
     "origin": "continuous-b-redesign", "stop": "Phase1 extraction gate FAIL"},
    {"id": "CHOP170", "cap": "170 ngspice + 32 behavioural", "approved": False,
     "origin": "continuous-branch-chop", "stop": "flicker policy first; Phase0 attribution"},
    {"id": "D31-1", "cap": "22 decks", "approved": False,
     "origin": "offline3-smart", "stop": "spectrum assumption register expiry"},
    {"id": "CHV-1", "cap": "66 decks", "approved": False,
     "origin": "offline3-smart", "stop": "hypothesis falsified / startup scope"},
    {"id": "M1", "cap": "36 ngspice decks", "approved": False,
     "origin": "offline2-smart", "stop": "pad model missing at a corner"},
    {"id": "M2", "cap": "4 synth runs / 120 min", "approved": False,
     "origin": "offline2-smart", "stop": "SRAM test interface undocumented"},
    {"id": "M3", "cap": "18 behavioural, 0 ngspice", "approved": False,
     "origin": "offline2-smart", "stop": "trim infeasible at plausible sigma = finding"},
    {"id": "S1", "cap": "6 target builds + 3 host suites", "approved": False,
     "origin": "offline2-smart", "stop": "toolchain unavailable, no install"},
    {"id": "S3", "cap": "24 host test cases", "approved": False,
     "origin": "offline2-smart", "stop": "case needs RTL change -> requirement only"},
    {"id": "E1", "cap": "12 PDK doc checks, 0 decks", "approved": False,
     "origin": "offline2-smart", "stop": "open PDK silent -> foundry-query list"},
    # new in offline5, paperwork-only
    {"id": "O5-SEC-TRACE", "cap": "0 live; 1 traceability matrix (asset->control->test)",
     "approved": False, "origin": "offline5",
     "stop": "needs SEC-T pick to fill control column; skeleton only until then"},
    {"id": "O5-CAL-BUDGET", "cap": "0 live; 1 cal error-budget sheet (sigma/drift/temp rows)",
     "approved": False, "origin": "offline5",
     "stop": "any row needing MC sigma stays [U], never asserted"},
    {"id": "O5-DFT-COV", "cap": "0 live; coverage-method memo (tool availability [U])",
     "approved": False, "origin": "offline5",
     "stop": "no coverage % without a tool that computes it"},
    {"id": "O5-CPA-EMIT", "cap": "0 live; wire cpa_telemetry emit into next approved run",
     "approved": False, "origin": "offline5",
     "stop": "human-time capture needs owner workflow decision"},
]


def validate_graph():
    errs = []
    for a, b in EDGES:
        for n in (a, b):
            if n not in NODES:
                errs.append(f"edge endpoint {n} not a node")
    for p in PROPOSALS:
        if p["approved"]:
            errs.append(f"proposal {p['id']} marked approved — none are")
        if not p["cap"] or not p["stop"]:
            errs.append(f"proposal {p['id']} missing cap/stop")
    # cycle check (Kahn)
    indeg = {n: 0 for n in NODES}
    for _, b in EDGES:
        indeg[b] += 1
    queue = [n for n, d in indeg.items() if d == 0]; seen = 0
    adj = {n: [] for n in NODES}
    for a, b in EDGES:
        adj[a].append(b)
    while queue:
        n = queue.pop(); seen += 1
        for m in adj[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                queue.append(m)
    if seen != len(NODES):
        errs.append(f"cycle: only {seen}/{len(NODES)} nodes topo-sortable")
    return errs


def freeze_blockers():
    """Freeze-visible nodes that must settle before FREEZE can close
    (ancestors of FREEZE), computed from EDGES."""
    pred = {n: [] for n in NODES}
    for a, b in EDGES:
        pred[b].append(a)
    out, stack = set(), list(pred["FREEZE"])
    while stack:
        n = stack.pop()
        if n not in out:
            out.add(n); stack.extend(pred[n])
    return sorted(out)


def longest_chain(sink="TAPEOUT-READY"):
    """Longest ordinal chain (edges) ending at sink; durations [U]."""
    pred = {n: [] for n in NODES}
    for a, b in EDGES:
        pred[b].append(a)
    memo = {}
    def best(n):
        if n not in memo:
            memo[n] = [n] if not pred[n] else max(
                (best(p) + [n] for p in pred[n]), key=len)
        return memo[n]
    return best(sink)


def summary():
    return {"nodes": len(NODES), "edges": len(EDGES),
            "freeze_blockers": freeze_blockers(),
            "longest_chain": longest_chain(),
            "owner_gates": sorted(n for n, v in NODES.items() if v[3]),
            "proposals_unapproved": [p["id"] for p in PROPOSALS],
            "graph_errors": validate_graph()}
