set d /tmp/claude-0/s/274633766428/scratchpad/e13/top/p4f4c/g1.08_9.72w
read_liberty /tmp/claude-0/s/274633766428/scratchpad/e13/lib/asap7/sta.lib
read_liberty $d/macros_f.lib
read_db $d/sta_f.odb
create_clock -name c -period 1000 [get_ports clk]
set_propagated_clock [all_clocks]
source /tmp/claude-0/s/274633766428/scratchpad/git/orfs/flow/platforms/asap7/setRC.tcl
set_wire_rc -signal -resistance 1.07e-2 -capacitance 1.44E-01
set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01
estimate_parasitics -placement
foreach c [get_cells m*] { set n [get_property $c full_name]; foreach p [get_pins $n/*] { if {[get_property $p direction] eq "input"} { puts "P [get_property $c ref_name] [get_property $p full_name] [get_property $p slack_max]" } } }
set_max_transition 0.001 [current_design]
report_check_types -max_slew -violators
exit
