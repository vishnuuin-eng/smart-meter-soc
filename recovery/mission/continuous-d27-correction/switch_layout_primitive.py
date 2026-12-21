"""D-27 switch layout-primitive area prep. OFFLINE/ANALYTIC ONLY [E/U].
No PDK data, no layout, no fit claim. Corrected Ron budget (30.1k Int1)
means injection/feedthrough size the switch; this estimates gate/layout
area sensitivity so AFE floorplan does not carry 30-ohm-sized switches."""
import math, json
def ron_budget(t_phase_s, cs_f, eps=2.5e-4):
    if not all(math.isfinite(x) and x>0 for x in (t_phase_s,cs_f,eps)) or eps>=1:
        raise ValueError("abstain: non-physical input")
    return t_phase_s/(cs_f*math.log(1/eps))
def gate_area_um2(wn,wp,l=0.35):
    if min(wn,wp,l)<=0: raise ValueError("abstain")
    return (wn+wp)*l
def layout_cell_um2(wn,wp,factor=4.0):
    # factor [E/U]: contacts, dummy/BP extra device, guard/matching, routing
    if factor<1: raise ValueError("abstain: factor<1")
    return gate_area_um2(wn,wp)*factor
def main():
    rows=[]
    for name,wn,wp in [("practical Wn1",1,2.7),("practical Wn2",2,5.3),
                       ("superseded 30ohm ss/hot",140,373)]:
        rows.append({"case":name,"wn_um":wn,"wp_um":wp,
          "gate_um2":round(gate_area_um2(wn,wp),2),
          "layout_cell_um2_factor3_5":[round(layout_cell_um2(wn,wp,f),1) for f in (3,5)],
          "x24_switches_mm2_factor4":round(layout_cell_um2(wn,wp)*24/1e6,5)})
    out={"evidence":"E/U analytic, no layout/fit claim",
      "ron_budget_ohm":{"int1_500ns_2pf":round(ron_budget(500e-9,2e-12)),
                        "int2_500ns_0p25pf":round(ron_budget(500e-9,0.25e-12)),
                        "superseded_ohm":30,
                        "ratio":round(ron_budget(500e-9,2e-12)/30)},
      "rows":rows,
      "unknowns":["switch count/phase","fs","LS/driver area","guard-ring rules (KLayout blocked)","matching residual"]}
    print(json.dumps(out,indent=1)); return out
if __name__=="__main__": main()
