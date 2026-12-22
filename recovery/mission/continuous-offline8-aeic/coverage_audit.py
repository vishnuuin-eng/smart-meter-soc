#!/usr/bin/env python3
"""Offline8 AEIC registry-coverage audit vs product IP backlog. Read-only
imports of AEIC research repo; no registry mutation, no live eval.
Labels: [M] file-verified count, [E] curated mapping/score, [P] proposal."""
from __future__ import annotations
import ast, collections, json, os, pathlib, re, sys

HOME = pathlib.Path.home()
AEIC = pathlib.Path(os.environ.get("AEIC_REPO",
    HOME/"workspace/analog-ai-research/ai-analog-engineer-research"))
MISSION = pathlib.Path(__file__).resolve().parent.parent

def _registry():
    if str(AEIC) not in sys.path: sys.path.insert(0, str(AEIC))
    from prototypes.rd010 import REGISTRY
    return REGISTRY

# Curated family map [E]: product block -> registered eqs that actually serve
# it, unregistered candidates, blocker. Priority score in audit() is a
# transparent [E] ranking aid, NOT a spec: crit(0-5 product/AEIC criticality)
# + gap(0-5, 5=no registered coverage) + readiness(0-3, evidence/spec exists).
FAMILIES = [
 # id, block, track, crit, readiness, registered, unregistered, blocker
 ("switch_level_shifter","Sampling switches + level shifters (D-27)","product",5,1,[],
  ["GAP-SW-01..05 (10-eval subset: SW-02/03/04 implemented UNREG)"],
  "no transistor switch designed; ideal ron=20ohm in sims [M]"),
 ("comparator","Double-tail comparator noise/metastability/kickback","product",5,2,[],
  ["GAP-CMP-01..05 (CMP-01..04 UNREG impl)"],
  "tau/A_pre, sigma_noise, Qkick unmeasured [U]"),
 ("bandgap_bias","Bandgap + bias distribution / mirror replicas (D-31)","product",5,2,
  ["bandgap_vref","thermal_voltage"],
  ["GAP-BG-01..05 (BG-01/02/04 UNREG impl)"],
  "servo Vos MC, noise, AC PSRR, mirror mismatch unmeasured [U]"),
 ("sc_integrator_dxmax","SC integrator settling/offset composition (dxmax)","product",5,3,
  ["fc_linear_settling_time","fc_total_settling_time","fc_total_offset_sigma"],
  ["dxmax_sc_offset UNREG","dxmax_triple_gate UNREG"],
  "one validated point r=0.5; blind holdout needs owner budget"),
 ("sigma_delta_loop","Sigma-delta loop (NTF, DAC mismatch, jitter, aliasing)","product",4,1,
  ["sigma_delta_sqnr_db","quantization_snr_db","jitter_snr_db","ktc_noise_v_rms"],
  [],"loop-level coefficients/DAC error terms unregistered; fs [U] in contracts"),
 ("ref_buffer_vcm_dac","Vcm/DAC reference buffer + divider","product",4,1,[],
  [],"buffer rejected once on PPA; revisit supply-noise driven (D-31)"),
 ("chop_az_cds","Chopping / auto-zero / CDS offset-noise transfer","product",5,1,[],
  [],"flicker fnoicor=1 FAIL retained; policy a/b/c owner-gated, B177/policyC unapproved"),
 ("two_stage_miller","Two-stage Miller op-amp (SMIC180 MVP, Master Plan)","platform",5,3,
  ["two_stage_gbw"],
  ["RD009 eq_amp: two_stage_gain/poles_zero/phase_margin/slew/opamp/elasticities UNREG"],
  "RD-012 HOLD; Python3.13 owner-PC rerun blocked; OP-47 unresolved"),
 ("fc_ota","Folded-cascode OTA (Int1/Int2)","product",5,3,
  ["fc_* x17","ota_gbw","intrinsic_gain","pelgrom_sigma_vth"],
  ["sensitivity_sizing synthetic UNREG"],
  "adoption HOLD; PM holdout max err 1.80deg [M prior]; layout/PEX not in equations"),
 ("ldo","LDO regulator","product",4,2,["ldo_efficiency"],
  ["offline5-ip ldo_contract UNREG eqs"],
  "Vin/PSU, load inventory, Cout/ESR, targets [U/owner]"),
 ("por","POR / brown-out","product",4,2,[],
  ["offline4 por_contract v0.2 UNREG"],
  "supply spec + D-24 budget [U/owner]; freeze-visible"),
 ("rtc_osc","RTC crystal oscillator","product",3,2,["leeson_phase_noise"],
  ["offline5-ip rtc_contract UNREG eqs"],
  "crystal part/backup/ppm target [U/owner]"),
 ("temp_sensor","Temperature sensor","product",3,0,[],[],
  "no contract/equation candidate yet"),
 ("drivers","LCD / relay / tamper drivers+inputs","product",3,0,[],[],
  "no contract/equation candidate yet; relay supply/creepage [U]"),
 ("cap_res_matching","Cap/resistor array matching + PEX","product",4,1,
  ["pelgrom_sigma_vth"],[],
  "unit-element sigma, gradient, PEX extraction unregistered"),
 ("layout_parasitic","Layout-aware/parasitic sizing","platform",4,0,[],[],
  "OTA layout/PEX not started; KLayout install owner-gated"),
 ("lut_extension","gm/ID LUT extension (temp/Vsb/fs/sf/noise/mismatch)","platform",4,2,[],
  ["LUT 40986pt, holdout p95 gm/ID 0.40% [M prior]; typ/ss/ff,Vsb=0,27C only"],
  "characterization decks need owner budget"),
 ("sram","SRAM cell/sense (macro is bought IP in product)","platform",1,3,
  ["required_bitline_swing","bitline_development_time","sense_amp_regeneration_time","read_energy"],
  ["RD009 eq_sram 28 defs mostly UNREG"],"low product relevance"),
 ("power_conv","Boost/charge-pump/buck/PLL/CTLE","platform",1,2,
  ["boost_duty","charge_pump_output"],
  ["RD009 eq_power_clock 21 defs mostly UNREG"],"low product relevance"),
 ("adc_fom","ADC FoM / Walden","platform",2,3,["walden_fom"],[],"reporting only"),
]

