tech load ~/workspace/pdk/gf180mcuD/libs.tech/magic/gf180mcuD.tech
gds read bg118_aux.gds
load BG118_AUX
select top cell
drc check
drc count total
quit -noprompt
