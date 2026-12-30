tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission134b_pga_adc/int2/int2_134.gds
load INT2_134
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o int2_134_magic_pex.spice
quit -noprompt
