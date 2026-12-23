"""Capability audit + results.json generation. Probes real tools, parses real logs."""
import json, pathlib, re, shutil, subprocess, hashlib
HERE=pathlib.Path(__file__).resolve().parent; HOME=pathlib.Path.home()
def run(cmd,env=None):
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=30,env=env,stdin=subprocess.DEVNULL)
        return r.returncode,(r.stdout+r.stderr).strip().splitlines()[:3]
    except Exception as e: return None,[str(e)]
import os
env=dict(os.environ); env["LD_LIBRARY_PATH"]="/tmp/a015lib/usr/lib/x86_64-linux-gnu"
magic_no_lib=run([str(HOME/"workspace/tools/magic/bin/magic"),"--version"])
magic_lib=run([str(HOME/"workspace/tools/magic/bin/magic"),"--version"],env=env)
netgen=run([str(HOME/"workspace/tools/pnr-venv/bin/netgen"),"-batch"])
klay_py=run([str(HOME/"workspace/tools/pnr-venv/bin/python"),"-c",
  "import klayout,importlib.util;print(klayout.__version__);print('drc_module',importlib.util.find_spec('klayout.drc'))"])
gds=HOME/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/autonomy014/physical_system/geometry/ws_cascode_2row.gds"
geo=run([str(HOME/"workspace/tools/pnr-venv/bin/python"),"-c",f"""
import klayout.db as db; ly=db.Layout(); ly.read({str(gds)!r}); t=ly.top_cell()
print(t.name, round(t.bbox().width()*ly.dbu,3), round(t.bbox().height()*ly.dbu,3), len(ly.layer_indexes()))"""])
import ledger015, qualify
scen=ledger015.scenarios()
results={
 "task":"AEIC-ANALOG-AUTONOMY-015 child C physical+independent qualification",
 "context_heads":{"smart":"5acd17f","aeic":"9b44be7"},
 "capability_audit":{
  "magic":{"path":"~/workspace/tools/magic/bin/magic","on_PATH":shutil.which("magic"),
    "without_libGLU":magic_no_lib,"with_local_libGLU_extract":magic_lib,
    "status":"USABLE_WITH_LOCAL_LIB","note":"libGLU.so.1 missing system-wide; extracted libglu1-mesa+libopengl0 debs from apt cache to /tmp/a015lib, nothing installed. Version 8.3.715."},
  "netgen":{"path":"~/workspace/tools/pnr-venv/bin/netgen","on_PATH":shutil.which("netgen"),
    "probe":netgen,"status":"USABLE","version":"1.5.336"},
  "klayout":{"on_PATH":shutil.which("klayout"),"app_binary":None,
    "pip_package_in_pnr_venv":klay_py,"status":"TOOL_BLOCKED_FOUNDRY_DRC",
    "note":"CORRECTION to prior 0.28.16 claim: pnr-venv has klayout pip 0.30.14 (db/rdb modules, GDS read works) but no klayout app binary and no klayout.drc module, so gf180mcuD Ruby DRC deck cannot execute. Foundry DRC still TOOL_BLOCKED; geometry read is not DRC."},
  "ngspice":{"path":"~/workspace/tools/ngspice/bin/ngspice","status":"present (not used this child)"}},
 "drc_lvs_rerun":{"cell":"ws_cascode_2row (autonomy014/mission005 cascode, copied .mag)",
   "magic_drc_errors_hier_flat":qualify.artifact_facts()["magic_drc_errors"],
   "netgen_lvs_match_unique":qualify.artifact_facts()["lvs_match_unique"],
   "logs":["geometry/magic_rerun.log","geometry/netgen_lvs015.log"],
   "scope":"cell-level only; Magic DRC0 != foundry signoff; AFE assembly undrawn"},
 "gds_geometry_check_klayout_db":{"source":"autonomy014 geometry/ws_cascode_2row.gds",
   "sha256":hashlib.sha256(gds.read_bytes()).hexdigest(),"bytes":gds.stat().st_size,
   "probe_top_w_h_layers":geo,"note":"bbox 108.2x32.6um vs model 108.2x32.9 (checkpaint/model delta, recorded not hidden)"},
 "afe_ledger":{"headline_k":428.967,"optionC_usable_margin_k":-8.217,"fit":"FAIL, no fit claim",
   "core2x_adopted":False,"core2x_reason":"prereg FAIL + corner transfer unmeasured (autonomy014); scenario only",
   "scenarios":scen,
   "margins_usable_k":{k:ledger015.margins(v if isinstance(v,float) else v["total_k"]) for k,v in scen.items()},
   "parity_usable_h_um":{k:ledger015.parity_h_um(v if isinstance(v,float) else v["total_k"]) for k,v in scen.items()}},
 "routing":{"violations_iter4":259,"freeze_signed":False},
 "blockers":{"open_parents":12,"retired_parents":0},
 "production_approved":False,"system_ready":False,
 "verdict":"CONDITIONAL: cell DRC/LVS reproduced fresh; AFE fit FAIL retained (core2x worsens); foundry TOOL_BLOCKED; SYSTEM_READY false"}
(HERE/"results.json").write_text(json.dumps(results,indent=1)+"\n")
print(json.dumps(results,indent=1)[:3000])
