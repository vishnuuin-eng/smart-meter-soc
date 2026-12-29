tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../pga123.gds
load PGA123
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o pga123_magic_pex.spice
quit -noprompt
