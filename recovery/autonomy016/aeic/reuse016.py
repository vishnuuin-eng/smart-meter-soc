#!/usr/bin/env python3
"""AUTONOMY-016 reuse loader.

Attribution: nothing from 013/014/015 is copied into 016. Prior
modules are imported by path from their own folders:

- autonomy013/aeic/agents.py + constraint_engine.py (10 agents,
  constraint propagation) -- via autonomy015's `_reuse.agents013()`
- autonomy014/aeic/{recovery,ngspice_adapter,orchestrator,fidelity,
  knowledge,artifacts}.py -- via autonomy015's `_reuse.mod014(name)`
- autonomy015/aeic/{capability_audit,topology,layout_feasibility,
  recovery_planner,qualification,learning,orchestration_planner,
  blocker_engine,agents12}.py -- imported by name after putting the
  015 folder on sys.path (015 modules import each other by bare name,
  same mechanism 015 itself uses for 013).

016 module names (reuse016, recovery_controller, capability_harness)
are chosen to not collide with any 013/014/015 module name.
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))
DIR013 = os.path.join(REC, "autonomy013", "aeic")
DIR014 = os.path.join(REC, "autonomy014", "aeic")
DIR015 = os.path.join(REC, "autonomy015", "aeic")

if DIR015 not in sys.path:
    sys.path.insert(0, DIR015)

import _reuse as _reuse015  # noqa: E402  (autonomy015/aeic/_reuse.py)


def agents013():
    """013 agents module (autonomy013/aeic/agents.py)."""
    return _reuse015.agents013()


def constraint013():
    """013 constraint engine (autonomy013/aeic/constraint_engine.py)."""
    return _reuse015.constraint013()


def mod014(name):
    """014 module by name (autonomy014/aeic/<name>.py)."""
    return _reuse015.mod014(name)


def mod015(name):
    """015 module by name (autonomy015/aeic/<name>.py)."""
    return importlib.import_module(name)
