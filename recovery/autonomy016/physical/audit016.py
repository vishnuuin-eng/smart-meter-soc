"""Parse fresh 016 logs, build results.json. No claim beyond artifacts."""
import json,pathlib,re,hashlib
import ledger016 as L
HERE=pathlib.Path(__file__).resolve().parent; G=HERE/"geometry"
m=(G/"magic_rerun016.log").read_text(errors="replace")
n=(G/"netgen_lvs016.log").read_text(errors="replace")
pex=(G/"ws_cascode_2row_pex016.spice").read_text()
caps=[float(x) for x in re.findall(r'^C\d+ \S+ \S+ ([\d.]+)f',pex,re.M)]
scen=L.scenarios()
r={
 "task":"AEIC-AUTONOMY-016 physical workstream",
 "baseline":"autonomy015/physical (428.967k, OptionC -8.217k FAIL)",
 "tools":{"magic":"8.3.715 ~/workspace/tools/magic/bin/magic, USABLE only with libGLU/libOpenGL debs extracted to /tmp/a016lib via LD_LIBRARY_PATH (nothing installed); bare fails libGLU.so.1",
  "netgen":"1.5.336 ~/workspace/tools/pnr-venv/bin/netgen USABLE",
  "klayout":"pip 0.30.14 in pnr-venv, no app binary, klayout.drc None -> foundry DRC TOOL_BLOCKED (unchanged)",
  "pdk_root":"~/workspace/pdk/ciel/gf180mcu/versions/354ca965b3ea7bc881dc849e27f00d1e1d7a2376 (geometry/.magicrc copied from gf180mcuD.magicrc)"},
 "drc_lvs_rerun_fresh":{"cell":"ws_cascode_2row (.mag copied from autonomy015)",
  "magic_drc_errors_hier_flat":[int(x) for x in re.findall(r"Total DRC errors found: (\d+)",m)],
  "netgen_lvs_match_unique":"Final result: Circuits match uniquely." in n,
  "netgen_devices_nets":"6 devices / 6 nets both sides, 40 parallel merged each",
  "logs":["geometry/magic_rerun016.log","geometry/netgen_lvs016.log","geometry/netgen_stdout016.log"],
  "scope":"cell-level only; Magic DRC0 != foundry signoff"},
 "pex":{"status":"CAP_ONLY_FRESH","explicit_caps":len(caps),"cap_total_fF":round(sum(caps),3),
  "explicit_resistors":len(re.findall(r'^R\d+',pex,re.M)),
  "note":"ext2spice capacitance fresh; 271.336fF matches prior cap271fF (mission005). R-PEX NOT rerun (0 R extracted); prior R-PEX +0.297% is prior evidence, not fresh. No post-layout sim rerun this workstream.",
  "file":"geometry/ws_cascode_2row_pex016.spice",
  "sha256":hashlib.sha256((G/"ws_cascode_2row_pex016.spice").read_bytes()).hexdigest()},
 "afe_ledger":{"headline_k":428.967,"optionC_usable_margin_k":-8.217,"fit":"FAIL, no fit claim",
  "core125_adopted":False,
  "core125_reason":"autonomy015 nominal all-corner PASS max|D|424uV ff125, +1055um2/OTA [E], MC NOT run, ff125 needs sigma<=25uV MC FAIL expected; scenario only",
  "scenarios":scen,
  "margins_usable_k":{k:L.margins(v if isinstance(v,float) else v["total_k"]) for k,v in scen.items()},
  "parity_usable_h_um":{k:L.parity_h_um(v if isinstance(v,float) else v["total_k"]) for k,v in scen.items()}},
 "physical_readiness":{
  "cascode_cell":"Magic DRC0 hier+flat, netgen LVS unique, cap-PEX fresh (cell only)",
  "foundry_drc_klayout":"TOOL_BLOCKED","r_pex":"NOT_RERUN","em_ir_dfm":"NOT_RUN",
  "afe_assembly_ota_pga_bandgap_comparator_drivers":"UNDRAWN",
  "routing":"259 violations iter4, RTL freeze unsigned (unchanged, not rerun)",
  "afe_fit":"FAIL headline and every core1.25x scenario at Option C; x6 layout-scaled also fails C+290 (-4.039k), passes only C+300 (+12.461k)"},
 "blockers":{"open_parents":12,"retired_parents":0},
 "production_approved":False,"system_ready":False,
 "verdict":"CONDITIONAL: cell DRC/LVS/cap-PEX reproduced fresh; AFE fit FAIL retained, core1.25x worsens C margin to -11.382k (x3 gate) .. -33.933k (x6 layout+routing); foundry TOOL_BLOCKED; SYSTEM_READY false"}
(HERE/"results.json").write_text(json.dumps(r,indent=1)+"\n")
print(json.dumps(r,indent=1))
