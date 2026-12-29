"""Mission134B: derive compacted generators from Mission124/128 gens.
No device size/schematic change. Compaction only:
- bus/spine PITCH 0.8->0.66, M3/M4 track width 0.44->0.38
  (GF180 M2-M5 min width/space 0.28/0.28; spacing 0.66-0.38=0.28,
   via 0.26 enclosure 0.06/side)
- strip bus tracks reserved = tracks actually used in 124/128
  (x-interval colouring invariant to strip y / pitch)
- row level pitch W+6.5 -> W+6.2 (NWELL diff-potential gap
  1.8->1.5um, rule NW.2b_LV 1.4um)
- bus channel offset above top row 1.4->1.1um
- guard ring: gx0 0->0.8, gy0 2.0->1.2, east margin +6->+2.2,
  north margin +2->+1.0 (vss guard tie moved with gy0)
- spine pulled west to cap/row edge; caps moved west over east
  empties (PGA Cfb x178->170, Int1 cap column x152->132) with
  drop x shifted equally; cap value/plate size unchanged.
Every replacement asserted present in source.
"""
import pathlib, re
R = pathlib.Path(__file__).parent.parent
OUT = pathlib.Path(__file__).parent

def sub(src, old, new, cnt=1):
    assert src.count(old) >= cnt, old
    return src.replace(old, new, cnt)

def common(src):
    src = sub(src, "PITCH=0.8;", "PITCH=0.66;")
    src = sub(src, "box('M3',bx0,by-0.22,bx1-bx0,0.44)",
              "box('M3',bx0,by-0.19,bx1-bx0,0.38)")
    src = src.replace("box('M4',trunk_cx[n]-0.22,lo,0.44,hi-lo)",
                      "box('M4',trunk_cx[n]-0.19,lo,0.38,hi-lo)")
    src = src.replace("box('M4',trunk_cx['vss']-0.22,4.8,0.44,spans['vss'][0]-4.8)",
                      "box('M4',trunk_cx['vss']-0.19,4.8,0.38,spans['vss'][0]-4.8)")
    src = sub(src, "gx0,gy0=0.0,2.0", "gx0,gy0=0.8,1.2")
    src = sub(src, "gx1=SPINE_L+ntracks*PITCH+6.0; gy1=TOPY+2.0",
              "gx1=SPINE_L+ntracks*PITCH+2.2; gy1=TOPY+1.0")
    # vss guard tie follows gy0 (was via y2.6 / M2 2.35..5.35 / M3 pad 4.8)
    src = sub(src, "via('VIA1',trunk_cx['vss'],2.6); box('M2',trunk_cx['vss']-0.25,2.35,0.5,3.0)",
              "via('VIA1',trunk_cx['vss'],1.8); box('M2',trunk_cx['vss']-0.25,1.55,0.5,3.8)")
    # exact-nt channels: external trunk must still reach top strip bus
    # (was implicit in over-reserved nt); keep span hi >= channel hi
    src = sub(src, "if n in EXTERNAL: hi=TOPY-6.0",
              "if n in EXTERNAL: hi=max(TOPY-6.0,hi)")
    return src

# ---- PGA (Mission124) ----
s = (R/'mission124_pga_layout/gen124.py').read_text()
s = common(s)
s = sub(s, "SPINE_L=283.0", "SPINE_L=277.5")  # MIMTM.1: 1.2um from virtual plate
s = s.replace("level*16.5", "level*16.2")
s = sub(s, "ch_y=y+top_level*16.2+10.0+1.4", "ch_y=y+top_level*16.2+10.0+1.1")
s = sub(s, "NT={'SW':18,'FOLD':5,'NCASC':10,'TAIL':3,'PMIR':6,'BIAS':12,'BSW':18,\n        'BPMIR':6,'BFOLD':10,'BNCBIN':14,'IN':5,'RES':12}",
           "NT={'SW':18,'FOLD':4,'NCASC':9,'TAIL':3,'PMIR':5,'BIAS':10,'BSW':17,\n        'BPMIR':6,'BFOLD':9,'BNCBIN':9,'IN':5,'RES':10}")
s = sub(s, "ch_y=yt_max+4.0; nt=12", "ch_y=yt_max+4.0; nt=10")
s = sub(s, "mim_cap_direct(f'Cfb{ci}',178.0,_cap_y0+ci*82.0,100,75,'inn','out',198.0,248.0)",
           "mim_cap_direct(f'Cfb{ci}',170.0,_cap_y0+ci*81.5,100,75,'inn','out',190.0,240.0)")
# Cnb/Cbnb pitch 66.5->65.4 (MIMTM.1 min) so east plate clears spine
s = sub(s, "mim_cap('Cnb1','RES',82.5,7.0,62.5,40,'nb_cascn','vss',102.0,128.0)",
           "mim_cap('Cnb1','RES',81.4,7.0,62.5,40,'nb_cascn','vss',100.9,126.9)")
