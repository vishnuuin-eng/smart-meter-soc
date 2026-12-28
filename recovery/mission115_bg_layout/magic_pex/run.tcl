tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../bg115_core.gds
load BG115_CORE
select top cell
drc check
drc count total
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o bg115_magic_pex.spice
quit -noprompt
