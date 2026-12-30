tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission136_bg_shrink/bg136_x2.gds
load BG136_X2
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o bg136_magic_pex.spice
quit -noprompt
