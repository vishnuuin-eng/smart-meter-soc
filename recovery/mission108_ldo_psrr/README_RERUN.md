# Rerun Mission108
Needs ngspice42 (~/workspace/tools/ngspice42) + GF180 PDK (~/workspace/pdk).
python3 scripts/run108.py probe   # anchor ssm40 base 28.38dB
python3 scripts/run108.py screen  # 17 variants x 2 worst conds
Final candidate cc=6p rz=100k results in results/final.json.
