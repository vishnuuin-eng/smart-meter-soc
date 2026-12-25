tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ota055_flat.gds
load OTA_I055_FLAT
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist skip nwell,pwell,ndiffusion,pdiffusion,polysilicon,nsd,psd,ndiff,pdiff,poly
extresist all
ext2spice extresist on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o ota_flat_rc5.spice
quit -noprompt
