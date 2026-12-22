"""Offline8 AFE gap attribution + lever ranking. Offline arithmetic only.
Baseline R0 from ../continuous-offline2-layout/results.json (read, not re-derived
ranges): nominal 396.89 vs keepout 330, gap 66.89 kum2. NO FIT CLAIM.
Labels: [M] file-verified [E] estimate [P] proposal [U] unknown [S] synthetic.
"""
import math, random
# name, low, nominal, high, label  (kum2, subtotal rows; routing applied on top)
BLOCKS=[
 ("bandgap+reference",75.0,75.0,75.0,"U"),   # point estimate, NO range stated
 ("bias_gen+replica incr.",2.0,11.0,20.0,"E"),
 ("decap supply+bias local",18.0,24.0,30.0,"E"),
 ("Int1 cap array x3",72.072,72.072,72.072,"M"), # drawn 154x156/ch
 ("Int2 cap array x3",18.0,27.0,36.0,"E"),
 ("OTA x6 (mult. 3.25 nom)",56.49,73.437,90.384,"E"),
 ("comparator x3",10.0,15.0,20.0,"U"),
 ("switches+level shifters x3",10.0,20.0,30.0,"E"),
]
ROUTING_FRAC_NOM=0.25; KEEPOUT=330.0; RESERVE=297.0
def totals():
    sub=sum(b[2] for b in BLOCKS); tot=sub*(1+ROUTING_FRAC_NOM)
    return {"subtotal":round(sub,3),"routing":round(sub*ROUTING_FRAC_NOM,3),
            "total":round(tot,3),"gap_keepout":round(tot-KEEPOUT,3),
            "gap_reserve":round(tot-RESERVE,3),"fit_claimed":False}
def attribution():
    """Proportional-cut attribution: scale every row by keepout/total; the cut
    each row must contribute sums exactly to the gap. Plus elasticity and
    single-block closure feasibility (routing scales with subtotal)."""
    t=totals(); scale=KEEPOUT/t["total"]; need_sub=t["gap_keepout"]/(1+ROUTING_FRAC_NOM)
    rows=[]
    for n,lo,nom,hi,lab in BLOCKS:
        rows.append({"block":n,"label":lab,"nominal":nom,
          "share_subtotal_pct":round(100*nom/t["subtotal"],2),
          "proportional_cut_kum2":round(nom*(1-scale),3),
          "elasticity_kum2_per_1pct_cut":round(0.01*nom*(1+ROUTING_FRAC_NOM),3),
          "single_block_closure_pct_of_block":round(100*need_sub/nom,1),
          "single_block_possible":need_sub<=nom,
          "range_width":round(hi-lo,3)})
    rows.append({"block":"routing/guard 25%","label":"E","nominal":t["routing"],
      "share_subtotal_pct":None,
      "proportional_cut_kum2":round(t["routing"]*(1-scale),3),
      "elasticity_kum2_per_1pct_cut":round(0.01*t["routing"],3),
      "single_block_closure_pct_of_block":round(100*t["gap_keepout"]/t["routing"],1),
      "single_block_possible":t["gap_keepout"]<=t["routing"],"range_width":None})
    return {"scale_to_keepout":round(scale,4),"need_subtotal_cut_kum2":round(need_sub,3),
            "rows":sorted(rows,key=lambda r:-r["proportional_cut_kum2"])}
def uncertainty():
    """Range-width decomposition. Uniform-independent variance shares are [S]:
    sources state ranges are correlated planning ranges, and bandgap/Int1 have
    zero stated width (bandgap [U] point = false certainty, flagged)."""
    var={n:(hi-lo)**2/12 for n,lo,nom,hi,lab in BLOCKS}
    tot=sum(var.values())
    return {"uniform_indep_sigma_subtotal_kum2_S":round(math.sqrt(tot),3),
      "sigma_total_with_routing_S":round(math.sqrt(tot)*1.25,3),
      "variance_share_pct_S":{k:round(100*v/tot,1) for k,v in sorted(var.items(),key=lambda x:-x[1])},
      "zero_width_rows":["bandgap+reference [U] point - width unknown, not zero",
                         "Int1 cap array x3 [M] drawn - width genuinely ~0"],
      "caveat":"[S] independence contradicts source correlation warning; use for ranking only"}
def synthetic_landing(bandgap_halfwidth=0.0,seed=8,n=200000):
    """[S] P(total<=keepout) if each ranged row landed independent-uniform in
    [low,high], routing 25% fixed, bandgap point (+/-halfwidth scenario [P]).
    NOT a fit probability: correlation, [U] rows and excluded rows omitted."""
    rng=random.Random(seed); hit=0; hit_r=0
    for _ in range(n):
        sub=0.0
        for name,lo,nom,hi,lab in BLOCKS:
            if name.startswith("bandgap") and bandgap_halfwidth:
                sub+=rng.uniform(nom-bandgap_halfwidth,nom+bandgap_halfwidth)
            elif hi>lo: sub+=rng.uniform(lo,hi)
            else: sub+=nom
        tot=sub*1.25
        hit+=tot<=KEEPOUT; hit_r+=tot<=RESERVE
    return {"bandgap_halfwidth_P":bandgap_halfwidth,"p_le_keepout_S":round(hit/n,4),
            "p_le_reserve_S":round(hit_r/n,4),"n":n,"seed":seed,"fit_claimed":False}
