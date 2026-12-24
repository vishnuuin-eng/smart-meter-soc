tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ../ota034_core_lv.gds
load OTA_CLEAN029_CORE034
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o ota034_magic_pex.spice
quit -noprompt
