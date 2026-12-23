"""AFE ledger 016: headline unchanged 428.967k; core1.25x scenario only
(nominal all-corner PASS autonomy015, MC NOT run, ff125 sigma<=25uV expected
FAIL, not adopted). Delta +1055 um2/OTA [E, autonomy015 circuit]."""
HEADLINE_K=428.967
FRAMES={"A_1650x200":297.0,"C_1650x275":420.75,"Cplus_1650x290":445.5,"Cplus_1650x300":462.0}
DELTA_UM2_PER_OTA=1055
def scenarios():
    out={"headline_unchanged_k":HEADLINE_K}
    for n in (3,6):
        gate=DELTA_UM2_PER_OTA*n/1000
        out[f"core125_x{n}_gate_floor_k"]={"delta_k":round(gate,3),
          "label":f"[E] gate floor x{n} OTA, no layout/routing","total_k":round(HEADLINE_K+gate,3)}
        out[f"core125_x{n}_layout_scaled_k"]={"delta_k":round(gate*3.25,3),
          "label":"[E] x3.25 layout multiplier (014/015 basis), routing not added",
          "total_k":round(HEADLINE_K+gate*3.25,3)}
        out[f"core125_x{n}_layout_plus_routing_k"]={"delta_k":round(gate*3.25*1.25,3),
          "label":"[E] sensitivity x3.25 x1.25 routing","total_k":round(HEADLINE_K+gate*3.25*1.25,3)}
    return out
def margins(t): return {f:round(u-t,3) for f,u in FRAMES.items()}
def parity_h_um(t): return round((t+33)/1.65,1)
if __name__=="__main__":
    for k,v in scenarios().items():
        t=v if isinstance(v,float) else v["total_k"]
        print(k,t,"Cmargin",margins(t)["C_1650x275"],"parity_h",parity_h_um(t),margins(t))
