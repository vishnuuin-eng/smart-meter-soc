"""Mission126 integration layer (original code, no upstream code copied).

Interfaces inspired by audited repos, implemented on our GF180 LUT:
- pygmid-style: Lookup(device).lookup(quantity, gm_id=..., L=..., Vds=...)
- Mosplot-style: residual-equation sizing (spec -> gm -> ID -> W) multicorner
- AMPIC/OPERA-style: per-role gm/ID contract, few knobs, abstain outside fence
Backend: CP008 Gf180GmIdLut (40,986 pts, abstention contract preserved).
"""
import importlib.util, math, os
LUT_EVAL = os.environ.get("GF180_LUT_EVAL",
  os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/cp008-integration/lut/scripts/lut_eval.py"))
def _load():
    spec = importlib.util.spec_from_file_location("lut_eval", LUT_EVAL)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
_mod = _load()
class Lookup:
    """pygmid-like lookup over GF180 LUT. Returns dict or abstain dict."""
    _shared=None
    def __init__(self, device="pfet_03v3", corner="typical"):
        if Lookup._shared is None: Lookup._shared=_mod.Gf180GmIdLut()
        self.device, self.corner, self.lut = device, corner, Lookup._shared
    def lookup(self, gm_id=None, L=2.0, Vds=1.0, Vgs=None, ID=None):
        if gm_id is not None:
            return self.lut.inverse_gm_id(self.device, self.corner,
                gm_id_target_per_v=gm_id, l_um=L, vds_or_v=Vds, id_target_a=ID)
        return self.lut.predict(self.device, self.corner, l_um=L,
            vds_or_v=Vds, vgs_or_v=Vgs)
# AMPIC-style role defaults: (gm/ID range, L range um) - fence, not answer
ROLE_FENCE = {"input":(10,20,1.0,8.0),"cascode":(8,15,1.0,4.0),
  "mirror":(5,12,2.0,8.0),"tail":(8,15,2.0,8.0),"load":(5,12,1.0,4.0)}
def size_role(role, gm_s, gm_id, L, Vds, device="pfet_03v3", corners=("typical","ss","ff")):
    """Mosplot-style residual sizing: ID=gm/(gm/ID); W from LUT inverse per corner.
    Returns per-corner W/Vgs/Vdsat or abstain. ngspice must verify candidate."""
    if role not in ROLE_FENCE: return {"status":"abstain","reason":"unknown_role"}
    lo,hi,llo,lhi = ROLE_FENCE[role]
    if not lo<=gm_id<=hi: return {"status":"abstain","reason":"gm_id_outside_role_fence"}
    if not llo<=L<=lhi: return {"status":"abstain","reason":"L_outside_role_fence"}
    if not (math.isfinite(gm_s) and gm_s>0): return {"status":"abstain","reason":"bad_gm"}
    ID = gm_s/gm_id; out={}
    for c in corners:
        r = Lookup(device,c).lookup(gm_id=gm_id,L=L,Vds=Vds,ID=ID)
        if r["status"]!="ok": return {"status":"abstain","reason":r.get("reason"),"corner":c}
        v=r["values"]; out[c]=dict(W_um=v["w_um_for_id_target"],Vgs=v["vgs_or_v"],
            Vdsat=v["vdsat_or_v"],gain=v.get("intrinsic_gain"))
    # multicorner W must cover worst corner
    out["W_um_design"]=max(v["W_um"] for k,v in out.items() if isinstance(v,dict))
    out.update(status="ok",role=role,ID_A=ID,gm_S=gm_s,gm_id=gm_id,L_um=L)
    return out
def finger_plan(W_um, finger_max=10.0, unit=None):
    """Layout-agent bridge: unit fingers/multipliers, finger<=10um (model bin)."""
    if unit: m=max(1,round(W_um/unit)); return dict(m=m,finger_um=unit,W_um=m*unit)
    m=max(1,math.ceil(W_um/finger_max)); return dict(m=m,finger_um=W_um/m,W_um=W_um)