def audit():
    reg = _registry(); names = sorted(reg.names())
    fam = collections.Counter(); inputs=lo=hi=both=neither=deriv=0
    no_deriv=[]; partial=[]; unbounded=[]
    for n in names:
        e = reg.get(n); fam[e.family]+=1; inputs+=len(e.inputs); deriv+=len(e.derivatives)
        if not e.derivatives: no_deriv.append(n)
        if len(e.derivatives)<len(e.inputs): partial.append([n,len(e.derivatives),len(e.inputs)])
        for i in e.inputs:
            lo+=i.lo is not None; hi+=i.hi is not None
            both+=(i.lo is not None and i.hi is not None)
            neither+=(i.lo is None and i.hi is None)
            if i.hi is None: unbounded.append(f"{n}.{i.name}")
    # RD009 prototype inventory [M parse]
    rd009={}
    for f in sorted((AEIC/"prototypes/rd009").glob("eq_*.py")):
        defs=[n.name for n in ast.parse(f.read_text()).body
              if isinstance(n,ast.FunctionDef) and not n.name.startswith("_")]
        rd009[f.name]={"public_defs":len(defs),
                       "name_matched_registered":sorted(set(defs)&set(names)),
                       "unregistered":sorted(set(defs)-set(names))}
    gaps_text=(MISSION/"continuous-layout-ip/REGISTRY_GAPS.md").read_text()
    gap_ids=sorted(set(re.findall(r"GAP-[A-Z]+-\d+",gaps_text)))
    rows=[]
    for fid,block,track,crit,ready,registered,unreg,blocker in FAMILIES:
        # expand fc_* x17 shorthand against registry [M]
        reg_exp=[]
        for r in registered:
            if r.startswith("fc_*"): reg_exp += [n for n in names if n.startswith("fc_")]
            else: reg_exp.append(r)
        missing=[r for r in reg_exp if r not in names]
        gap = 5 if not reg_exp else (3 if len(reg_exp)<=2 else (1 if len(reg_exp)<=5 else 0))
        rows.append(dict(id=fid,block=block,track=track,criticality=crit,
            readiness=ready,gap=gap,priority_score_E=crit+gap+ready,
            registered=sorted(reg_exp),registered_count=len(reg_exp),
            mapping_errors=missing,unregistered_candidates=unreg,blocker=blocker))
    rows.sort(key=lambda r:(-r["priority_score_E"],-r["criticality"],r["id"]))
    return {
      "label":"OFFLINE8_COVERAGE_AUDIT [M counts / E mapping+score]",
      "registry_equations":len(names),"registry_families":dict(sorted(fam.items())),
      "inputs_total":inputs,"inputs_with_lo":lo,"inputs_with_hi":hi,
      "inputs_both_bounds":both,"inputs_no_bounds":neither,
      "inputs_no_hi_bound":inputs-hi,"unbounded_hi_inputs":unbounded,
      "derivatives_total":deriv,"derivative_coverage":f"{deriv}/{inputs}",
      "equations_no_derivative":no_deriv,"equations_partial_derivative":partial,
      "rd009_prototypes":rd009,
      "rd009_public_defs_total":sum(v["public_defs"] for v in rd009.values()),
      "rd009_unregistered_total":sum(len(v["unregistered"]) for v in rd009.values()),
      "gap_spec_ids":gap_ids,"gap_spec_count":len(gap_ids),
      "families_ranked":rows,
      "mapping_errors":[r["id"] for r in rows if r["mapping_errors"]],
      "headline_cpa":"UNKNOWN","rd012":"HOLD","live_evals":0}

if __name__=="__main__":
    print(json.dumps(audit(),indent=1,sort_keys=True))
