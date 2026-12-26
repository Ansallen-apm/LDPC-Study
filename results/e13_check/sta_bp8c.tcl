set d /tmp/claude-0/s/274633766428/scratchpad/e13/top/bp8c/g4.32_12.96r
read_liberty /tmp/claude-0/s/274633766428/scratchpad/e13/lib/asap7/sta.lib
read_liberty $d/macros_f.lib
read_db $d/sta_f.odb
create_clock -name c -period 1052.6 [get_ports clk]
set_propagated_clock [all_clocks]
source /tmp/claude-0/s/274633766428/scratchpad/git/orfs/flow/platforms/asap7/setRC.tcl
set_wire_rc -signal -resistance 1.07e-2 -capacitance 1.44E-01
set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01
estimate_parasitics -placement
puts "== 950MHz, no false paths at all"
report_worst_slack -max
report_worst_slack -min
report_tns
puts "== setup check"
check_setup -verbose -unconstrained_endpoints -no_clock -loops -generated_clocks
puts "== slew/cap"
report_check_types -max_slew -max_capacitance -violators
puts "== worst"
report_checks -path_delay max -group_count 3 -format full_clock_expanded -fields {slew cap net}
puts "== place"
puts [catch {check_placement -verbose} e]; puts $e
exit
