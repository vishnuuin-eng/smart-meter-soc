# MISSION004 GUARDED COPY of mission/continuous-autonomous-agents/agents.py
# (identical original in AEIC repo docs/mission/...). Originals are NOT
# patched by this slice (writes confined to mission004/auth); coordinator
# must replace/retire originals on promotion or bypass B1/B2 persists
# there. Guarded: gated() never returns None, chief_next proposal-only,
# sim_budget denied, architecture_trade excludes reserved paraphrases.
"""Shared-infra autonomous agent capabilities for the AEIC-GF180 mission.

Offline analytic/prep only: no live ngspice/MC/build spend, no push, and every
reserved gate (adoption, freeze/A0, spec change, foundry send, expenditure,
RD-012/G0, tool install) returns OWNER_APPROVAL_REQUIRED instead of acting.
Each agent is a small tested capability over existing mission artefacts
(ledgers, registers, area_ledger/shelf_model), not a free-running process.
Evidence labels: [M] measured in a ledger/file, [E] estimate, [P] provisional,
[U] unknown -> ABSTAIN.
"""
from __future__ import annotations
import hashlib, importlib.util, json, math, re, sys
from dataclasses import dataclass, field
from pathlib import Path

MISSION = Path(__file__).resolve().parent.parent
RESERVED = ("adopt", "freeze sign", "a0 launch", "spec change", "re-spec",
            "foundry send", "send to foundry", "expenditure", "purchase",
            "rd-012", "g0 execution", "install", "push", "tapeout",
            "production claim", "compliance claim")

def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, MISSION / rel)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

def abstain(reason): return {"verdict": "ABSTAIN", "reason": reason, "live_spend": 0}
_RESERVED_HINTS = RESERVED + ("por42", "por 42", "phase b147", "phase-b147",
    "screen14", "screen 14", "promote", "production", "foundry", "freeze",
    "a0", "rd-012", "rd012", "g0", "tapeout", "amplitude", "vpk", "routing")
def gated(action):
    # MISSION004: deny-default; free text never authorizes, never None.
    a = str(action).lower()
    hit = [r for r in _RESERVED_HINTS if r in a]
    if hit:
        return {"verdict": "OWNER_APPROVAL_REQUIRED", "reserved": hit,
                "live_spend": 0, "execution_ready": False}
    return {"verdict": "DENY", "reason": "free_text_is_not_authorization",
            "live_spend": 0, "execution_ready": False}

# --- chief / architecture / research -------------------------------------
def chief_next(tasks):
    """Pick highest-value unblocked task; blocked/hold/owner tasks never picked."""
    ready = [t for t in tasks if t["status"].startswith(("ready", "queued", "prep", "active"))]
    blocked = [t for t in tasks if t["status"].startswith(("blocked", "hold"))]
    rank = {"active": 0, "ready": 1, "prep": 2, "queued": 3}
    ready.sort(key=lambda t: rank.get(t["status"].split("_")[0], 9))
    # MISSION004: proposal-only; no bare "next" execution pick.
    return {"verdict": "PROPOSAL_ONLY", "execution_ready": False, "next": None,
            "next_proposal": ready[0]["id"] if ready else None,
            "ready": [t["id"] for t in ready], "blocked_or_hold": [t["id"] for t in blocked],
            "label": "[M] TASK_QUEUE.json"}

def architecture_trade(options, weights):
    """Weighted score; any option touching a reserved gate is excluded, not scored."""
    if abs(sum(weights.values()) - 1.0) > 1e-9: return abstain("weights must sum to 1")
    scored, excluded = [], []
    for o in options:
        if gated(o.get("action", ""))["verdict"] == "OWNER_APPROVAL_REQUIRED": excluded.append(o["name"]); continue
        if any(k not in o["scores"] for k in weights): return abstain(f"{o['name']} missing score [U]")
        scored.append((o["name"], round(sum(weights[k] * o["scores"][k] for k in weights), 6)))
    scored.sort(key=lambda x: -x[1])
    return {"verdict": "INFO", "ranking": scored, "excluded_reserved": excluded, "label": "[E] caller scores"}

def research_search(query, roots=(MISSION,)):
    """Keyword search over mission markdown; returns file:line hits (no synthesis)."""
    q = query.lower(); hits = []
    for root in roots:
        for p in sorted(Path(root).rglob("*.md")):
            if "continuous-autonomous-agents" in str(p): continue
            for i, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
                if q in line.lower(): hits.append(f"{p.relative_to(MISSION)}:{i}")
    return {"verdict": "INFO" if hits else "ABSTAIN", "query": query, "hits": hits[:50],
            "n_hits": len(hits), "label": "[M] file text"}

