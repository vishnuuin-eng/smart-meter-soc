tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ota055_flat.gds
load OTA_I055_FLAT
select top cell
extract do resistance
extract all
extresist
ext2spice lvs
ext2spice cthresh 0.1
ext2spice rthresh 0.01
ext2spice -o ota_flat_rc.spice
quit -noprompt
