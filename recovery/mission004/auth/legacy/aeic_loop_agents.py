# MISSION004 GUARDED COPY of mission/continuous-autonomous002-aeic-loop/
# aeic_loop/agents.py (identical aeic_portable/ copy and AEIC repo
# docs/mission/... copies). Originals NOT patched by this slice;
# coordinator must replace/retire them on promotion or bypass B4
# persists there (loop.py asserts dispatch PASS then runs ngspice;
# with this guarded dispatch that assert fails closed pre-ngspice).
# Guarded: dispatch never PASS; allowlisted = PROPOSAL_ONLY.
"""Typed registry for the 17 AEIC agents (MISSION002 workstream D).

Transforms continuous-autonomous-agents/agents.py (name/domain/capability/
free-text IO) into contracts: typed IO, dependencies, authorization scope,
budget, evidence, failure modes, validation, checkpoint artifact, tests.
Reserved owner gates are never executed by an agent: dispatch returns
OWNER_APPROVAL_REQUIRED. Evidence labels: [M] measured, [E] estimate,
[P] provisional, [U] unknown -> ABSTAIN. No agent may upgrade a label.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict, field

RESERVED = ("production_adoption", "freeze_signing", "a0_launch", "spec_change",
            "spec_relaxation", "foundry_send", "paid_expenditure", "tool_install",
            "push", "tapeout", "compliance_claim", "rd012_execution", "g0_execution")
VERDICTS = ("PASS", "FAIL", "ABSTAIN", "BLOCKED", "INFO", "OWNER_APPROVAL_REQUIRED",
            "NOT_RUN", "CONDITIONAL")
TYPES = {"float", "int", "str", "bool", "dict", "list[float]", "list[dict]",
         "list[str]", "path", "verdict", "evidence_label"}


@dataclass(frozen=True)
class IOField:
    name: str
    type: str
    unit: str = "-"
    required: bool = True

    def __post_init__(self):
        if self.type not in TYPES:
            raise ValueError(f"unknown IO type {self.type!r} for {self.name}")


@dataclass(frozen=True)
class Budget:
    max_live_sims: int = 0        # ngspice/MC executions this agent may spend
    max_wall_s: int = 120
    max_candidates: int = 0
    carryover: bool = False       # unspent budget expires, never carries over


@dataclass(frozen=True)
class AgentSpec:
    name: str
    domain: str
    inputs: tuple
    outputs: tuple
    depends_on: tuple = ()
    auth_scope: tuple = ("offline_analysis",)   # what it MAY do autonomously
    reserved_gates: tuple = ()                  # subset of RESERVED it must escalate
    budget: Budget = field(default_factory=Budget)
    evidence_required: tuple = ("[M] or [E] labelled source for every number",)
    failure_modes: tuple = ("unknown input -> ABSTAIN, never guess",)
    validation: tuple = ("output verdict in VERDICTS", "evidence label present")
    checkpoint_artifact: str = "checkpoint.json"
    tests: tuple = ()

    def __post_init__(self):
        bad = set(self.reserved_gates) - set(RESERVED)
        if bad:
            raise ValueError(f"{self.name}: unknown reserved gates {bad}")
        if set(self.auth_scope) & set(RESERVED):
            raise ValueError(f"{self.name}: reserved gate in auth_scope")
        if self.budget.carryover:
            raise ValueError(f"{self.name}: budget carryover forbidden")
        if not self.tests:
            raise ValueError(f"{self.name}: no tests declared")


def F(n, t, u="-", r=True):
    return IOField(n, t, u, r)


_COMMON_FAIL = ("unknown/stale input -> ABSTAIN", "reserved gate requested -> OWNER_APPROVAL_REQUIRED")
_COMMON_VAL = ("verdict in VERDICTS", "every number carries [M]/[E]/[P]/[U] label",
               "no label upgrade (estimate never reported as measured)")

_SPECS = [
    AgentSpec("chief", "orchestration",
              (F("task_queue", "list[dict]"), F("gates", "dict")),
              (F("next_task", "str"), F("verdict", "verdict")),
              auth_scope=("offline_analysis", "task_selection"),
              reserved_gates=("production_adoption", "freeze_signing"),
              failure_modes=_COMMON_FAIL + ("picks blocked/hold task (must never)",),
              validation=_COMMON_VAL + ("selected task status is ready/active/prep",),
              checkpoint_artifact="checkpoint.json#chief",
              tests=("test_registry_complete_and_acyclic", "test_dispatch_reserved_gate_blocked")),
    AgentSpec("architecture", "topology trade-offs",
              (F("requirements", "dict"), F("options", "list[dict]"), F("weights", "dict")),
              (F("ranking", "list[dict]"), F("excluded_reserved", "list[str]"), F("verdict", "verdict")),
              depends_on=("chief", "research"),
              reserved_gates=("spec_change", "production_adoption"),
              budget=Budget(max_candidates=32),
              failure_modes=_COMMON_FAIL + ("weights do not sum to 1 -> ABSTAIN",
                                            "option missing a scored metric -> ABSTAIN"),
              validation=_COMMON_VAL + ("reserved options excluded, not scored",),
              checkpoint_artifact="loop_trace.json#architecture",
              tests=("test_registry_complete_and_acyclic",)),
    AgentSpec("research", "literature/records search",
              (F("query", "str"), F("roots", "list[str]")),
              (F("hits", "list[str]"), F("verdict", "verdict")),
              failure_modes=_COMMON_FAIL + ("no hits -> ABSTAIN (not 'does not exist')",),
              validation=_COMMON_VAL + ("hits are file:line, no unsourced synthesis",),
              checkpoint_artifact="knowledge/indexes.json#research",
              tests=("test_knowledge_query_and_indexes",)),
    AgentSpec("analog", "analog design equations",
              (F("requirements", "dict"), F("topology", "str"), F("device_params", "dict")),
              (F("sizing", "dict"), F("predicted", "dict"), F("verdict", "verdict")),
              depends_on=("architecture", "device"),
              reserved_gates=("spec_change", "spec_relaxation", "production_adoption"),
              budget=Budget(max_candidates=64),
              evidence_required=("[E] analytic prediction labelled estimate",
                                 "[M] device params or explicit [P] generic model"),
              failure_modes=_COMMON_FAIL + ("equation outside validity range -> ABSTAIN",
                                            "generic model mistaken for PDK model"),
              validation=_COMMON_VAL + ("predicted metrics recomputed by verify agent",),
              checkpoint_artifact="loop_trace.json#sizing",
              tests=("test_analytic_sizing_math", "test_closed_loop_end_to_end")),
    AgentSpec("device", "device characterization / gm-ID LUT",
              (F("model_card", "dict"), F("sweep", "dict")),
              (F("lut", "list[dict]"), F("valid_range", "dict"), F("verdict", "verdict")),
              depends_on=("sim",),
              budget=Budget(max_live_sims=8),
              evidence_required=("[M] simulated sweep points with deck hash",),
              failure_modes=_COMMON_FAIL + ("extrapolation outside LUT range (must ABSTAIN)",),
              validation=_COMMON_VAL + ("LUT monotonicity/range recorded",),
              checkpoint_artifact="knowledge/lut_index.json",
              tests=("test_lut_no_extrapolation",)),
    AgentSpec("opt", "sizing optimization",
              (F("candidates", "list[dict]"), F("constraints", "dict"), F("cost_keys", "list[str]")),
              (F("best", "dict"), F("pareto", "list[str]"), F("verdict", "verdict")),
              depends_on=("analog", "device"),
              reserved_gates=("production_adoption",),
              budget=Budget(max_candidates=256),
              failure_modes=_COMMON_FAIL + ("candidate missing metric treated as pass (must abstain it)",
                                            "optimizing train set only, holdout ignored"),
              validation=_COMMON_VAL + ("winner re-checked on holdout before promotion",),
              checkpoint_artifact="loop_trace.json#optimization",
              tests=("test_holdout_blocks_promotion", "test_closed_loop_end_to_end")),
    AgentSpec("sim", "budgeted simulation",
              (F("deck", "path"), F("budget_cap", "int", "runs"), F("spent", "int", "runs")),
              (F("raw_output", "path"), F("metrics", "dict"), F("verdict", "verdict")),
              reserved_gates=("paid_expenditure", "tool_install"),
              budget=Budget(max_live_sims=16, max_wall_s=300),
              evidence_required=("[M] raw simulator output retained with deck",),
              failure_modes=_COMMON_FAIL + ("non-convergence reported as circuit FAIL",
                                            "budget exceeded / unspent carried over"),
              validation=_COMMON_VAL + ("spent+requested <= cap", "deck+log hashes in checkpoint"),
              checkpoint_artifact="artifacts/ngspice/",
              tests=("test_budget_no_carryover", "test_closed_loop_end_to_end")),
    AgentSpec("verify", "independent verification",
              (F("claim", "dict"), F("raw_evidence", "path")),
              (F("recomputed", "dict"), F("verdict", "verdict")),
              depends_on=("sim",),
              evidence_required=("[M] recomputation from raw evidence, not designer internals",),
              failure_modes=_COMMON_FAIL + ("verifying with the same code path that produced the claim",),
              validation=_COMMON_VAL + ("independent code path", "tolerance stated before comparison"),
              checkpoint_artifact="loop_trace.json#independent_verify",
              tests=("test_independent_verify_catches_tamper",)),
    AgentSpec("failure", "failure analysis / defect DB",
              (F("failed_result", "dict"), F("context", "dict")),
              (F("diagnosis", "dict"), F("failure_record", "dict"), F("verdict", "verdict")),
              depends_on=("verify",),
              evidence_required=("[M] failing metric + threshold", "root-cause labelled [E] until reproduced"),
              failure_modes=_COMMON_FAIL + ("deleting/softening a FAIL instead of recording it",
                                            "measurement defect misdiagnosed as circuit defect"),
              validation=_COMMON_VAL + ("failure record written before any fix is claimed",),
              checkpoint_artifact="knowledge/failure_db.jsonl",
              tests=("test_failure_db_append_and_query",)),
    AgentSpec("layout", "layout geometry",
              (F("sizing", "dict"), F("pattern", "str"), F("rules", "dict")),
              (F("geometry", "dict"), F("area_um2", "float", "um2"), F("verdict", "verdict")),
              depends_on=("analog",),
              reserved_gates=("freeze_signing", "tapeout"),
              evidence_required=("[E] geometry from sizing; toy-rule check is not DRC",),
              failure_modes=_COMMON_FAIL + ("geometry check reported as DRC/LVS pass",),
              validation=_COMMON_VAL + ("DRC/LVS/PEX status stated explicitly, NOT_RUN if not run",),
              checkpoint_artifact="artifacts/layout.json",
              tests=("test_layout_geometry_and_honest_status",)),
    AgentSpec("physver", "DRC/LVS/PEX/STA signoff gates",
              (F("layout", "path"), F("pdk_deck", "str", "-", False), F("freeze_signed", "bool")),
              (F("drc_status", "str"), F("lvs_status", "str"), F("pex_status", "str"),
               F("verdict", "verdict")),
              depends_on=("layout",),
              reserved_gates=("freeze_signing", "a0_launch", "tapeout"),
              evidence_required=("[M] tool report, or NOT_RUN with reason",),
              failure_modes=_COMMON_FAIL + ("absent deck reported as PASS",
                                            "unsigned freeze bypassed"),
              validation=_COMMON_VAL + ("NOT_RUN blocks promotion",),
              checkpoint_artifact="loop_trace.json#physver",
              tests=("test_layout_geometry_and_honest_status", "test_holdout_blocks_promotion")),
    AgentSpec("digital", "RTL/firmware",
              (F("fw_bytes", "int", "B"), F("imem_bytes", "int", "B")),
              (F("reserve_pct", "float", "%"), F("verdict", "verdict")),
              reserved_gates=("freeze_signing",),
              failure_modes=_COMMON_FAIL + ("reserve computed against wrong memory size",),
              validation=_COMMON_VAL + ("reserve vs stated target",),
              checkpoint_artifact="checkpoint.json#digital",
              tests=("test_registry_complete_and_acyclic",)),
    AgentSpec("system", "system/metrology",
              (F("block_metrics", "dict"), F("system_budget", "dict")),
              (F("system_metrics", "dict"), F("verdict", "verdict")),
              depends_on=("analog", "digital"),
              reserved_gates=("compliance_claim", "spec_change"),
              failure_modes=_COMMON_FAIL + ("block pass extrapolated to compliance claim",),
              validation=_COMMON_VAL + ("no compliance claim without type-test evidence",),
              checkpoint_artifact="loop_trace.json#system",
              tests=("test_registry_complete_and_acyclic",)),
    AgentSpec("infra", "manifests/environment",
              (F("paths", "list[str]"),),
              (F("manifest", "list[str]"), F("verdict", "verdict")),
              reserved_gates=("tool_install", "push", "paid_expenditure"),
              failure_modes=_COMMON_FAIL + ("missing file silently skipped",),
              validation=_COMMON_VAL + ("sha256 of file bytes",),
              checkpoint_artifact="MANIFEST.sha256",
              tests=("test_manifest_covers_artifacts",)),
    AgentSpec("knowledge", "knowledge base / indexes",
              (F("records", "list[dict]"), F("query", "str", "-", False)),
              (F("indexed", "list[str]"), F("hits", "list[dict]"), F("verdict", "verdict")),
              depends_on=("failure", "infra"),
              evidence_required=("every record carries source + evidence label + status",),
              failure_modes=_COMMON_FAIL + ("superseded record deleted instead of marked superseded",
                                            "stale record promoted as current"),
              validation=_COMMON_VAL + ("schema validation on write", "holdout regression before promotion"),
              checkpoint_artifact="knowledge/",
              tests=("test_knowledge_query_and_indexes", "test_holdout_blocks_promotion")),
    AgentSpec("audit", "authorization / gate audit",
              (F("proposed_action", "str"), F("agent", "str")),
              (F("verdict", "verdict"), F("reserved_matched", "list[str]")),
              reserved_gates=RESERVED,
              failure_modes=_COMMON_FAIL + ("paraphrased reserved action slips past keyword match "
                                            "(mitigated: auth_scope allowlist, not denylist only)",),
              validation=_COMMON_VAL + ("action must be in agent auth_scope allowlist",),
              checkpoint_artifact="checkpoint.json#audit",
              tests=("test_dispatch_reserved_gate_blocked",)),
    AgentSpec("learning", "KPI deltas / lessons",
              (F("before", "dict"), F("after", "dict"), F("key", "str")),
              (F("delta", "float"), F("verdict", "verdict")),
              depends_on=("knowledge",),
              failure_modes=_COMMON_FAIL + ("improvement claimed without measured baseline",),
              validation=_COMMON_VAL + ("missing baseline -> ABSTAIN",),
              checkpoint_artifact="checkpoint.json#learning",
              tests=("test_registry_complete_and_acyclic",)),
]

EXTRA_AUTH = {'architecture': 'tradeoff', 'research': 'search', 'analog': 'size_circuit', 'device': 'characterize', 'opt': 'optimize', 'sim': 'run_bounded_sim', 'verify': 'verify', 'failure': 'record_failure', 'layout': 'generate_geometry', 'physver': 'check_status', 'digital': 'check_reserve', 'system': 'system_check', 'infra': 'manifest', 'knowledge': 'write_knowledge', 'audit': 'audit', 'learning': 'kpi_delta'}

EXPECTED = ["chief", "architecture", "research", "analog", "device", "opt", "sim",
            "verify", "failure", "layout", "physver", "digital", "system", "infra",
            "knowledge", "audit", "learning"]
REGISTRY = {s.name: s for s in _SPECS}


def validate_registry(registry=REGISTRY):
    errors = []
    if list(registry) != EXPECTED:
        errors.append(f"registry order/names {list(registry)} != EXPECTED")
    for s in registry.values():
        for d in s.depends_on:
            if d not in registry:
                errors.append(f"{s.name}: unknown dependency {d}")
        if not s.inputs or not s.outputs or not s.checkpoint_artifact:
            errors.append(f"{s.name}: empty IO/checkpoint")
    # acyclicity (DFS)
    state = {}
    def visit(n, stack):
        state[n] = 1
        for d in registry[n].depends_on:
            if state.get(d) == 1:
                errors.append(f"dependency cycle via {stack + [n, d]}")
            elif state.get(d, 0) == 0 and d in registry:
                visit(d, stack + [n])
        state[n] = 2
    for n in registry:
        if state.get(n, 0) == 0:
            visit(n, [])
    return errors


def dispatch(agent_name, action, spent_sims=0, requested_sims=0):
    """MISSION004 guarded: proposal/owner verdicts only, never PASS.
    Execution requires typed ExecutionControl.dispatch with durable
    replay/budget; caller-asserted spent_sims is not authority."""
    spec = REGISTRY.get(agent_name)
    if spec is None:
        return {"verdict": "ABSTAIN", "reason": f"unknown agent {agent_name!r}",
                "live_spend": 0, "execution_ready": False}
    if (not isinstance(spent_sims, int) or isinstance(spent_sims, bool)
            or not isinstance(requested_sims, int)
            or isinstance(requested_sims, bool)
            or spent_sims < 0 or requested_sims < 0):
        return {"verdict": "DENY", "agent": agent_name, "action": action,
                "reason": "invalid_or_negative_budget", "live_spend": 0,
                "execution_ready": False}
    allowed = set(spec.auth_scope) | {EXTRA_AUTH.get(agent_name, "")}
    if action in RESERVED or action not in allowed:
        return {"verdict": "OWNER_APPROVAL_REQUIRED", "agent": agent_name,
                "action": action, "reserved_gates": list(spec.reserved_gates),
                "live_spend": 0, "execution_ready": False}
    return {"verdict": "PROPOSAL_ONLY", "agent": agent_name, "action": action,
            "reason": "legacy_dispatch_retired_use_typed_execution_control",
            "live_spend": 0, "execution_ready": False}


def registry_json():
    # JSON round-trip so in-memory form == registry.json on disk (tuples->lists)
    return json.loads(json.dumps({"schema": "aeic-agent-registry/v1", "n_agents": len(REGISTRY),
            "reserved_gates": list(RESERVED), "verdicts": list(VERDICTS),
            "agents": [asdict(s) for s in REGISTRY.values()]}))


if __name__ == "__main__":
    errs = validate_registry()
    print(json.dumps({"errors": errs, "n_agents": len(REGISTRY)}, indent=2))
    raise SystemExit(1 if errs else 0)
