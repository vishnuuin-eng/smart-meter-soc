source common.tcl
read_db pre_drt.odb
detailed_route -droute_end_iter 0 -or_seed 42 -verbose 1 -output_drc split1.drc -drc_report_iter_step 1
write_db after_iter0.odb
puts "SPLIT1_DONE"
exit
