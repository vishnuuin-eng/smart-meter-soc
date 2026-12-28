# Rerun Mission118
Tools: klayout venv ~/workspace/tools/klayout030-venv, PDK
~/workspace/pdk/gf180mcuD, DRC shim ../mission115_bg_layout/shim.
1. aux: ~/workspace/tools/klayout030-venv/bin/python aux/gen118_aux.py
   (DRC/LVS commands in aux/REPORT_AUX.md)
2. dac: gen118_dac.py + dac/run_verify118_dac.sh
3. notchbuf: gen118_notchbuf.py (commands in notchbuf/REPORT_NOTCHBUF.md)
4. integrate: ~/workspace/tools/klayout030-venv/bin/python integrate118.py
5. draw: ~/workspace/tools/klayout030-venv/bin/python draw118.py
6. Probe (ZIP-alone stdlib): python3 probe118.py
Note: 118 DRC/LVS at 4LM/mim-B/poly_res=3k (M3/M4 MIM, ppolyf_u_3k);
core115 variant D 5LM. Stack decision retained in REPORT.md.
