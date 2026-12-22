"""Cross-family transfer: unseen NMOS differential pair, same contract shape.

Requirements -> topology -> sizing -> OP check -> optimization, reusing the
Mission 007 strong optimizer and the Mission 006 acceptance discipline
(independent verdict recomputed from raw OP metrics; must-fail control).

Topology: NMOS input pair M1/M2, PMOS current-mirror load M3 (diode) / M4,
NMOS tail device M5 (W_tail=20 um, L_tail=1 um fixed, gate bias Vb is a
sizing variable). VDD=3.3 V, Vcm=1.65 V, typical corner, 27 C.
Variables x = (log W_in, log L_in, log W_p, log L_p, Vb_tail).
Specs per task: total tail current target +-10%, gm_in floor,
Rout = 1/(gds_n + gds_p) floor, Vout in [1.0, 2.6] V, saturation margin
>= 0.10 V on every device. Tasks are feasible by construction (targets set
from a ground-truth sizing with slack; optimizer never sees it).

The learned initializer is NOT transferred: it is specific to the
single-device family. Layout is NOT attempted (no readily reusable
diff-pair layout generator); that boundary is stated in the report.
"""
from __future__ import annotations

import math
import os
import random
import re
import subprocess
import tempfile
from dataclasses import dataclass

PDK_NGSPICE = os.path.expanduser(
    "~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
VDD, VCM = 3.3, 1.65
W_TAIL, L_TAIL = 20.0, 1.0
BOUNDS = [(math.log(2.0), math.log(80.0)),    # log W_in um
          (math.log(0.5), math.log(3.0)),     # log L_in um
          (math.log(2.0), math.log(80.0)),    # log W_p um
          (math.log(0.5), math.log(3.0)),     # log L_p um
          (0.65, 1.25)]                        # Vb_tail V

_DECK = """mission007 diffpair eval
.include '{pdk}/design.ngspice'
.lib '{pdk}/sm141064.ngspice' typical
.temp 27
Vdd vdd 0 {vdd}
Vcm inp 0 {vcm}
Vcm2 inn 0 {vcm}
Vb vb 0 {vb}
XM1 d1 inp tail 0 nfet_03v3 w={win}u l={lin}u
XM2 out inn tail 0 nfet_03v3 w={win}u l={lin}u
XM3 d1 d1 vdd vdd pfet_03v3 w={wp}u l={lp}u
XM4 out d1 vdd vdd pfet_03v3 w={wp}u l={lp}u
XM5 tail vb 0 0 nfet_03v3 w={wtail}u l={ltail}u
.control
op
print v(out) v(tail) v(d1)
show m.xm1.m0 m.xm4.m0 m.xm5.m0 : id gm gds vdsat vgs vds
.endc
.end
"""

_DEVICES = {"m.xm1.m0": "n_in", "m.xm4.m0": "p_load", "m.xm5.m0": "tail"}
_KEYS = ("id", "gm", "gds", "vdsat", "vgs", "vds")


@dataclass(frozen=True)
class DiffPairTask:
    task_id: str
    id_total_target_a: float
    gm_min_s: float
    rout_min_ohm: float
    id_tol_frac: float = 0.10
    vout_lo: float = 1.0
    vout_hi: float = 2.6
    sat_margin_min_v: float = 0.10


class DiffPairEvaluator:
    """One call = one ngspice process = one counted simulator evaluation."""

    def __init__(self, timeout_s: float = 30.0) -> None:
        self.timeout_s = timeout_s
        self.sim_evals = 0

    def __call__(self, x) -> dict:
        win, lin, wp, lp = (math.exp(x[0]), math.exp(x[1]),
                            math.exp(x[2]), math.exp(x[3]))
        deck = _DECK.format(pdk=PDK_NGSPICE, vdd=VDD, vcm=VCM, vb=x[4],
                            win=win, lin=lin, wp=wp, lp=lp,
                            wtail=W_TAIL, ltail=L_TAIL)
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
        return self._parse(proc.stdout, proc.stderr, x)

    @staticmethod
    def _parse(stdout: str, stderr: str, x) -> dict:
        nodes = {}
        for name in ("out", "tail", "d1"):
            m = re.search(rf"v\({name}\)\s*=\s*([-+0-9.eE]+)", stdout)
            if not m:
                raise RuntimeError(
                    f"node v({name}) missing; stderr tail: {stderr[-300:]}")
            nodes[name] = float(m.group(1))
        # ngspice prints requested devices as columns; header order varies.
        header = None
        columns: dict[str, dict] = {}
        for line in stdout.splitlines():
            toks = line.split()
            if len(toks) >= 2 and toks[0] == "device":
                header = toks[1:]
                columns = {h: {} for h in header}
            elif header and toks and toks[0] in _KEYS \
                    and len(toks) == len(header) + 1:
                for h, v in zip(header, toks[1:]):
                    columns[h][toks[0]] = float(v)
        devs = {}
        for block_name, label in _DEVICES.items():
            found = columns.get(block_name, {})
            if len(found) != len(_KEYS):
                raise RuntimeError(
                    f"{block_name} missing quantities {found}; "
                    f"stderr tail: {stderr[-300:]}")
            devs[label] = found
        n, p, tail = devs["n_in"], devs["p_load"], devs["tail"]
        # Saturation margins from terminal voltages (sign-safe):
        # NMOS in: Vds - Vdsat; PMOS load: |Vds| - |Vdsat|; tail likewise.
        margins = {
            "n_in": (nodes["out"] - nodes["tail"]) - n["vdsat"],
            "p_load": (VDD - nodes["out"]) - abs(p["vdsat"]),
            "tail": nodes["tail"] - tail["vdsat"],
        }
        metrics = {
            "id_total_a": abs(tail["id"]),
            "id_per_side_a": abs(n["id"]),
            "gm_in_s": n["gm"],
            "rout_ohm": 1.0 / (n["gds"] + p["gds"])
            if (n["gds"] + p["gds"]) > 0 else float("inf"),
            "vout_v": nodes["out"],
            "vtail_v": nodes["tail"],
            "sat_margins_v": margins,
            "sizing": {"w_in_um": math.exp(x[0]), "l_in_um": math.exp(x[1]),
                       "w_p_um": math.exp(x[2]), "l_p_um": math.exp(x[3]),
                       "vb_tail_v": x[4]},
        }
        for k, v in metrics.items():
            if isinstance(v, float) and not math.isfinite(v):
                raise RuntimeError(f"non-finite metric {k}={v}")
        return metrics


def accept_diffpair(task: DiffPairTask, m: dict) -> dict:
    """Independent acceptance from raw metrics only."""
    checks = {
        "id_total_within_tol":
            abs(m["id_total_a"] / task.id_total_target_a - 1.0)
            <= task.id_tol_frac,
        "gm_ok": m["gm_in_s"] >= task.gm_min_s,
        "rout_ok": m["rout_ohm"] >= task.rout_min_ohm,
        "vout_in_range": task.vout_lo <= m["vout_v"] <= task.vout_hi,
        "saturation_ok": all(v >= task.sat_margin_min_v
                             for v in m["sat_margins_v"].values()),
    }
    return {"passed": all(checks.values()), "checks": checks}


def penalty_diffpair(task: DiffPairTask, m: dict) -> float:
    """Search-side objective. Acceptance never reads this."""
    p = 4.0 * math.log(m["id_total_a"] / task.id_total_target_a) ** 2
    if m["gm_in_s"] < task.gm_min_s:
        p += 2.0 * math.log(task.gm_min_s / m["gm_in_s"]) ** 2
    if m["rout_ohm"] < task.rout_min_ohm:
        p += 2.0 * math.log(task.rout_min_ohm / m["rout_ohm"]) ** 2
    if m["vout_v"] < task.vout_lo:
        p += 2.0 * (task.vout_lo - m["vout_v"]) ** 2
    if m["vout_v"] > task.vout_hi:
        p += 2.0 * (m["vout_v"] - task.vout_hi) ** 2
    for v in m["sat_margins_v"].values():
        if v < task.sat_margin_min_v:
            p += 2.0 * (task.sat_margin_min_v - v) ** 2
    area = (2 * m["sizing"]["w_in_um"] * m["sizing"]["l_in_um"]
            + 2 * m["sizing"]["w_p_um"] * m["sizing"]["l_p_um"])
    p += 0.02 * math.log(area)
    return p


def generate_diffpair_tasks(seed: int, n: int, evaluator) -> list:
    """Feasible by construction; ground truth used only to set targets."""
    rng = random.Random(seed)
    tasks = []
    for i in range(n):
        x = [rng.uniform(math.log(8), math.log(50)),
             rng.uniform(math.log(0.7), math.log(2.0)),
             rng.uniform(math.log(8), math.log(50)),
             rng.uniform(math.log(0.7), math.log(2.0)),
             rng.uniform(0.80, 1.05)]
        m = evaluator(x)
        tasks.append(DiffPairTask(
            task_id=f"diffpair-{i:02d}",
            id_total_target_a=m["id_total_a"],
            gm_min_s=0.90 * m["gm_in_s"],
            rout_min_ohm=0.80 * m["rout_ohm"]))
    return tasks
