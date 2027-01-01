#!/usr/bin/env python3
"""Mission171 audit on merged GDS: die density coverage per layer,
analog circuit-stub overlap vs digital geometry in spill zones."""
import json
import klayout.db as db
M171 = "/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission171_die_integration"
ly = db.Layout(); ly.read(f"{M171}/chip171_merged.gds")
top = ly.cell("CHIP171")
DIE = 3300.0*3300.0
LAY = {"COMP":22,"POLY":30,"M1":34,"M2":36,"M3":42,"M4":46,"M5":81}
res = {"density_die_pct": {}, "density_core_pct": {}}
core = db.Region(db.Box(380000,380000,2920000,2920000))
for name, lay in LAY.items():
    tot = db.Region()
    for dt in (0,4):
        li = ly.find_layer(lay, dt)
        if li is None: continue
        r = db.Region(); r.insert(top.begin_shapes_rec(li)); tot += r
    tot = tot.merged()
    res["density_die_pct"][name] = round(tot.area()/1e6/DIE*100, 2)
    res["density_core_pct"][name] = round((tot & core).area()/1e6/(2540.0*2540.0)*100, 2)
    print(name, res["density_die_pct"][name], res["density_core_pct"][name], flush=True)

# analog circuit geometry (dt0, ANALOG170F recursive) in spill zones vs rest-of-chip
ana = ly.cell("ANALOG170F")
spill_e = db.Region(db.Box(2726000, 0, 3300000, 3300000))       # die x>2726
spill_n = db.Region(db.Box(0, 1190000, 2726000, 3300000))       # die y>1190, x<2726
spill_s = db.Region(db.Box(0, 0, 3300000, 380000))              # pad ring south
res["analog_circuit_spill_um2"] = {}
for name, lay in LAY.items():
    li = ly.find_layer(lay, 0)
    if li is None: continue
    r = db.Region(); r.insert(ana.begin_shapes_rec(li)); r = r.merged()
    r = r.transformed(db.Trans(380000, 380000))
    res["analog_circuit_spill_um2"][name] = {
        "east": round((r & spill_e).area()/1e6,1),
        "north": round((r & spill_n).area()/1e6,1),
        "south_padring": round((r & spill_s).area()/1e6,1)}
print(json.dumps(res, indent=1))
json.dump(res, open(f"{M171}/audit171.json","w"), indent=1)
