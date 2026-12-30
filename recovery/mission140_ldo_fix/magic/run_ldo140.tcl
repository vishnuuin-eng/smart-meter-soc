tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../ldo140.gds
load LDO140
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o ldo140_magic_pex.spice
quit -noprompt
