tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission136_ldo_shrink/ldo136.gds
load LDO136
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o ldo136_magic_pex.spice
quit -noprompt
