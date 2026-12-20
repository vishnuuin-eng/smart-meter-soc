source common.tcl
read_db pre_drt.odb
detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -output_drc single.drc -drc_report_iter_step 1
puts "SINGLE_DONE"
exit