def new_levers():
    """Parametric levers NOT in prior O1-O7 (those are cited, not re-derived).
    All [P/S], none bookable: baseline unsigned, adoption HOLD."""
    # L8 Int1 Cs/Cf scale s: functional ~72.072-50.8 dummy overhead [E prior O2]
    func=72.072-50.8; L8={}
    for s in (0.85,0.75,0.6):
        L8[f"s={s}"]={"saving_bracket_kum2":[round(func*(1-s),2),round(72.072*(1-s),2)],
          "ktc_noise_voltage_x":round(1/math.sqrt(s),3),
          "ratio_sigma_x":round(1/math.sqrt(s),3),
          "charge_injection_err_x":round(1/s,3)}
    return {
     "L8_Int1_cap_scale_schematic_change":{"label":"P/S","cases":L8,
       "note":"bracket: functional-only shrink .. whole-array shrink; dummy ring "
              "behaviour on redraw [U]. Noise/matching/injection all worsen; "
              "settling/load improves. Interacts fnoicor=1 FAIL - re-verify gate."},
     "L9_comparator_time_mux_3to1":{"label":"P","gross_saving_nominal_kum2":10.0,
       "range_kum2":[6.7,13.3],"minus_mux_area_U":None,
       "verdict":"NOT RECOMMENDED: quantizer decision is in-loop per channel per "
                 "cycle; 3x-rate mux adds latency/kickback/charge coupling into "
                 "534 ns phi [M] and input-mux parasitics on high-Z nodes [U]."},
     "L10_frame_transfer_not_saving":{"label":"P",
       "decap_24_north":{"keepout_relief_kum2":30.0,"north_height_um_at_W1650":round(24000/1650,1)},
       "bandgap_75_north":{"keepout_relief_kum2":93.8,"north_height_um_at_W1650":round(75000/1650,1)},
       "note":"relief=area x1.25 routing; die area unchanged, north digital/SRAM "
              "pays, star/reference routing lengthens (noise/PSRR [U]). Owner "
              "floorplan/freeze decision, same class as O7."},
     "L11_Int2_over_OTA_overlap":{"label":"P/S",
       "saving_at_overlap_frac":{str(f):round(27.0*f,2) for f in (0.25,0.5)},
       "note":"MIM-over-active overlap of Int2 row (27 nom); coupling into OTA "
              "high-Z nodes, ratio/fringe PEX, DRC stack rules all [U]; overlaps "
              "O3/O5 pool - count once. Distinct from O2 dummy sharing."}}
def lever_ranking():
    """Prior O-pools (cited ranges) + L8/L11, scored [P rubric 1=low..5=high
    cost] matching/noise/reliability; index=mid saving / sum(costs) [S].
    Ranking aid only - bookability gates in REPORT override the index."""
    L=[ # id, saving lo, hi, match, noise, reliab, bookable-if
     ("O2 cap-dummy sharing 40%",20.3,20.3,5,3,2,"shared-array A/B+PEX+MC"),
     ("O5 guard/routing 5pts",13,19,2,4,4,"PDK latch-up rules permit"),
     ("O3 decap share/under-route",5.4,15.0,1,5,3,"extracted nb noise/PSRR; D-31"),
     ("O4 OTA multiplier 4.0->3.5",0,11.3,3,2,3,"cell would land 4.0x"),
     ("O1 REG vs 1k baseline",1.5,6.4,3,1,2,"signed 1k baseline + adoption"),
     ("O1 REG vs 350 baseline",22.5,48.4,3,1,2,"signed 350 baseline + adoption"),
     ("L8 Int1 cap scale s=0.75",5.3,18.0,4,5,2,"schematic change + SNDR re-verify"),
     ("L11 Int2-over-OTA 50%",13.5,13.5,3,4,3,"stack DRC + coupling PEX"),
     ("L9 comparator mux 3to1",6.7,13.3,2,5,4,"not recommended (see L9)"),
    ]
    out=[]
    for i,lo,hi,m,nz,r,gate in L:
        mid=(lo+hi)/2
        out.append({"lever":i,"saving_kum2":[lo,hi],"mid":round(mid,2),
          "cost_match_noise_reliab_P":[m,nz,r],"index_mid_per_cost_S":round(mid/(m+nz+r),2),
          "bookable_if":gate})
    return sorted(out,key=lambda x:-x["index_mid_per_cost_S"])
if __name__=="__main__":
    import json; print(json.dumps({"totals":totals(),"attribution":attribution(),
      "uncertainty":uncertainty(),"synthetic":[synthetic_landing(0),synthetic_landing(25)],
      "new_levers":new_levers(),"ranking":lever_ranking()},indent=1))
