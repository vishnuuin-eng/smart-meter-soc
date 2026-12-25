tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ota055_flat.gds
load OTA_I055_FLAT
select top cell
extract do resistance
extract all
extresist threshold 10
extresist minresist 1
extresist all
ext2spice extresist on
ext2spice cthresh 0.1
ext2spice rthresh 10
ext2spice -o ota_flat_rc2.spice
quit -noprompt
