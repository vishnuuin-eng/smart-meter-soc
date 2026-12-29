#!/usr/bin/env python3
"""Mission138: LibreLane config = Mission068R trial config (12 SRAM,
imem 8KB PnR-trial RTL) with Mission137 B137 floorplan:
analog envelope obstruction 2346.1x810 um at core SW, SRAM 6x2 at
M137 coords, eFuse reserve obstruction. Core offset [380,380].
No production RTL/config change."""
import re, os, json
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,"../mission068_floorplan/trial/pnr/config_trial.yaml")).read()
OFF=380.0
# B137 SRAM placements (core-relative): imem lane=col 0..3, bank=row 0..1
loc={}
for lane in range(4):
    for bank in range(2):
        loc[f"u_core.u_soc.u_imem.g_lane[{lane}].u_b{bank}"]=(OFF+313.3*lane, OFF+850+555.81*bank)
for lane,(cx,ry) in enumerate([(1253.2,850),(1566.5,850),(1253.2,1405.81),(1566.5,1405.81)]):
    loc[f"u_core.u_soc.u_dmem.g_lane[{lane}].u_lane"]=(OFF+cx, OFF+ry)
assert len(loc)==12
# replace macro locations
def repl(m):
    inst=m.group(1); x,y=loc[inst]
    return f'"{inst}":\n        location: [{x:.2f}, {y:.2f}]'
src,n=re.subn(r'"(u_core\.u_soc\.[^"]+)":\n\s+location: \[[^\]]+\]',repl,src)
assert n==12, n
# FP obstructions: analog envelope + efuse reserve
src=src.replace("FP_OBSTRUCTIONS:\n  - [380, 380, 2920, 971]",
 "FP_OBSTRUCTIONS:\n  - [380, 380, 2726.1, 1190.0]  # M137 B137 analog envelope 2346.1x810\n"
 "  - [1780.0, 2530.0, 2244.46, 2895.82]  # eFuse OTP reserve")
assert "2726.1" in src
# routing obstructions M2/M3: analog + macros (pin strip open) + efuse
obs=[]
for layer in ("Metal2","Metal3"):
    obs.append(f'  - ["{layer}", 380, 380, 2726.1, 1190.0]')
    for (x,y) in loc.values():
        obs.append(f'  - ["{layer}", {x:.2f}, {y+3:.2f}, {x+301.3:.2f}, {y+515.81:.2f}]')
    obs.append(f'  - ["{layer}", 1780.0, 2530.0, 2244.46, 2895.82]')
# replace existing ROUTING_OBSTRUCTIONS block (until next top-level key or EOF)
src=re.sub(r'ROUTING_OBSTRUCTIONS:\n(?:  - .*\n)+',
           "ROUTING_OBSTRUCTIONS:\n"+"\n".join(obs)+"\n", src)
assert src.count(chr(34)+"Metal2"+chr(34))==14
out=os.path.join(HERE,"trial/pnr/config138.yaml")
open(out,"w").write(src)
json.dump({k:v for k,v in loc.items()},open(os.path.join(HERE,"macro_locations138.json"),"w"),indent=1)
print("wrote",out,"macros",len(loc),"routing obs",len(obs))
for k,v in loc.items(): print(k,v)
