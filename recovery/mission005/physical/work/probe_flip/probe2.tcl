foreach c {flip rotate instance orient transform move} { puts "CMD $c [info commands $c]" }
catch {help} m; puts $m
quit -noprompt
