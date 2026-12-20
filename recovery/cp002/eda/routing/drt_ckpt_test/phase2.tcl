source common.tcl
read_db after_iter0.odb
puts "PHASE2_READ_DB_DONE"
detailed_route -droute_end_iter 2 -or_seed 42 -verbose 1 -output_drc phase2.drc -drc_report_iter_step 1
write_db after_phase2.odb
puts "PHASE2_DONE"
exit
