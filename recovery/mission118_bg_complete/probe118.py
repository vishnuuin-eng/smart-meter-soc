#!/usr/bin/env python3
"""Stdlib probe: verify Mission118 info arithmetic + files + verdicts."""
import json, pathlib, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond
info = json.loads((M/"info118_integration.json").read_text())
chk("placement area", abs(info["width_um"]*info["height_um"]-info["placement_area_um2"]) < 2)
chk("block sum", sum(b["area_um2"] for b in info["blocks"]) == info["block_sum_um2"])
chk("9 blocks", len(info["blocks"]) == 9)
chk("117 alloc", info["mission117_bg_alloc_um2"] == 327590)
chk("ratio>2.7", info["placement_area_um2"]/info["mission117_bg_alloc_um2"] > 2.7)
for f in ["bg118_complete_x2_placement.gds","bg118_complete_nofill.png",
          "bg118_floorplan_outline.png","REPORT.md","integrate118.py","draw118.py",
          "aux/bg118_aux.gds","dac/bg118_dac.gds","notchbuf/bg118_notchbuf.gds"]:
    chk(f, (M/f).exists() and (M/f).stat().st_size > 0)
for f in ["aux/lvs_aux.log","dac/lvs_const.log","dac/lvs_ptat.log","notchbuf/lvs.log"]:
    chk("LVS match "+f, "Netlists match" in (M/f).read_text(errors="ignore"))
print("PROBE PASS" if ok else "PROBE FAIL")
sys.exit(0 if ok else 1)
