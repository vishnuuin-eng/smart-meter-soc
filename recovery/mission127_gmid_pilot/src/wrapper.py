"""Mission127 fenced wrapper: pygmid/Mosplot only inside qualified fence.
Outside -> typed abstain (both tools silently extrapolate/clamp raw, measured).
Design band gm/ID<=15 (role fences), L 0.5-8um, Vds 0.2-3.3, Vsb=0,T27 only.
Cross-check: pygmid vs Mosplot W agreement; >5% disagreement -> abstain.
Our CP008 PCHIP log evaluator remains signoff sizing evaluator."""
import math, os
import numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache={}
def _tools(dev,corner):
    if (dev,corner) not in _cache:
        from pygmid import Lookup as PyLookup
        from mosplot.interpolation import GmIdTable
        from mosplot.table import load_lookup_table
        mos=load_lookup_table(f"{ROOT}/results/tables/gf180_mosplot.npz")
        _cache[(dev,corner)]=(PyLookup(f"{ROOT}/results/tables/{dev}_{corner}_pygmid.pkl"),
                              GmIdTable(mos,f"{dev}_{corner}",n_gmid=200,gmid_bounds=(0.5,28.0)))
    return _cache[(dev,corner)]
def size_crosscheck(dev="pfet_03v3",corner="typical",gm_s=382e-6,gm_id=12.0,L=2.0,Vds=1.0):
    if dev not in ("nfet_03v3","pfet_03v3") or corner not in ("typical","ss","ff"):
        return {"status":"abstain","reason":"unknown_device_or_corner"}
    if not all(math.isfinite(x) for x in (gm_s,gm_id,L,Vds)) or gm_s<=0:
        return {"status":"abstain","reason":"nonfinite_or_bad_gm"}
    if not 3.0<=gm_id<=15.0: return {"status":"abstain","reason":"gm_id_outside_design_band_3_15"}
    if not 0.5<=L<=8.0: return {"status":"abstain","reason":"L_out_of_range"}
    if not 0.2<=Vds<=3.3: return {"status":"abstain","reason":"Vds_out_of_range"}
    lk,mt=_tools(dev,corner); ID=gm_s/gm_id
    py_idw=float(np.squeeze(lk.lookup("ID_W",GM_ID=gm_id,L=L,VDS=Vds,VSB=0.0)))
    py_vgs=float(np.squeeze(lk.lookupVGS(GM_ID=gm_id,L=L,VDS=Vds,VSB=0.0)))
    mo=mt.lookup_scalar(L,gm_id,Vds,0.0,params=["id","vgs"])
    if not all(math.isfinite(x) and x>0 for x in (py_idw,mo["id"])):
        return {"status":"abstain","reason":"tool_nonfinite"}
    W_py,W_mo=ID/py_idw,ID/(mo["id"]/10.0)
    agree=abs(W_py-W_mo)/max(W_py,W_mo)
    if agree>0.05: return {"status":"abstain","reason":"tool_disagreement_gt5pct","W_pygmid_um":W_py,"W_mosplot_um":W_mo}
    return {"status":"ok","ID_A":ID,"W_pygmid_um":W_py,"W_mosplot_um":W_mo,
            "W_agreement_pct":100*agree,"Vgs_pygmid":py_vgs,"Vgs_mosplot":mo["vgs"],
            "note":"cross-check only; CP008 evaluator + ngspice decide"}
