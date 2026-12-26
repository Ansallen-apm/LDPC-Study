read_lef /tmp/claude-0/s/274633766428/scratchpad/git/orfs/flow/platforms/asap7/lef/asap7_tech_1x_201209.lef
read_lef /tmp/claude-0/s/274633766428/scratchpad/git/orfs/flow/platforms/asap7/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_liberty /tmp/claude-0/s/274633766428/scratchpad/e13/lib/asap7/sta.lib
read_db /tmp/claude-0/s/274633766428/scratchpad/e13/impl/p4f4c/ms_cmem0/route.odb
create_clock -name c -period 1000 [get_ports clk]
set_propagated_clock [all_clocks]
read_spef /tmp/claude-0/s/274633766428/scratchpad/e13/impl/p4f4c/ms_cmem0/route.spef
set din {}; foreach p [all_inputs] { if {[get_property $p full_name] ne "clk"} {lappend din $p} }
set_input_delay 0 -clock c $din
foreach s {20 100 200 320} { set_input_transition $s $din; foreach p $din { puts "I $s [get_property $p full_name] [get_property $p slack_max]" } }
exit
