tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../int2_128.gds
load INT2_128
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o int2_128_magic_pex.spice
quit -noprompt
