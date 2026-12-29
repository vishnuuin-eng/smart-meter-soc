#!/usr/bin/env python3
"""Mission127: pin-install pilot qualification of pygmid + Mosplot on GF180 LUT.
Original exporter/qualifier. Data: CP008 lut_raw.csv (W=10um, Vsb=0,T27, oriented +).
Holdout: CP008 240 direct-ngspice records + fresh seed 20261229 60 direct ngspice.
No upstream code copied; tools imported from pinned venv."""
import csv, json, math, os, pickle, sys, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUT = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/cp008-integration/lut")
LS=[0.5,0.7,1.0,1.4,2.0,2.8,4.0,5.6,8.0]
VDS=[0.2,0.3,0.4,0.55,0.7,1.0,1.3,1.65,2.0,2.5,3.3]
rows=list(csv.DictReader(open(f"{LUT}/data/lut_raw.csv")))
VGS=sorted({float(r["vgs_or_v"]) for r in rows})
def build(dev,corner):
    # arrays[L,VGS,VDS] oriented magnitudes, W=10um
    q={k:np.zeros((len(LS),len(VGS),len(VDS))) for k in ("ID","GM","GDS","CGG","VT","VDSAT")}
    for r in rows:
        if r["device"]!=dev or r["corner"]!=corner: continue
        i,j,k=LS.index(float(r["l_um"])),VGS.index(float(r["vgs_or_v"])),VDS.index(float(r["vds_or_v"]))
        q["ID"][i,j,k]=abs(float(r["id"])); q["GM"][i,j,k]=float(r["gm"])
        q["GDS"][i,j,k]=float(r["gds"]); q["CGG"][i,j,k]=float(r["cgg"])
        q["VT"][i,j,k]=abs(float(r["vth"])); q["VDSAT"][i,j,k]=abs(float(r["vdsat"]))
    return q

os.makedirs(f"{ROOT}/results/tables",exist_ok=True)
tables={}
for dev in ("nfet_03v3","pfet_03v3"):
    for corner in ("typical","ss","ff"):
        q=build(dev,corner); tables[(dev,corner)]=q
        # pygmid .pkl: shape (L,VGS,VDS,VSB)
        data=dict(L=np.array(LS),VGS=np.array(VGS),VDS=np.array(VDS),VSB=np.array([0.0]),
                  W=np.full(q["ID"].shape+(1,),10.0))
        for k,v in q.items(): data[k]=v[:,:,:,None]
        with open(f"{ROOT}/results/tables/{dev}_{corner}_pygmid.pkl","wb") as f: pickle.dump(data,f)
# Mosplot .npz: device_key -> axes + params shape (L,vbs,vds,vgs)
mos={}
for (dev,corner),q in tables.items():
    key=f"{dev}_{corner}"
    mos[key]=dict(length=np.array(LS),vbs=np.array([0.0]),vds=np.array(VDS),vgs=np.array(VGS),
        parameter_names=["id","gm","gds","cgg","vth","vdsat"],model_name=key,device_parameters={})
    for name,src in (("id","ID"),("gm","GM"),("gds","GDS"),("cgg","CGG"),("vth","VT"),("vdsat","VDSAT")):
        mos[key][name]=np.transpose(q[src],(0,2,1))[:,None,:,:]  # L,vbs,vds,vgs
np.savez(f"{ROOT}/results/tables/gf180_mosplot.npz",lookup_table=np.array(mos,dtype=object))

from pygmid import Lookup as PyLookup
from mosplot.interpolation import GmIdTable
from mosplot.table import load_lookup_table
py={(d,c):PyLookup(f"{ROOT}/results/tables/{d}_{c}_pygmid.pkl") for d in ("nfet_03v3","pfet_03v3") for c in ("typical","ss","ff")}
mos_loaded=load_lookup_table(f"{ROOT}/results/tables/gf180_mosplot.npz")
mt={k:GmIdTable(mos_loaded,k,n_gmid=200,gmid_bounds=(0.5,28.0)) for k in mos}

