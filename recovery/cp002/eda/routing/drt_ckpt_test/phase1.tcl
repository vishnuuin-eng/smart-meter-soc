source common.tcl
read_verilog tiny.v
link_design tiny
initialize_floorplan -die_area {0 0 80 80} -core_area {10 10 70 70} -site unithd
make_tracks Metal1 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal2 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal3 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal4 -x_offset 0.28 -x_pitch 0.56 -y_offset 0.28 -y_pitch 0.56
make_tracks Metal5 -x_offset 0.45 -x_pitch 0.9 -y_offset 0.45 -y_pitch 0.9
place_pins -hor_layers Metal3 -ver_layers Metal2
global_placement -density 0.3
detailed_placement
global_route -guide_file tiny.guide
write_db pre_drt.odb
puts "PHASE1_PRE_DRT_DONE"
detailed_route -droute_end_iter 0 -or_seed 42 -verbose 1 -output_drc phase1.drc -drc_report_iter_step 1
write_db after_iter0.odb
write_def after_iter0.def
puts "PHASE1_ITER0_DONE"
exit
