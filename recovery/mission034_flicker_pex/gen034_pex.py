import pathlib, re
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"
(OUT/"decks").mkdir(exist_ok=True); (OUT/"raw").mkdir(exist_ok=True); (OUT/"logs").mkdir(exist_ok=True)

BIASMATCH=[("Xota inp out out vdd 0 pb_tail pb_fold nb_cascn",
 "Ipb_t pb_tail_in 0 24u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\nInb_f 0 pb_fold_in 20.73u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2\nXota inp out out vdd 0 pb_tail_in pb_fold_in nb_cascn")]

def caplines(mode, cf):
    # cf in farads, formatted
    v=f"{cf*1e15:g}f"
    if mode=="nd1": return f"Cpar1 nd1c vss {v}\n"
    if mode=="nd2": return f"Cpar2 nd2c vss {v}\n"
    if mode=="both": return f"Cpar1 nd1c vss {v}\nCpar2 nd2c vss {v}\n"
    if mode=="out": return f"Cparout out vss {v}\n"
    raise ValueError(mode)

def insert_caps(t, mode, cf):
    if cf==0: return t
    assert ".ends ota_chop" in t
    return t.replace(".ends ota_chop", caplines(mode,cf)+".ends ota_chop",1)

# --- AC parasitic sweep: biasmatch (true SC bias) + Cl=3p (mission033 PM fix), core125 ---
vals=[10e-15,30e-15,100e-15,300e-15,1e-12]
names=[]
for corner in ["tt27","ss105","ff105"]:
    src=(BASE/f"mission030_sim/decks/ac_core125_{corner}_fnoicor1.spice").read_text()
    cases=[("base",0)]+[(m,c) for m in ["nd1","nd2","both","out"] for c in vals]
    for mode,cf in cases:
        name=f"ac_{corner}_{mode}{int(cf*1e15)}f" if cf else f"ac_{corner}_base"
        t=src
        for a,b in BIASMATCH:
            assert a in t; t=t.replace(a,b,1)
        assert "Cl out 0 1p" in t; t=t.replace("Cl out 0 1p","Cl out 0 3p",1)
        t=insert_caps(t,mode,cf)
        t=re.sub(r"write \S+",f"write {OUT}/raw/{name}_ac.raw",t)
        t=t.replace("v(out) v(inp)","v(out) v(inp) v(xota.nd1c) v(xota.nd2c) v(xota.na)")
        (OUT/f"decks/{name}.spice").write_text(t); names.append(name)
print("ac decks",len(names))

# --- D tran parasitic: mission033 tran_cl3 decks (SC+chop, Cl=3p) ---
names2=[]
for corner in ["ss105","tt27"]:
    src=(BASE/f"mission033_pm_flicker/decks/tran_cl3_{corner}.spice").read_text()
    cases=[("base",0),("both",100e-15),("both",300e-15),("both",1e-12),
           ("out",300e-15),("out",1e-12),("nd1",300e-15)]
    for mode,cf in cases:
        name=f"d_{corner}_{mode}{int(cf*1e15)}f" if cf else f"d_{corner}_base"
        t=insert_caps(src,mode,cf)
        t=re.sub(r"write \S+",f"write {OUT}/raw/{name}.raw",t)
        # keep only needed vars to shrink raw
        t=re.sub(r"(write \S+).*",r"\1 i(vdd) v(out)",t)
        (OUT/f"decks/{name}.spice").write_text(t); names2.append(name)
print("d decks",len(names2))
(OUT/"deck_list.txt").write_text("\n".join(names+names2)+"\n")
