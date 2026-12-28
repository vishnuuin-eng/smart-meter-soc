# Rerun Mission113
Needs: klayout venv ~/workspace/tools/klayout030-venv, GF180 PDK
~/workspace/pdk/gf180mcuD, Magic ~/workspace/tools/magic/bin/magic,
ngspice. KLayout binary shim in shim/klayout (LD_LIBRARY_PATH incl
/tmp/stublibs stub libpulse/libgit2 after VM restart; recreate stubs:
gcc -shared -o /tmp/stublibs/libpulse-mainloop-glib.so.0 stub.c etc).
1. ~/workspace/tools/klayout030-venv/bin/python gen113.py
2. python3 make_lvs113.py
3. DRC/LVS/PEX/sim commands: see REPORT.md logs (drc_core.log,
   lvs_augmented.log, magic_pex/run.tcl, pex_op_tt27.spice,
   schem_op_tt27.spice).
4. Probe (ZIP-alone, stdlib only): python3 probe113.py
