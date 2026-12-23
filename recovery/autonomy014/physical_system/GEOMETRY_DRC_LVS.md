# AUTONOMY014 geometry / DRC / LVS — fresh run 2026-12-23
Cell: ws_cascode_2row (two-row wide-swing cascode 1:4, mission005 generator copied to geometry/gen_tworow.py,
regenerated here; 23x2 pitch 4.6um, 46 nfet_03v3 W10/L1.5, rotational pair symmetry).
Model: bbox [-2,-0.3]-[106.2,32.6] um, area 3559.8 um2, centroids cx=52.3 all types (GEN cy offset by design).
Tools found in ~/workspace/tools: magic/bin/magic, pnr-venv/bin/netgen (1.5.336).
First Magic attempt FAILED/hung: tclmagic.so libGLU.so.1 missing (apt layer wiped, known mission004 issue);
restored locally only by extracting libglu1-mesa+libopengl0 debs from apt cache into geometry/tools_lib
(LD_LIBRARY_PATH, nothing installed; tools_lib deleted after run, regenerable). stdin </dev/null required.
**Fresh evidence: Magic DRC hier 0 + flat 0 errors (geometry/magic_run.log), GDS written,
netgen LVS 'Circuits match uniquely' 46->6 merged devices, 6 nets (geometry/netgen_lvs.log).**
This reproduces mission005 cell verdict independently in autonomy014; it is cell-level only.
**Foundry DRC: TOOL_BLOCKED** — KLayout 0.28.16 vs gf180mcuD deck >=0.30.x class (crashes mission003-008),
install owner-gated, not performed. Magic DRC0 != foundry signoff. AFE assembly/OTA/bandgap/comparator/
drivers remain undrawn; no AFE fit claim. PEX spice extracted (cap class; R-PEX not rerun this workstream).
