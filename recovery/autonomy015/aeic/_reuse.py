#!/usr/bin/env python3
"""AUTONOMY-015 reuse loader: import 013/014 modules by path, not copied.

013 agents.py does `from constraint_engine import ...`, so its directory
must be on sys.path (same mechanism 014 orchestrator uses). 014 modules
are loaded under unique names to avoid collisions with 015 modules of
similar purpose (knowledge/recovery/fidelity/artifacts).
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))
DIR013 = os.path.join(REC, "autonomy013", "aeic")
DIR014 = os.path.join(REC, "autonomy014", "aeic")


def _load(unique_name, path):
    if unique_name in sys.modules:
        return sys.modules[unique_name]
    spec = importlib.util.spec_from_file_location(unique_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[unique_name] = mod
    spec.loader.exec_module(mod)
    return mod


def agents013():
    if DIR013 not in sys.path:
        sys.path.insert(0, DIR013)
    return _load("aeic013_agents", os.path.join(DIR013, "agents.py"))


def constraint013():
    if DIR013 not in sys.path:
        sys.path.insert(0, DIR013)
    return _load("aeic013_constraint",
                 os.path.join(DIR013, "constraint_engine.py"))


def mod014(name):
    """name in artifacts|fidelity|gates|knowledge|ngspice_adapter|
    orchestrator|recovery"""
    if DIR014 not in sys.path:
        sys.path.insert(0, DIR014)
    return _load(f"aeic014_{name}", os.path.join(DIR014, f"{name}.py"))


AGENT_NAMES_10 = [
    "1_spec_feasibility", "2_architecture_ranking", "3_pdk_device_char",
    "4_sizing", "5_verification_measurement_audit",
    "6_layout_area_matching", "7_diagnosis", "8_system_integration",
    "9_independent_qualification", "10_knowledge_metrics",
]
