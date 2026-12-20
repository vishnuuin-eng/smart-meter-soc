source common.tcl
read_verilog cong.v
link_design cong
initialize_floorplan -die_area {0 0 120 120} -core_area {40 40 80 80} -site unithd
foreach L {Metal1 Metal2 Metal3 Metal4} { make_tracks $L -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56 }
make_tracks Metal5 -x_offset 0.45 -x_pitch 0.9 -y_offset 0.45 -y_pitch 0.9
place_pins -hor_layers Metal3 -ver_layers Metal2
global_placement -density 0.65
detailed_placement
set_routing_layers -signal Metal2-Metal4
global_route -guide_file cong.guide -allow_congestion
write_db pre_drt.odb
puts "SETUP_DONE"
exit
