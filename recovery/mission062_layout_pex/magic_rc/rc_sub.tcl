tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ota055_flat.gds
load OTA_I055_FLAT
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist skip nwell
extresist skip pwell
extresist force VSS
extresist force VDD
extresist force ND1C
extresist force NA
extresist force NB_CASCN
extresist force ND2C
extresist force OUT
extresist force ND1B
extresist force PB_FOLD
extresist force ND2B
extresist force NT
extresist force ND1A
extresist force G1
extresist force ND2A
extresist force G2
extresist force PB_TAIL
extresist force NB
extresist force NO
extresist tolerance 0
extresist mindelay 0
extresist prune 0
extresist all
ext2spice extresist on
ext2spice scale off
ext2spice subcircuits top on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o ota_flat_rc_sub.spice
quit -noprompt