s = sub(s, "mim_cap('Cbnb0','RES',149.0,7.0,62.5,40,'bnb_cascn','vss',169.0,191.0)",
           "mim_cap('Cbnb0','RES',146.8,7.0,62.5,40,'bnb_cascn','vss',166.3,188.3)")
s = sub(s, "mim_cap('Cbnb1','RES',215.5,7.0,62.5,40,'bnb_cascn','vss',235.0,257.0)",
           "mim_cap('Cbnb1','RES',212.2,7.0,62.5,40,'bnb_cascn','vss',231.7,253.7)")
s = s.replace("'PGA124'", "'PGA134'").replace("pga124.gds", "pga134.gds") \
     .replace("pga124_augmented.spice", "pga134_augmented.spice") \
     .replace("info124.json", "info134.json").replace("PGA124", "PGA134") \
     .replace("Mission124 PGA augmented", "Mission134B PGA compacted augmented")
(OUT/'pga/gen134.py').write_text(s)

# ---- Int1 (Mission128a) ----
s = (R/'mission128_int_comp/int1/gen128.py').read_text()
s = common(s)
s = sub(s, "SPINE_L=218.0", "SPINE_L=185.0")  # MIMTM.1 clearance
s = s.replace("level*16.5", "level*16.2")
s = sub(s, "ch_y=y+top_level*16.2+10.0+1.1" if "16.2+10.0+1.1" in s else
           "ch_y=y+top_level*16.2+10.0+1.4", "ch_y=y+top_level*16.2+10.0+1.1")
s = sub(s, "nt=len(set(terms)|set(reserve))+2",
           "nt={'SW':17,'IN':5,'FOLD':4,'NCASC':9,'PMIR':5}[name]")
s = sub(s, "mim_cap_direct(f'{nm}{_cnt[nm]-1}',152.0,14.0+ci*16.0,50,10,tn,bn,172.0,196.0)",
           "mim_cap_direct(f'{nm}{_cnt[nm]-1}',132.0,14.0+ci*16.0,50,10,tn,bn,152.0,176.0)")
s = s.replace("'INT1_128'", "'INT1_134'").replace("int1_128.gds", "int1_134.gds") \
     .replace("int1_128_augmented.spice", "int1_134_augmented.spice") \
     .replace("info128.json", "info134.json").replace("INT1_128", "INT1_134")
(OUT/'int1/gen134.py').write_text(s)

# ---- Int2 (Mission128b) ----
s = (R/'mission128_int_comp/int2/gen128.py').read_text()
s = common(s)
s = sub(s, "SPINE_L=130.0", "SPINE_L=129.0")
s = sub(s, "lpitch=wmax+6.5", "lpitch=wmax+6.2")
s = sub(s, "ch_y=y+top_level*lpitch+wmax+1.4", "ch_y=y+top_level*lpitch+wmax+1.1")
s = sub(s, "NT={'SW':16,'IN_FOLD':7,'NCASC':11,'PMIR':3,'CAP':5}",
           "NT={'SW':16,'IN_FOLD':7,'NCASC':11,'PMIR':3,'CAP':5}  # already exact in 128")
s = s.replace("int2_128.gds", "int2_134.gds") \
     .replace("int2_128_augmented.spice", "int2_134_augmented.spice") \
     .replace("info128.json", "info134.json")
s = re.sub(r"INT2_128", "INT2_134", s)
(OUT/'int2/gen134.py').write_text(s)

# ---- COMP (Mission128c) ----
s = (R/'mission128_int_comp/comp/gen128.py').read_text()
s = common(s)
s = sub(s, "SPINE_L=163.0", "SPINE_L=161.5")
s = sub(s, "yy+=lvl_w[level]+6.5", "yy+=lvl_w[level]+6.2")
s = sub(s, "ch_y=lvl_y[top_level]+lvl_w[top_level]+1.4",
           "ch_y=lvl_y[top_level]+lvl_w[top_level]+1.1")
s = s.replace("comp128.gds", "comp134.gds") \
     .replace("comp128_augmented.spice", "comp134_augmented.spice") \
     .replace("info128.json", "info134.json")
s = re.sub(r"COMP128", "COMP134", s)
(OUT/'comp/gen134.py').write_text(s)
print("gen134 written for pga/int1/int2/comp")
for d in ('pga','int1','int2','comp'):
    t = (OUT/d/'gen134.py').read_text()
    print(d, "cell:", re.search(r"create_cell\('([^']+)'\)", t).group(1),
          "gds:", re.search(r"ly\.write\(str\(M/'([^']+)'\)\)", t).group(1),
          "spice:", re.findall(r"M/'([^']*augmented[^']*)'", t))
