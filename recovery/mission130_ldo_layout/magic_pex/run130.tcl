tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../ldo130.gds
load LDO130
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o ldo130_magic_pex.spice
quit -noprompt
