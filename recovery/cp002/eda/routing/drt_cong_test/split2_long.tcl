source common.tcl
read_db after_iter0.odb
detailed_route -droute_end_iter 6 -or_seed 42 -verbose 1 -output_drc split2.drc -drc_report_iter_step 1
puts "SPLIT2_DONE"
exit
