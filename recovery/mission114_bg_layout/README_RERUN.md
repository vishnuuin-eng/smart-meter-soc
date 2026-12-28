# Rerun Mission114
Needs: klayout venv ~/workspace/tools/klayout030-venv, GF180 PDK
~/workspace/pdk/gf180mcuD, Magic ~/workspace/tools/magic/bin/magic.
KLayout binary shim in shim/klayout (libs in
~/workspace/tools/klayout-libs, restored 2026-12-28 from Ubuntu noble
debs: libruby3.2, libgit2-1.7, libpulse-mainloop-glib0, libpulse0,
libhttp-parser2.9, libssh2-1, libglu1-mesa, libopengl0, libglx0;
RUBYLIB points at klayout-libs/ruby-lib).
1. ~/workspace/tools/klayout030-venv/bin/python gen114.py
2. python3 make_lvs114.py
3. ./shim/klayout -b -r ~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc -rd input=$PWD/bg114_core.gds -rd report=$PWD/drc_core.lyrdb -rd topcell=BG114_CORE
4. ~/workspace/tools/klayout030-venv/bin/python fill114.py (then DRC on bg114_fill.gds)
5. PATH=$PWD/shim:$PATH ~/workspace/tools/klayout030-venv/bin/python ~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/lvs/run_lvs.py --layout=$PWD/bg114_core.gds --netlist=$PWD/bg114_schem_augmented.spice --variant=D --topcell=BG114_CORE --run_dir=$PWD --combine --top_lvl_pins
6. Magic PEX: cd magic_pex && LD_LIBRARY_PATH=$HOME/workspace/tools/klayout-libs ~/workspace/tools/magic/bin/magic -dnull -noconsole run.tcl
7. ~/workspace/tools/klayout030-venv/bin/python draw114.py
8. Probe (ZIP-alone, stdlib only): python3 probe114.py