# fresh holdout direct ngspice
sys.path.insert(0,f"{LUT}/scripts")
from characterize import deck, run_deck, DEVICES, CORNERS
def fresh(n=60,seed=20261229):
    rng=np.random.default_rng(seed); recs=[]
    for i in range(n):
        dev=DEVICES[rng.integers(2)]; corner=CORNERS[rng.integers(3)]
        l=float(10**rng.uniform(np.log10(0.5),np.log10(8.0))); vds=float(rng.uniform(0.2,3.3))
        vgs=float(rng.uniform(0.35,1.95)); w=float(10**rng.uniform(np.log10(2.0),np.log10(1000.0)))
        pts,_,rc=run_deck(deck(dev,corner,round(l,4),round(vds,4),[round(vgs,4)],w_um=round(w,3)))
        assert pts, (dev,corner,l,vds,vgs,w,rc)
        q=list(pts.values())[0]; ida=abs(q["id"])
        recs.append(dict(device=dev,corner=corner,l_um=l,vds_or_v=vds,vgs_or_v=vgs,w_um=w,
            direct=dict(id_a=ida,gm_id_per_v=q["gm"]/ida,gds_id_per_v=q["gds"]/ida,
                        cgg_per_w_f_um=q["cgg"]/w,vdsat_or_v=abs(q["vdsat"])),
            saturation=bool(vds>=abs(q["vdsat"])+0.1)))
    return recs

existing=json.load(open(f"{LUT}/data/holdout.json"))["records"]
fresh_recs=fresh()
json.dump(fresh_recs,open(f"{ROOT}/results/fresh_holdout.json","w"),indent=1)

def stats(vals):
    a=np.abs(np.array([v for v in vals if v is not None and np.isfinite(v)],dtype=float))
    if len(a)==0: return dict(n=0)
    return dict(n=int(len(a)),median=float(np.median(a)),p95=float(np.percentile(a,95)),max=float(a.max()))

def evaluate(recs,label):
    e=dict(pygmid_fwd_gm_id=[],pygmid_fwd_id_w=[],pygmid_inv_vgs_mv=[],pygmid_inv_id_w=[],
           mos_id_w=[],mos_gds_id=[],mos_cgg_w=[],mos_vgs_mv=[],py_nan=0,mos_nan=0)
    t0=time.time()
    for r in recs:
        lk=py[(r["device"],r["corner"])]; d=r["direct"]
        gm_id=float(np.squeeze(lk.lookup("GM_ID",VGS=r["vgs_or_v"],L=r["l_um"],VDS=r["vds_or_v"],VSB=0.0)))
        id_w=float(np.squeeze(lk.lookup("ID_W",VGS=r["vgs_or_v"],L=r["l_um"],VDS=r["vds_or_v"],VSB=0.0)))
        # ID_W here: ID(W=10)/W(=10) = A/um
        if np.isfinite(gm_id): e["pygmid_fwd_gm_id"].append(100*(gm_id-d["gm_id_per_v"])/d["gm_id_per_v"])
        else: e["py_nan"]+=1
        if np.isfinite(id_w): e["pygmid_fwd_id_w"].append(100*(id_w-d["id_a"]/r["w_um"])/(d["id_a"]/r["w_um"]))
        vgs_inv=float(np.squeeze(lk.lookupVGS(GM_ID=d["gm_id_per_v"],L=r["l_um"],VDS=r["vds_or_v"],VSB=0.0)))
        if np.isfinite(vgs_inv): e["pygmid_inv_vgs_mv"].append(1000*(vgs_inv-r["vgs_or_v"]))
        idw_inv=float(np.squeeze(lk.lookup("ID_W",GM_ID=d["gm_id_per_v"],L=r["l_um"],VDS=r["vds_or_v"],VSB=0.0)))
        if np.isfinite(idw_inv): e["pygmid_inv_id_w"].append(100*(idw_inv-d["id_a"]/r["w_um"])/(d["id_a"]/r["w_um"]))
        m=mt[f"{r['device']}_{r['corner']}"]
        out=m.lookup_scalar(r["l_um"],d["gm_id_per_v"],r["vds_or_v"],0.0,params=["id","gds","cgg","vgs"])
        if all(np.isfinite(v) for v in out.values()):
            e["mos_id_w"].append(100*((out["id"]/10.0)-d["id_a"]/r["w_um"])/(d["id_a"]/r["w_um"]))
            e["mos_gds_id"].append(100*((out["gds"]/out["id"])-d["gds_id_per_v"])/d["gds_id_per_v"])
            e["mos_cgg_w"].append(100*((out["cgg"]/10.0)-d["cgg_per_w_f_um"])/d["cgg_per_w_f_um"])
            e["mos_vgs_mv"].append(1000*(out["vgs"]-r["vgs_or_v"]))
        else: e["mos_nan"]+=1
    dt=time.time()-t0
    sat=[r for r in recs if r.get("saturation")]
    return dict(label=label,n=len(recs),n_saturation=len(sat),wall_s=round(dt,2),
        pygmid_fwd_gm_id_pct=stats(e["pygmid_fwd_gm_id"]),pygmid_fwd_id_w_pct=stats(e["pygmid_fwd_id_w"]),
        pygmid_inv_vgs_mv=stats(e["pygmid_inv_vgs_mv"]),pygmid_inv_id_w_pct=stats(e["pygmid_inv_id_w"]),
        mosplot_id_w_pct=stats(e["mos_id_w"]),mosplot_gds_id_pct=stats(e["mos_gds_id"]),
        mosplot_cgg_w_pct=stats(e["mos_cgg_w"]),mosplot_vgs_mv=stats(e["mos_vgs_mv"]),
        pygmid_nan=e["py_nan"],mosplot_nan=e["mos_nan"])

