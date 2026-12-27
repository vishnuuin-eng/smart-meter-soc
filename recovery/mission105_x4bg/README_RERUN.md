# Mission105 rerun
Requires GF180 PDK at ~/workspace/pdk/gf180mcuD and ngspice42 at
~/workspace/tools/ngspice42/usr/bin/ngspice (same as Mission102-104).
Run from mission105_x4bg/:
- Anchors first: `python3 scripts/run105.py anchor` (x1 104.025uV,
  x2 73.479uV must reproduce Mission104 exact)
- x3/x4 static: `python3 scripts/run105.py static`
- Corners: `python3 scripts/run105.py corners` (x4 ff-40 OP degenerate
  expected - solver finding, see REPORT)
- Tran: `python3 scripts/run105.py tran` then `tranff`
- MC: `python3 scripts/run105.py mc` (tran-settle, ~4min)
- System proof: `python3 scripts/analyze105.py`
Results in results/results105.json + results/system105.json.
Raw/logs excluded from ZIP (regenerable). scripts/run104.py + src/
copied from Mission104 (M resolves to this dir).
