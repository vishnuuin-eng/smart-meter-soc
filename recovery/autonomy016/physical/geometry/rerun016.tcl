load ws_cascode_2row
drc check
drc count
puts "RESULT016 hier DRC_DONE"
load ws_cascode_2row_flat
drc check
drc count
puts "RESULT016 flat DRC_DONE"
extract all
ext2spice capacitance
ext2spice -o ws_cascode_2row_pex016.spice
ext2spice lvs
ext2spice -o ws_cascode_2row_lvs016.spice
puts "RESULT016 DONE"
quit -noprompt