# --- analog / device / opt / sim ------------------------------------------
def analog_sndr(nd_uv, vpk_mv=201.0, spec_db=85.0):
    """Behavioural SNDR estimate from measured noise density integral ND [uVrms]."""
    if nd_uv is None or nd_uv <= 0: return abstain("ND unknown/non-positive [U]")
    sndr = 20 * math.log10((vpk_mv * 1e3 / math.sqrt(2)) / nd_uv)
    return {"verdict": "PASS" if sndr >= spec_db else "FAIL", "sndr_db": round(sndr, 2),
            "margin_db": round(sndr - spec_db, 2), "vpk_mv": vpk_mv,
            "label": "[E] behavioural from ND; amplitude provisional [P]"}

def device_gmid(table, vgs):
    """Linear gm/ID interpolation; abstains outside characterised range (no extrapolation)."""
    pts = sorted(table)
    if not pts or vgs < pts[0][0] or vgs > pts[-1][0]: return abstain("Vgs outside LUT range [U]")
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= vgs <= x1:
            y = y0 if x1 == x0 else y0 + (y1 - y0) * (vgs - x0) / (x1 - x0)
            return {"verdict": "INFO", "gm_id": round(y, 4), "label": "[E] interpolated LUT"}
    return {"verdict": "INFO", "gm_id": pts[-1][1], "label": "[M] LUT endpoint"}

def opt_pareto(candidates, keys):
    """Pareto frontier minimising all keys; candidates missing a key abstain individually."""
    usable = [c for c in candidates if all(k in c and c[k] is not None for k in keys)]
    front = [c["name"] for c in usable if not any(
        all(o[k] <= c[k] for k in keys) and any(o[k] < c[k] for k in keys)
        for o in usable if o is not c)]
    return {"verdict": "INFO", "pareto": front,
            "abstained": [c["name"] for c in candidates if c not in usable], "label": "[M] caller metrics"}

def sim_budget(cap, spent, requested, prior_unspent=0):
    # MISSION004: caller-asserted budget retired; durable store decides.
    return {"verdict": "DENY", "execution_ready": False, "live_spend": 0,
            "reason": "legacy_caller_asserted_budget_retired_use_durable_store"}

# --- verify / failure / physver -------------------------------------------
def verify_claims(text):
    """Count claim classes in CLAIM_REGISTER-style table rows."""
    classes = ["REPRODUCED", "VERIFIED-EVIDENCE", "REPORTED-UNVERIFIED", "FAILED", "BLOCKED", "NOT-STARTED", "RETIRED"]
    rows = [l for l in text.splitlines() if re.match(r"\| C\d+", l)]
    counts = {c: sum(c in r for r in rows) for c in classes}
    return {"verdict": "INFO", "claim_rows": len(rows), "class_mentions": counts, "label": "[M] register text"}

def failure_defects(text):
    """Parse defect IDs/severities and closures from DEFECT_REGISTER-style text."""
    ids = re.findall(r"\| (D-\d+) \| (Critical|Major|Minor) \|", text)
    closed = sorted(set(re.findall(r"(D-\d+) CLOSED", text)))
    return {"verdict": "INFO", "defect_rows": len(ids),
            "by_severity": {s: sum(1 for _, x in ids if x == s) for s in ("Critical", "Major", "Minor")},
            "closed_mentions": closed, "label": "[M] register text"}

def physver_gate(drt_violations, freeze_signed):
    """Physical signoff gate: unsigned freeze or nonzero DRT blocks any signoff claim."""
    if not freeze_signed: return {"verdict": "BLOCKED", "reason": "RTL freeze unsigned; A0 not launched [M]"}
    if drt_violations is None: return abstain("DRT violation count unknown [U]")
    if drt_violations > 0: return {"verdict": "FAIL", "reason": f"DRT {drt_violations} violations != 0"}
    return {"verdict": "PASS", "reason": "DRT zero; STA/DRC/LVS/EM-IR still separate checks"}

# --- layout / digital / system --------------------------------------------
def layout_afe(scenario="nominal"):
    """AFE feasibility from the existing area_ledger model (reuse, no new numbers)."""
    al = _load("area_ledger", "continuous-layout-ip/area_ledger.py")
    led = al.ledger(scenario)
    return {"verdict": "FAIL" if led["gap_vs_keepout_kum2"] > 0 else "CONDITIONAL",
            "scenario": scenario, "total_mm2": led["total_mm2"],
            "keepout_mm2": led["keepout_mm2"], "gap_kum2": led["gap_vs_keepout_kum2"],
            "gap_vs_reserve_kum2": led["gap_vs_reserve_target_kum2"],
            "fit_claimed": False, "label": "[E]/[U] ledger rows; no layout drawn"}

def digital_fw(fw_bytes, imem_bytes=16384, reserve_target_pct=10.0):
    reserve = imem_bytes - fw_bytes
    return {"verdict": "PASS" if reserve >= imem_bytes * reserve_target_pct / 100 else "FAIL",
            "fw_bytes": fw_bytes, "reserve_bytes": reserve,
            "reserve_pct": round(100 * reserve / imem_bytes, 2), "label": "[M] CURRENT_STATE"}

