tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission134b_pga_adc/int1/int1_134.gds
load INT1_134
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o int1_134_magic_pex.spice
quit -noprompt
