tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read ota055_flat.gds
load OTA_I055_FLAT
select top cell
extract do resistance
extract all
extresist threshold 1
extresist minresist 1
extresist skip nwell
extresist skip pwell
extresist skip ndiffusion
extresist skip pdiffusion
extresist skip polysilicon
extresist skip nsd
extresist skip psd
extresist skip ndiff
extresist skip pdiff
extresist skip poly
extresist skip nactive
extresist skip pactive
extresist all
ext2spice extresist on
ext2spice cthresh 0.1
ext2spice rthresh 1
ext2spice -o ota_flat_rc6.spice
quit -noprompt
