tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read $env(GDSIN)
load $env(TOP)
select top cell
extract all
ext2spice lvs
ext2spice cthresh 0.1
ext2spice -o $env(OUT)
quit -noprompt
