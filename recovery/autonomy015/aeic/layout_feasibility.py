#!/usr/bin/env python3
"""AUTONOMY-015 layout feasibility (strengthens C06).

013 LayoutAgent did area arithmetic. This adds rectangle packing:
cells with declared W x H are shelf-packed (first-fit decreasing
height, optional 90-degree rotation) into a W x H keepout with a
routing guard, then overlap/bounds are verified geometrically and
the 013 ledger is reused for area/unproven accounting. A pack that
fits is a feasibility screen, NOT layout, DRC, or LVS. Cells without
dimensions abstain -- geometry is never invented from area alone.
"""
import math

from _reuse import agents013

A013 = agents013()


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x) and x > 0


def pack_shelves(cells, keepout_w, keepout_h, guard_frac=0.0,
                 allow_rotate=True):
    """cells: [{name,w_um,h_um}]. Returns placements + overflow list.
    Deterministic: sort by height desc, then name."""
    usable_w = keepout_w * (1.0 - guard_frac)
    usable_h = keepout_h * (1.0 - guard_frac)
    order = sorted(cells, key=lambda c: (-c["h_um"], c["name"]))
    shelves = []          # {y, height, x_cursor}
    placements, overflow = [], []
    for c in order:
        w, h = c["w_um"], c["h_um"]
        placed = False
        for sh in shelves:
            for (pw, ph, rot) in ((w, h, False), (h, w, True)):
                if not allow_rotate and rot:
                    continue
                if ph <= sh["height"] and sh["x"] + pw <= usable_w:
                    placements.append({"name": c["name"], "x": sh["x"],
                                       "y": sh["y"], "w": pw, "h": ph,
                                       "rotated": rot})
                    sh["x"] += pw
                    placed = True
                    break
            if placed:
                break
        if placed:
            continue
        y = sum(s["height"] for s in shelves)
        # new shelf: prefer orientation that fits width, shorter height
        options = [(w, h, False)] + ([(h, w, True)] if allow_rotate
                                     else [])
        options = [o for o in options if o[0] <= usable_w
                   and y + o[1] <= usable_h]
        if not options:
            overflow.append(c["name"])
            continue
        pw, ph, rot = min(options, key=lambda o: o[1])
        shelves.append({"y": y, "height": ph, "x": pw})
        placements.append({"name": c["name"], "x": 0.0, "y": y,
                           "w": pw, "h": ph, "rotated": rot})
    return {"placements": placements, "overflow": overflow,
            "usable_w_um": usable_w, "usable_h_um": usable_h,
            "used_height_um": sum(s["height"] for s in shelves)}


def check_geometry(placements, keepout_w, keepout_h):
    """Independent overlap + bounds verification of placements."""
    defects = []
    for p in placements:
        if p["x"] < 0 or p["y"] < 0 or p["x"] + p["w"] > keepout_w + 1e-9 \
                or p["y"] + p["h"] > keepout_h + 1e-9:
            defects.append(f"{p['name']} out of keepout bounds")
    for i, a in enumerate(placements):
        for b in placements[i + 1:]:
            if a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] \
                    and a["y"] < b["y"] + b["h"] \
                    and b["y"] < a["y"] + a["h"]:
                defects.append(f"overlap {a['name']} x {b['name']}")
    return defects


class LayoutFeasibilityAgent:
    """In: cells[{name,w_um,h_um,proven}], keepout_w_um, keepout_h_um,
    [guard_frac=0.1]. Out: pack + geometry check + 013 ledger."""
    name = "12_layout_feasibility"   # extends 6_layout_area_matching

    def run(self, inp):
        cells = inp.get("cells")
        kw, kh = inp.get("keepout_w_um"), inp.get("keepout_h_um")
        if not cells or not _fin(kw) or not _fin(kh):
            return A013.AgentResult(
                self.name, "ABSTAIN",
                missing=["cells + positive keepout_w_um/keepout_h_um"])
        nodim = [c.get("name") for c in cells
                 if not _fin(c.get("w_um")) or not _fin(c.get("h_um"))]
        if nodim:
            return A013.AgentResult(
                self.name, "ABSTAIN",
                missing=[f"W x H dimensions for cells {nodim}: geometry "
                         "not invented from area"])
        guard = inp.get("guard_frac", 0.10)
        if not (isinstance(guard, (int, float)) and 0 <= guard < 1):
            return A013.AgentResult(self.name, "ABSTAIN",
                                    missing=["guard_frac in [0,1)"])
        pack = pack_shelves(cells, kw, kh, guard)
        geo_defects = check_geometry(pack["placements"], kw, kh)
        ledger = A013.LayoutAgent().run({
            "cells": [{"name": c["name"],
                       "area_um2": c["w_um"] * c["h_um"],
                       "proven": bool(c.get("proven"))} for c in cells],
            "keepout_um2": kw * kh, "routing_guard_frac": guard})
        defects = list(geo_defects)
        if pack["overflow"]:
            defects.append(f"cells do not pack into {kw}x{kh}um keepout "
                           f"(guard {guard:.0%}): overflow "
                           f"{pack['overflow']}")
        # ledger FAIL on area/unproven is retained, not hidden by a pack
        defects += [d for d in ledger.defects
                    if "unproven" in d]
        q = {"keepout_um2": kw * kh,
             "cells_area_um2": sum(c["w_um"] * c["h_um"] for c in cells),
             "used_height_um": pack["used_height_um"],
             "n_placed": len(pack["placements"]),
             "n_overflow": len(pack["overflow"]),
             "ledger": ledger.quantities}
        status = "FAIL" if defects else "OK"
        return A013.AgentResult(
            self.name, status,
            outputs={"placements": pack["placements"],
                     "overflow": pack["overflow"],
                     "claim_scope": "packing screen only; not layout, "
                                    "DRC, LVS or foundry signoff"},
            quantities=q, defects=defects,
            next_step="drawn slice + Magic/netgen, then foundry DRC "
                      "(P09 blocked) before any fit claim" if not defects
            else "owner keepout decision or area reduction; no fit claim")
