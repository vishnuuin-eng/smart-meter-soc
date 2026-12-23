load ws_cascode_2row
drc check
drc count
puts "RESULT015 hier DRC_DONE"
load ws_cascode_2row_flat
drc check
drc count
puts "RESULT015 flat DRC_DONE"
load ws_cascode_2row_flat
extract all
ext2spice lvs
ext2spice -o ws_cascode_2row_lvs015.spice
puts "RESULT015 DONE"
quit -noprompt