res=[evaluate(existing,"cp008_holdout240"),evaluate(fresh_recs,"fresh_seed20261229_n60")]
# saturation-only fresh+existing combined via evaluate subset
res.append(evaluate([r for r in existing+fresh_recs if r.get("saturation")],"combined_saturation"))

# abstention / out-of-range probes (record raw behaviour; wrapper must fence)
lk=py[("pfet_03v3","typical")]
def probe(fn):
    try:
        v=fn(); return str(np.squeeze(v)) if np.size(v) else "[]empty"
    except Exception as ex: return f"EXC:{type(ex).__name__}:{ex}"
probes=dict(
 pygmid_L20=probe(lambda: lk.lookup("GM_ID",VGS=1.0,L=20.0,VDS=1.0,VSB=0.0)),
 pygmid_VGS2p5=probe(lambda: lk.lookup("GM_ID",VGS=2.5,L=2.0,VDS=1.0,VSB=0.0)),
 pygmid_GMID30_inv=probe(lambda: lk.lookupVGS(GM_ID=30.0,L=2.0,VDS=1.0,VSB=0.0)),
 mosplot_L20=probe(lambda: mt["pfet_03v3_typical"].lookup_scalar(20.0,12.0,1.0,0.0,params=["id"])["id"]),
 mosplot_GMID100=probe(lambda: mt["pfet_03v3_typical"].lookup_scalar(2.0,100.0,1.0,0.0,params=["id"])["id"]),
 mosplot_VDS10=probe(lambda: mt["pfet_03v3_typical"].lookup_scalar(2.0,12.0,10.0,0.0,params=["id"])["id"]))

# sizing A/B: pfet input gm382uS gm/id12 L2 Vds1 ID31.83uA
ID=382e-6/12
py_idw=float(np.squeeze(lk.lookup("ID_W",GM_ID=12.0,L=2.0,VDS=1.0,VSB=0.0)))
py_vgs=float(np.squeeze(lk.lookupVGS(GM_ID=12.0,L=2.0,VDS=1.0,VSB=0.0)))
mos_out=mt["pfet_03v3_typical"].lookup_scalar(2.0,12.0,1.0,0.0,params=["id","vgs","gds","cgg"])
sizing=dict(ID_A=ID,pygmid_W_um=ID/py_idw,pygmid_Vgs=py_vgs,
            mosplot_W_um=ID/(mos_out["id"]/10.0),mosplot_Vgs=mos_out["vgs"],
            mission126_our_W_typ_um=214.9,mission126_our_W_ss_um=238.3)
# timing
t0=time.time()
for _ in range(200): mt["pfet_03v3_typical"].lookup_scalar(2.0,12.0,1.0,0.0,params=["id","vgs"])
mos_us=(time.time()-t0)/200*1e6
t0=time.time()
for _ in range(50): lk.lookup("ID_W",GM_ID=12.0,L=2.0,VDS=1.0,VSB=0.0)
py_ms=(time.time()-t0)/50*1e3

out=dict(pins=dict(pygmid="a9563980b30b84abbaf7870df05ee02aaa798654",
                   mosplot="6c4c5e164295c60a8b996f9dff8a79c64456ddaf"),
         results=res,probes=probes,sizing_AB=sizing,
         timing=dict(mosplot_lookup_scalar_us=mos_us,pygmid_lookup_ms=py_ms))
json.dump(out,open(f"{ROOT}/results/qualify.json","w"),indent=1)
print(json.dumps(out,indent=1))
