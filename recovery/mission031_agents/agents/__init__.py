"""AEIC reimagined schematic+layout agents (Mission031). Stdlib only, no proprietary PDK.
Each agent: decide(ctx)->dict with options quantified, choice, evidence label, falsifier.
Agents propose; tools/audit dispose. No agent certifies its own work."""
import math, json
def _r(name, options, choice, label="[E]", falsifier=""):
    return {"agent":name,"options":options,"choice":choice,"evidence":label,"falsifier":falsifier}

class SpecAgent:
    def decide(self,c): return _r("spec",[{"temp_max_C":105},{"temp_max_C":125}],105,"[M owner]","owner revises spec")
class TopologyAgent:
    def decide(self,c):
        # folded cascode headroom: supply - stack Vdsat
        stack=c.get("vdsat_stack_V",1.2); vdd=c.get("vdd",3.3)
        return _r("topology",[{"topo":"folded_cascode","swing_margin_V":round(vdd-stack,3)},{"topo":"telescopic","swing_margin_V":round(vdd-stack-0.6,3)}],"folded_cascode",falsifier="OP saturation margin <=0")
class SizingAgent:
    """Unit fingers: Wunit=10um, L in {0.5,2,4,8}, integer fingers, ratio preserved."""
    def decide(self,c):
        out=[]
        for d in c["devices"]:
            f=max(1,round(d["W"]/10)); L=min([0.5,2,4,8],key=lambda x:abs(x-d["L"]))
            out.append({**d,"fingers":f,"clean_W":f*10,"clean_L":L,"WL":f*10*L,"ratio":round(f*10/L,3)})
        return _r("sizing",out,"unit_fingers",falsifier="sim D/PM worse than core (Mission030 clean hot D worse)")
class NoiseMismatchAgent:
    def decide(self,c):
        rows=[]
        for d in c["devices"]:
            wl=d["clean_W"]*d["clean_L"] if "clean_W" in d else d["W"]*d["L"]
            rows.append({"name":d["name"],"WL":wl,"flicker_rel":round(1000/wl,3),"sigma_rel":round(1/math.sqrt(wl),4)})
        rows.sort(key=lambda r:-r["flicker_rel"])
        return _r("noise_mismatch",rows,rows[0]["name"]+" dominant flicker",falsifier="chopped-noise sim")
class SimulationAgent:
    def decide(self,c): return _r("simulation",[{"plan":"OP/AC/settling/noise/PVT/MC -40..105C"}], "plan",falsifier="rc!=0 or gate fail")
class FloorplanAgent:
    """Signal-flow W->E, frame is output."""
    def decide(self,c):
        blocks=c.get("blocks",[("input_sw",60),("caps",160),("ota_trim",180),("comp",70),("digital",100)])
        x=0; placed=[]
        for n,w in blocks: placed.append({"name":n,"x":x,"w":w}); x+=w+10
        return _r("floorplan",placed,{"width_um":x-10,"rule":"signal W->E, bandgap central, digital guarded east"},falsifier="route length/congestion")
class MatchingAgent:
    """Common-centroid ABBA sequence for pair fingers."""
    def decide(self,c):
        n=c.get("fingers_each",14); seq=[]
        # ABBA repeating, dummies at ends
        pat=["A","B","B","A"]
        for i in range(2*n): seq.append(pat[i%4])
        return _r("matching",{"sequence":"D"+"".join(seq)+"D","centroid_A":round(sum(i for i,s in enumerate(seq) if s=="A")/n,3),"centroid_B":round(sum(i for i,s in enumerate(seq) if s=="B")/n,3)},"ABBA+dummies",falsifier="centroid mismatch >0.5 finger")
class CellAgent:
    def decide(self,c):
        cells=[]
        for d in c["devices"]:
            fingers=d.get("clean_fingers",round(d["W"]/10))*d.get("count",1); L=d.get("clean_L",d["L"])
            pitch=L+2; rows=max(1,math.ceil(fingers/16)); cols=math.ceil(fingers/rows)
            w=cols*pitch+14; h=rows*(L+12)+8
            cells.append({"name":d["name"],"fingers":fingers,"rows":rows,"w_um":w,"h_um":h,"area_um2":w*h})
        return _r("cell",cells,{"total_um2":sum(x["area_um2"] for x in cells)},falsifier="Magic/KLayout DRC")
class RoutingAgent:
    def decide(self,c):
        lines=c.get("lines",93); width=c.get("channel_um",11); pitch=c.get("pitch_um",0.4)
        per=int(width//pitch); layers=math.ceil(lines/per) if per else 999
        return _r("routing",{"lines":lines,"per_layer":per,"layers_needed":layers},"local_decoder" if layers>4 else "route",falsifier="metal layers available < needed")
class PowerAgent:
    def decide(self,c):
        I=c.get("current_A",0.001); R=c.get("rail_R_ohm",5)
        return _r("power",{"IR_drop_mV":round(I*R*1000,3),"decap_rule":"local decap at OTA+bandgap"},"grid+decap",falsifier="IR>10mV")
class ParasiticAgent:
    def decide(self,c):
        # sensitive nodes nd1c/nd2c capacitance budget
        return _r("parasitic",{"sensitive":["nd1c","nd2c","inp","inn"],"budget_fF":50,"rule":"short, shielded, no clock parallel"},"budget",falsifier="PEX > budget")
class DrcLvsAgent:
    def decide(self,c): return _r("drc_lvs",{"tools":["Magic","KLayout0.30.14","netgen"],"claims_separate":True},"run_all",falsifier="any violation = FAIL, not pass")
class PpaAgent:
    def decide(self,c):
        opts=c.get("options",[{"name":"core125","area":5900,"D_hot_screen":651},{"name":"clean029","area":4960,"D_hot_screen":793}])
        return _r("ppa",opts,min(opts,key=lambda o:o["D_hot_screen"])["name"]+" on D, clean on area",falsifier="new sim")
class AuditAgent:
    """Independent: rejects self-certification, mutation checks."""
    def decide(self,c):
        bad=[a for a in c.get("claims",[]) if a.get("evidence")=="[M]" and not a.get("tool")]
        return _r("audit",{"rejected_claims":bad},"PASS" if not bad else "REJECT",falsifier="mutation false-pass")
class LearningAgent:
    def decide(self,c):
        rec=c.get("records",[])
        return _r("learning",{"records":len(rec),"rule":"hypothesis->experiment->independent verify->record pass+fail->update"},"record",falsifier="OOD claim")
ALL=[SpecAgent,TopologyAgent,SizingAgent,NoiseMismatchAgent,SimulationAgent,FloorplanAgent,MatchingAgent,CellAgent,RoutingAgent,PowerAgent,ParasiticAgent,DrcLvsAgent,PpaAgent,AuditAgent,LearningAgent]
def run_all(ctx):
    return [a().decide(ctx) for a in ALL]
