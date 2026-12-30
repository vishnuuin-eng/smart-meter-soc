tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../../../mission134b_pga_adc/comp/comp134.gds
load COMP134
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o comp134_magic_pex.spice
quit -noprompt
