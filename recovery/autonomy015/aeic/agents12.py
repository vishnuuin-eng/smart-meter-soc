#!/usr/bin/env python3
"""AUTONOMY-015 agents12 registry: the 10 existing agents (013,
reused) + 2 new screen agents (11 topology, 12 layout feasibility),
plus the strengthened engines. 12 capabilities (capability_audit)
map onto these; no agent is renamed or copied."""
from _reuse import agents013
from layout_feasibility import LayoutFeasibilityAgent
from topology import TopologyAgent

A013 = agents013()

AGENTS12 = list(A013.AGENTS) + [TopologyAgent, LayoutFeasibilityAgent]

ENGINES = {
    "blocker_closure": "blocker_engine.BlockerEngine",
    "recovery_planner": "recovery_planner.plan_recovery",
    "qualification": "qualification.audit_claim",
    "learning": "learning.StrategyRanker + held_out_evaluation",
    "orchestration_planner": "orchestration_planner.plan_tasks",
    "capability_audit": "capability_audit.CAPABILITIES/validate",
    "orchestrator_014": "autonomy014 orchestrator (reused)",
    "ngspice_adapter_014": "autonomy014 ngspice_adapter (reused)",
}


def registry():
    return {"agents": [c.name for c in AGENTS12],
            "n_agents": len(AGENTS12),
            "new_in_015": [TopologyAgent.name,
                           LayoutFeasibilityAgent.name],
            "engines": ENGINES,
            "production_approved": False}
