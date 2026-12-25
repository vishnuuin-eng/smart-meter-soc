tech load /home/hatch/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read /home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission068_layout/muxcgaota068_core.gds
load MUXCGAOTA068
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist skip nwell
extresist skip pwell
extresist tolerance 0
extresist mindelay 0
extresist prune 0
extresist all
ext2spice extresist on
ext2spice scale off
ext2spice subcircuits top on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o muxcgaota068_rc_pass1.spice
quit -noprompt
