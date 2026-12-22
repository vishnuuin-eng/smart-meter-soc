"""Actual evaluator: ngspice operating point on GF180MCU nfet_03v3.

One call = one ngspice process = one simulator evaluation. Metrics
(id, gm, gds, vdsat, vth) are parsed from the BSIM4 operating point
(`show all`, device m.xm1.m0). Corner: typical. The PDK design file sets
fnoicor=0 (as-extracted) by default; this is an OP sizing evaluator and
makes NO noise/flicker claim, so the fnoicor choice does not enter any
result here. That distinction matters for the smart-meter flicker
blocker, which is reported separately and not re-measured in this slice.
"""
from __future__ import annotations

import os
import re
import subprocess
import tempfile

from contracts import ContractError, EvalResult, Sizing, TaskSpec

PDK_NGSPICE = os.path.expanduser(
    "~/workspace/pdk/gf180mcuD/libs.tech/ngspice")

_DECK = """mission006 slice D sizing eval
.include '{pdk}/design.ngspice'
.lib '{pdk}/sm141064.ngspice' typical
.temp {temp}
Vg g 0 {vg}
Vd d 0 {vd}
XM1 d g 0 0 nfet_03v3 w={w}u l={l}u
.control
op
show all
.endc
.end
"""

_KEYS = {"id": "id_a", "gm": "gm_s", "gds": "gds_s",
         "vdsat": "vdsat_v", "vth": "vth_v"}


class NgspiceEvaluator:
    """Counts every simulator call it makes; no hidden caching."""

    def __init__(self, timeout_s: float = 30.0) -> None:
        self.timeout_s = timeout_s
        self.sim_evals = 0

    def __call__(self, task: TaskSpec, sizing: Sizing) -> EvalResult:
        deck = _DECK.format(pdk=PDK_NGSPICE, temp=task.temp_c,
                            vg=task.vg_v, vd=task.vd_v,
                            w=sizing.w_um, l=sizing.l_um)
        with tempfile.NamedTemporaryFile(
                "w", suffix=".cir", delete=False) as fh:
            fh.write(deck)
            path = fh.name
        try:
            proc = subprocess.run(["ngspice", "-b", path],
                                  capture_output=True, text=True,
                                  timeout=self.timeout_s)
        finally:
            os.unlink(path)
        self.sim_evals += 1
        return self._parse(proc.stdout, proc.stderr)

    @staticmethod
    def _parse(stdout: str, stderr: str) -> EvalResult:
        # Restrict parsing to the BSIM4 device block to avoid picking up
        # same-named quantities elsewhere in the output.
        block = stdout.split("device              m.xm1.m0", 1)
        if len(block) != 2:
            raise ContractError(
                f"ngspice OP block not found; stderr tail: {stderr[-300:]}")
        found: dict[str, float] = {}
        for line in block[1].splitlines():
            m = re.match(r"\s+(id|gm|gds|vdsat|vth)\s+([-+0-9.eE]+)\s*$",
                         line)
            if m and m.group(1) not in found:
                found[_KEYS[m.group(1)]] = float(m.group(2))
            if len(found) == len(_KEYS):
                break
        if len(found) != len(_KEYS):
            raise ContractError(f"missing OP quantities: {found}")
        return EvalResult(**found)
