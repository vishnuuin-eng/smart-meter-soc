tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission134b_pga_adc/pga/pga134.gds
load PGA134
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o pga134_magic_pex.spice
quit -noprompt
