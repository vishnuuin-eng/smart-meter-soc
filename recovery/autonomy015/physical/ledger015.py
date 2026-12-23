"""AFE ledger 015: headline unchanged; core2x is conditional scenario only
(not adopted: prereg FAIL, corner transfer unmeasured in autonomy014)."""
HEADLINE_K=428.967  # autonomy014 booked
FRAMES={"A_1650x200":297.0,"C_1650x275":420.75,"Cplus_1650x290":445.5,"Cplus_1650x300":462.0} # usable k um2
CORE2X_GATE_DELTA_UM2_PER_OTA=4218  # [M-derived, autonomy014 summary: 4218->8436]
def scenarios():
    gate_k=CORE2X_GATE_DELTA_UM2_PER_OTA*3/1000
    return {
     "headline_014_unchanged_k":HEADLINE_K,
     "core2x_gate_floor_k":{"delta_k":round(gate_k,3),"label":"[E] gate-area floor x3ch, no layout/routing",
        "total_k":round(HEADLINE_K+gate_k,3)},
     "core2x_layout_scaled_k":{"delta_k":round(gate_k*3.25,3),
        "label":"[E] x3.25 layout multiplier, same basis as 014 PGA WLx2 booking; routing not added (014 precedent)",
        "total_k":round(HEADLINE_K+gate_k*3.25,3)},
     "core2x_layout_plus_routing_k":{"delta_k":round(gate_k*3.25*1.25,3),
        "label":"[E] sensitivity: x3.25 x1.25 routing","total_k":round(HEADLINE_K+gate_k*3.25*1.25,3)},
    }
def margins(total_k): return {f:round(u-total_k,3) for f,u in FRAMES.items()}
def parity_h_um(total_k): return round((total_k+33)/1.65,1)  # usable=keepout-33k; 428.967->280.0 matches 014
if __name__=="__main__":
    import json
    s=scenarios()
    for k,v in s.items():
        t=v if isinstance(v,float) else v["total_k"]; print(k,t,margins(t))
