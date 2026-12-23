#!/usr/bin/env python3
"""AUTONOMY-015 topology agent (strengthens C02).

013 ranked caller-supplied metrics. This screens declared topologies
for physical feasibility first -- headroom stack vs supply, output
swing window, branch-current power proxy, excursion vs rating -- and
only then ranks survivors by reusing 013 ArchitectureRankingAgent.
Hard-failed topologies are excluded with reason, never ranked back in.
UNKNOWN rating with over-supply excursion = excluded (R10a lesson),
not assumed safe. Screening only: survivors are candidates to
simulate, not designs.
"""
import math

from _reuse import agents013

A013 = agents013()


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


class TopologyAgent:
    """In: supply_v, topologies[{name, stack_vdsat_v:[...] (series
    headroom consumers), vout_min_v, vout_max_v, branch_currents_a:[...],
    area_um2, excursion_v (max terminal), rating_v|None,
    basis: 'real_mos'|'ideal_elements'}],
    weights {metric:(w,'min'|'max')} over power_mw/area_um2/swing_v/
    headroom_margin_v. Optional required_swing_v.
    Out: per-topology feasibility + ranking of survivors."""
    name = "11_topology_screen"   # extends 2_architecture_ranking

    def run(self, inp):
        if not _fin(inp.get("supply_v")) or not inp.get("topologies"):
            return A013.AgentResult(
                self.name, "ABSTAIN",
                missing=["supply_v and non-empty topologies"],
                next_step="declare topologies; none invented")
        supply = inp["supply_v"]
        weights = inp.get("weights") or {
            "power_mw": (1.0, "min"), "area_um2": (1.0, "min"),
            "swing_v": (1.0, "max"), "headroom_margin_v": (0.5, "max")}
        screened, candidates = [], []
        for t in inp["topologies"]:
            reasons, missing = [], []
            stack = t.get("stack_vdsat_v")
            if not stack or not all(_fin(v) and v >= 0 for v in stack):
                missing.append("stack_vdsat_v (series Vdsat list)")
                stack_sum = None
            else:
                stack_sum = sum(stack)
            vmin, vmax = t.get("vout_min_v"), t.get("vout_max_v")
            if not (_fin(vmin) and _fin(vmax)) or vmax <= vmin:
                missing.append("valid vout_min_v < vout_max_v")
            currents = t.get("branch_currents_a")
            if not currents or not all(_fin(i) and i >= 0
                                       for i in currents):
                missing.append("branch_currents_a")
            if not _fin(t.get("area_um2")):
                missing.append("area_um2")
            swing = (vmax - vmin) if (_fin(vmin) and _fin(vmax)) else None
            margin = (supply - stack_sum) if stack_sum is not None \
                else None
            if margin is not None and margin < 0:
                reasons.append(
                    f"headroom stack {stack_sum:.3f}V exceeds supply "
                    f"{supply:.3f}V by {-margin:.3f}V: devices cannot "
                    "all saturate")
            if _fin(inp.get("required_swing_v")) and swing is not None \
                    and swing < inp["required_swing_v"]:
                reasons.append(f"swing {swing:.3f}V < required "
                               f"{inp['required_swing_v']:.3f}V")
            exc, rating = t.get("excursion_v"), t.get("rating_v")
            if _fin(exc) and exc > supply:
                if not _fin(rating):
                    reasons.append(
                        f"excursion {exc:.3f}V > supply {supply:.3f}V "
                        "with rating UNKNOWN: excluded until "
                        "dispositioned (R10a)")
                elif exc > rating:
                    reasons.append(f"excursion {exc:.3f}V exceeds rating "
                                   f"{rating:.3f}V")
            if t.get("basis") == "ideal_elements":
                reasons.append("ideal-element basis: screen only, cannot "
                               "win a topology selection (013 lesson)")
            power_mw = (supply * sum(currents) * 1e3
                        if currents and all(_fin(i) for i in currents)
                        else None)
            rec = {"name": t.get("name"), "stack_v": stack_sum,
                   "headroom_margin_v": margin, "swing_v": swing,
                   "power_mw": power_mw, "area_um2": t.get("area_um2"),
                   "excluded_reasons": reasons, "missing": missing}
            screened.append(rec)
            candidates.append({
                "name": t.get("name"),
                "hard_fail": bool(reasons or missing),
                "hard_fail_reason": "; ".join(reasons + missing),
                "metrics": {"power_mw": power_mw,
                            "area_um2": t.get("area_um2"),
                            "swing_v": swing,
                            "headroom_margin_v": margin}})
        ranking = A013.ArchitectureRankingAgent().run(
            {"candidates": candidates, "weights": weights})
        status = "OK" if ranking.status == "OK" else "ABSTAIN"
        return A013.AgentResult(
            self.name, status,
            outputs={"screened": screened,
                     "ranking": ranking.outputs,
                     "excluded": ranking.outputs.get("excluded", [])},
            quantities={"n_topologies": len(screened),
                        "n_survivors": ranking.quantities.get(
                            "n_eligible", 0)},
            missing=ranking.missing,
            next_step="simulate survivors across corners/MC; topology "
                      "screen != qualification")
