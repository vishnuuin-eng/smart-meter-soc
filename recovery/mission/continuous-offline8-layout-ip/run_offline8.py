import json, gap_model as G, cc_validator as C, phi_clock_contract as P
res={"status":"offline8 layout/IP; NO FIT CLAIM; 0 live/ngspice/MC/layout/KLayout",
 "context":"R0 396.89 vs keepout 330 gap 66.89; F5 preferred research, candB fallback, adoption HOLD; B177/policyC unapproved; fnoicor=1+20mV FAIL retained",
 "ppa_frame":{"die_mm":"3.3x3.3","logic_mm2":1.037,"sram_mm2":3.109,"afe_mw":4.77,"fw_bytes":14718},
 "totals":G.totals(),"attribution":G.attribution(),"uncertainty":G.uncertainty(),
 "synthetic_landing_S":[G.synthetic_landing(0),G.synthetic_landing(25)],
 "new_levers":G.new_levers(),"lever_ranking":G.lever_ranking(),
 "cc_example":C.check_cc(C.good_example(),["A","B"],max_centroid_offset=1e-9,
   max_m2_mismatch=1e-9,expected_counts={"A":8,"B":8}),
 "phi_contract":P.CONTRACT}
json.dump(res,open("results.json","w"),indent=1); print("results.json written")
