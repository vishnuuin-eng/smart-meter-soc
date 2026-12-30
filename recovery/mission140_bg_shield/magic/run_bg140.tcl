tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../bg140_x2.gds
load BG140_X2
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o bg140_magic_pex.spice
quit -noprompt
