#!/usr/bin/env python3
"""Mission136 symmetry-constrained repack search for BG134_X2 blocks.
Blocks byte-identical, A/B mirror pairs, NOTCH on centre axis.
Models: (1) symmetric shelf rows (pairs + optional centre NOTCH per row,
any row order/partition), (2) symmetric column stacks (per-side stack +
centre NOTCH column / NOTCH top-or-bottom shelf), (3) shelf with 90deg
rotation allowed (geometry only). Gap/channel allowances matched to
134 (gap7, ch10.5/15 avg -> use 12.75 between rows, margins 5/9/13)
and to the 136 squeeze (gap4, ch avg 11.2, margins 5/7.6/10.2).
Escape/adjacency rules (from gen134 routing):
 R1 CONST bottom row (16 trim escapes south), R2 NOTCH bottom row
 (19 clock/out escapes south), R3 PTAT top row (12 trim escapes north),
 R4 AUX above CORE adjacent rows (11 core<->aux nets/side in ch2),
 R5 CORE not top row (bias/clock escapes north cross AUX cap zone on
 M3 -- proven only for AUX directly above), R6 PTAT adjacent AUX or
 CORE row (pg/vbc/vref), R7 CONST adjacent NOTCH row (vrefA/B).
A layout violating R1-R3 forces escapes across foreign blocks (M5 over
MIM cap plates = shorts in AUX/NOTCH cap zones; over CORE/DAC spine
columns unproven). Report best unconstrained vs best rule-compliant.
"""
import itertools, json, pathlib
B = {"CORE": (409.8, 238.6), "AUX": (266.0, 202.4),
     "CONST": (241.13, 309.3), "PTAT": (221.74, 146.68),
     "NOTCH": (386.48, 296.72)}
PAIRS = ["CORE", "AUX", "CONST", "PTAT"]

def shelf(gap, ch, mx, mbot, mtop, rot=False):
    """All symmetric shelf layouts. Row = subset of pairs + opt NOTCH."""
    items = PAIRS + ["NOTCH"]
    results = []
    # set partitions of items into rows (Bell, small)
    def partitions(s):
        if not s: yield []; return
        first, rest = s[0], s[1:]
        for part in partitions(rest):
            for i in range(len(part)):
                yield part[:i] + [[first] + part[i]] + part[i+1:]
            yield [[first]] + part
    for rows in partitions(items):
        for order in itertools.permutations(rows):
            # rotation choices per pair-type (both sides same)
            rot_opts = itertools.product([0, 1], repeat=5) if rot else [(0,)*5]
            for ro in rot_opts:
                dims = {}
                for k, r in zip(items, ro):
                    w, h = B[k]; dims[k] = (h, w) if r else (w, h)
                widths, heights = [], []
                for row in order:
                    w = sum((2 if k != "NOTCH" else 1) * dims[k][0]
                            for k in row)
                    w += gap * (sum(2 if k != "NOTCH" else 1
                                    for k in row) - 1)
                    widths.append(w)
                    heights.append(max(dims[k][1] for k in row))
                W = max(widths) + 2 * mx
                H = sum(heights) + ch * (len(order) - 1) + mbot + mtop
                # rule check
                row_of = {}
                for i, row in enumerate(order):
                    for k in row: row_of[k] = i
                n = len(order)
                rules = dict(
                    R1_const_bottom=row_of["CONST"] == 0,
                    R2_notch_bottom=row_of["NOTCH"] == 0,
                    R3_ptat_top=row_of["PTAT"] == n - 1,
                    R4_aux_above_core=row_of["AUX"] == row_of["CORE"] + 1,
                    R5_core_not_top=row_of["CORE"] < n - 1,
                    R6_ptat_adj=abs(row_of["PTAT"] - row_of["AUX"]) <= 1 or
                                abs(row_of["PTAT"] - row_of["CORE"]) <= 1,
                    R7_const_notch_adj=abs(row_of["CONST"] -
                                           row_of["NOTCH"]) <= 1)
                results.append(dict(
                    area=round(W * H), W=round(W, 1), H=round(H, 1),
                    rows=["+".join(r) for r in order],
                    rot=[k for k, r in zip(items, ro) if r],
                    rules=rules, n_rules=sum(rules.values())))
    results.sort(key=lambda r: r["area"])
    return results

def columns(gap, ch, mx, mbot, mtop):
    """Per-side vertical stack of all 4 pairs + centre NOTCH column,
    or NOTCH as bottom/top shelf over/under the two stacks."""
    out = []
    for order in itertools.permutations(PAIRS):
        sw = max(B[k][0] for k in PAIRS)
        sh = sum(B[k][1] for k in PAIRS) + ch * 3
        for mode in ("centre_col", "notch_bottom", "notch_top"):
            if mode == "centre_col":
                W = 2 * sw + B["NOTCH"][0] + 2 * gap + 2 * mx
                H = max(sh, B["NOTCH"][1]) + mbot + mtop
            else:
                W = max(2 * sw + gap, B["NOTCH"][0]) + 2 * mx
                H = sh + B["NOTCH"][1] + ch + mbot + mtop
            out.append(dict(area=round(W * H), W=round(W, 1),
                            H=round(H, 1), mode=mode,
                            stack=list(order)))
    return sorted(out, key=lambda r: r["area"])

for label, args in [("134 allowances", (7, 12.75, 5, 9, 13)),
                    ("136 squeeze allowances", (4, 11.2, 5, 7.6, 10.2))]:
    res = shelf(*args)
    comp = [r for r in res if r["n_rules"] == 7]
    print(f"\n== shelf, {label}: {len(res)} layouts")
    print("best unconstrained:", json.dumps(res[0]))
    print("best >=6 rules:   ",
          json.dumps([r for r in res if r["n_rules"] >= 6][0]))
    print("best all-7-rules:  ", json.dumps(comp[0]))
    print("distinct all-7 row-orders:",
          sorted(set(tuple(r["rows"]) for r in comp)))
    col = columns(*args)
    print("best column stack: ", json.dumps(col[0]))

res_rot = shelf(4, 11.2, 5, 7.6, 10.2, rot=True)
print("\n== shelf+90deg rotation (136 allowances), geometry only")
print("best unconstrained:", json.dumps(res_rot[0]))
print("best all-7-rules:  ",
      json.dumps([r for r in res_rot if r["n_rules"] == 7][0]))
pathlib.Path(__file__).with_name("search136.json").write_text(json.dumps(
    dict(shelf134_best=shelf(7, 12.75, 5, 9, 13)[0],
         note="full search rerun via search136.py"), indent=1))
print("\n134 actual: 1004.9x796.5 = 800392 (bbox, guard-inset)")