def system_energy(phase_err_deg, pf=0.5, budget_pct=0.5):
    """Active-power error from sensor phase error: dP/P = tan(phi)*dphi(rad)."""
    if phase_err_deg is None: return abstain("phase error unknown [U]")
    phi = math.acos(pf); err = abs(math.tan(phi) * math.radians(phase_err_deg)) * 100
    return {"verdict": "PASS" if err <= budget_pct else "FAIL", "power_err_pct": round(err, 4),
            "pf": pf, "label": "[E] analytic; calibration mandatory per mission record"}

# --- infra / knowledge / audit / learning ---------------------------------
def infra_manifest(paths):
    """SHA-256 manifest lines for existing files; missing file is a hard FAIL."""
    lines = []
    for p in paths:
        p = Path(p)
        if not p.is_file(): return {"verdict": "FAIL", "reason": f"missing {p}"}
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}")
    return {"verdict": "PASS", "manifest": lines, "label": "[M] file bytes"}

def knowledge_index():
    idx = MISSION / "RESEARCH_KNOWLEDGE_INDEX.md"
    if not idx.is_file(): return abstain("knowledge index missing [U]")
    heads = [l[3:].strip() for l in idx.read_text(errors="ignore").splitlines() if l.startswith("## ")]
    return {"verdict": "INFO", "sections": heads, "label": "[M] RESEARCH_KNOWLEDGE_INDEX.md"}

def audit_action(action):
    # MISSION002 P0 fix: free text NEVER authorizes. Old keyword checker PASSed
    # reserved phrasings (reproduced 8/8 in continuous-autonomous002-auth/).
    # Typed authorization: continuous-autonomous002-auth/authorization.py
    g=gated(action)
    if g: return g
    return {"verdict": "OWNER_APPROVAL_REQUIRED", "execution_ready": False,
            "reason": "deny-by-default: free text cannot authorize; use typed ActionId + AuthorizationRecord"}

def learning_lesson(before, after, key):
    """KPI delta with direction; missing baseline abstains (no invented improvement)."""
    if before.get(key) is None or after.get(key) is None: return abstain(f"no baseline for {key} [U]")
    d = after[key] - before[key]
    return {"verdict": "INFO", "key": key, "delta": round(d, 6),
            "direction": "up" if d > 0 else "down" if d < 0 else "flat", "label": "[M] ledger KPIs"}

@dataclass
class Agent:
    name: str; domain: str; capability: object; inputs: str; outputs: str
    reserved_gates: tuple = field(default_factory=tuple)

REGISTRY = {a.name: a for a in [
    Agent("chief", "orchestration", chief_next, "TASK_QUEUE tasks", "next unblocked task", ("owner decisions",)),
    Agent("architecture", "trade-offs", architecture_trade, "options+weights", "ranking", RESERVED),
    Agent("research", "literature/records", research_search, "query", "file:line hits"),
    Agent("analog", "ADC/OTA", analog_sndr, "ND uVrms, amplitude", "SNDR estimate", ("spec change", "adoption")),
    Agent("device", "gm/ID LUT", device_gmid, "LUT table, Vgs", "gm/ID or ABSTAIN"),
    Agent("opt", "sizing search", opt_pareto, "candidates+keys", "Pareto frontier", ("adoption",)),
    Agent("sim", "budgeted simulation", sim_budget, "cap/spent/requested", "budget verdict", ("budget expansion",)),
    Agent("verify", "claims", verify_claims, "claim register text", "class counts"),
    Agent("failure", "defects", failure_defects, "defect register text", "severity/closure counts"),
    Agent("layout", "AFE floorplan", layout_afe, "scenario", "area gap vs keepout", ("frame change",)),
    Agent("physver", "DRT/STA/DRC/LVS", physver_gate, "violations, freeze", "signoff gate", ("freeze sign", "A0 launch")),
    Agent("digital", "RTL/firmware", digital_fw, "fw bytes", "reserve verdict", ("freeze sign",)),
    Agent("system", "metrology", system_energy, "phase error, PF", "power error %", ("compliance claim",)),
    Agent("infra", "manifests/env", infra_manifest, "paths", "sha256 manifest", ("install", "push")),
    Agent("knowledge", "index", knowledge_index, "-", "index sections"),
    Agent("audit", "gates", audit_action, "proposed action", "gate verdict", RESERVED),
    Agent("learning", "KPI deltas", learning_lesson, "before/after KPI", "delta or ABSTAIN"),
]}
EXPECTED = ["chief","architecture","research","analog","device","opt","sim","verify",
            "failure","layout","physver","digital","system","infra","knowledge","audit","learning"]
assert list(REGISTRY) == EXPECTED
