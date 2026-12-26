read_liberty /tmp/claude-0/s/274633766428/scratchpad/e14/lib/asap7/sta.lib
read_liberty /tmp/claude-0/s/274633766428/scratchpad/e14/top/p4f4d/g1.08_9.72w/eval_i5.lib
read_db /tmp/claude-0/s/274633766428/scratchpad/e14/top/p4f4d/g1.08_9.72w/sta_i5.odb
create_clock -name c -period 1000 [get_ports clk]
set_propagated_clock [all_clocks]
set_max_transition 0.001 [current_design]
source /tmp/claude-0/s/274633766428/scratchpad/git/orfs/flow/platforms/asap7/setRC.tcl
foreach k {1.0 1.1} {
set_wire_rc -signal -resistance [expr 1.07e-2*$k] -capacitance [expr 1.44E-01*$k]
set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01
estimate_parasitics -placement
puts "RC $k T 1000 no exceptions"
report_worst_slack -max
report_worst_slack -min
report_checks -path_delay max -format full_clock_expanded
set q {}; foreach p [get_pins -quiet m*/iso] { lappend q $p }
if {[llength $q]} { puts ISO; report_checks -path_delay max -through $q -format full_clock_expanded; puts ENDISO }
puts SLEWS
report_check_types -max_slew -violators
puts ENDSLEWS
}
puts "PLACE [catch {check_placement -verbose} e] $e"
exit
