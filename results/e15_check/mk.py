import sys
S='/tmp/claude-0/s/274633766428/scratchpad'
D={'bp':('bp8d/g4.32_12.96t',[1000,1067,1129]),'ms':('p4f4d/g1.08_9.72w',[1000,1123,1208])}
for k,(d,Ts) in D.items():
  p=f'{S}/e15/top/{d}'
  t=f'''read_liberty {S}/e15/lib/asap7/sta.lib
read_liberty {p}/sta_i4.lib
read_db {p}/sta_i4.odb
set f [open {S}/e15chk/{k}b.nets w]
foreach n [[[[ord::get_db] getChip] getBlock] getNets] {{ if {{[$n getSigType] in {{POWER GROUND}}}} continue; set o {{}}; set drv 0
 foreach t [$n getBTerms] {{ lassign [$t getFirstPinLocation] ok x y; if {{[$t getIoType] eq {{INPUT}}}} {{set o [linsert $o 0 $x $y]; incr drv}} else {{lappend o $x $y}} }}
 foreach t [$n getITerms] {{ lassign [$t getAvgXY] ok x y; if {{[$t isOutputSignal]}} {{set o [linsert $o 0 $x $y]; incr drv}} else {{lappend o $x $y}} }}
 puts $f "[$n getName] $drv [join $o]" }}
close $f

source {S}/git/orfs/flow/platforms/asap7/setRC.tcl
set_wire_rc -signal -resistance 1.07e-2 -capacitance 1.44E-01
set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01
'''
  for T in Ts:
    k2='1.1' if T==Ts[2] else '1.0'
    t+=f'''create_clock -name c -period {T} [get_ports clk]
set_propagated_clock [all_clocks]
create_clock -name io -period {T}
set_clock_latency 550 [get_clocks io]
foreach p [all_inputs] {{ set n [get_property $p full_name]; if {{$n eq "clk" || [regexp {{^(lut|thr|kick|kper|max_it|dump|et_en|max_slots)}} $n]}} continue; set_input_delay 300 -clock io $p }}
set_output_delay 200 -clock io [all_outputs]
estimate_parasitics -placement
read_spef {p}/rt_i4_{k2}.spef
puts "### T {T} RC {k2}"
report_parasitic_annotation
report_worst_slack -max
report_worst_slack -min
report_checks -path_delay max -format full_clock_expanded
report_checks -path_delay min -format full_clock_expanded
'''
    if T==1000 or k2=='1.1': t+='set_max_transition 320 [current_design]\nputs SLEWS\nreport_check_types -max_slew -max_capacitance -violators\nputs ENDSLEWS\n'
  t+='puts "PLACE [catch {check_placement -verbose} e] $e"\nputs DONE\nexit\n'
  open(f'{k}b.tcl','w').write(t)
