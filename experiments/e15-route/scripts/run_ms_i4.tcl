read_liberty @W@/lib/asap7/sta.lib
read_liberty @W@/top/p4f4d/g1.08_9.72w/sta_i4.lib
proc own_legal {} {
  set b [[[ord::get_db] getChip] getBlock]; set bl {}; set ce {}; set in {}
  foreach i [$b getInsts] { set m [$i getMaster]; set bb [$i getBBox]; if {[$i isFixed]} { lappend bl "[$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]" } else { lappend in $i; lappend ce "[$bb xMin] [$bb yMin] [$m getWidth] [regexp {^(clkbuf|skb|c[0-9]+$|kf|ki)} [$i getName]]" } }
  set r [$b getDieArea]; set f [open @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgin w]; puts $f "[$r xMax] [$r yMax] [llength $bl] [llength $ce] [llength [$b getRows]]"; foreach r [$b getRows] { set bb [$r getBBox]; puts $f "[$bb xMin] [$bb yMin] [$bb xMax] [expr {[$r getOrient] eq "MX"}]" }; puts $f [join $bl "\n"]; puts $f [join $ce "\n"]; close $f
  catch {exec @W@/legal < @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgin > @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgout 2> @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgerr}; set f [open @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgerr]; puts [read $f]; close $f; set f [open @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgout]
  foreach i $in { gets $f l; lassign $l x y r; if {$x >= 0} { $i setOrient [expr {$r ? "MX" : "R0"}]; $i setLocation $x $y; $i setPlacementStatus PLACED } }; close $f; file delete @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgin @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgout @W@/top/p4f4d/g1.08_9.72w/sta_i4.lgerr
}
proc gated {nm} { set n [[[[ord::get_db] getChip] getBlock] findNet $nm]; set t [$n getFirstOutput]; if {$t ne "NULL" && [string match ICG* [[[$t getInst] getMaster] getName]]} { return [[$t getInst] getName] }; return "" }
proc rc {k} { set_wire_rc -signal -resistance [expr 1.07e-2*$k] -capacitance [expr 1.44E-01*$k]; set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01 }
proc use {l} { foreach b {BUFx4 BUFx4f BUFx5 BUFx6f BUFx8 BUFx10 BUFx12 BUFx12f BUFx16f BUFx24} { if {$b in $l} { unset_dont_use "*/${b}_ASAP7*" } else { set_dont_use "*/${b}_ASAP7*" } } }
proc rep {t} { puts "=== $t [clock format [clock seconds] -format %H:%M:%S]"; report_worst_slack -max; report_tns; with_output_to_variable s {report_worst_slack -min}; puts $s; regexp {slack (\S+)} $s x ::hold; with_output_to_variable s {report_check_types -max_slew -max_capacitance -violators}; set ::viol [regexp -all VIOL $s]; puts "violations $::viol" }
proc fix {t {m 20}} { for {set k 0} {$k < 4} {incr k} { own_legal; estimate_parasitics -placement; rep "$t.$k"; if {$::viol == 0} { return }; catch {rsz::repair_design_cmd 0 $m $m 0} e; puts $e }; own_legal; estimate_parasitics -placement; rep "$t.end" }

proc dump {} { set f [open @W@/top/p4f4d/g1.08_9.72w/sta_i4.nets w]; set b [[[ord::get_db] getChip] getBlock]
foreach n [$b getNets] { if {[$n getSigType] in {POWER GROUND}} continue; set o {}; foreach t [$n getBTerms] { lassign [$t getFirstPinLocation] ok x y; lappend o "@P [$t getName] [expr {[$t getIoType] eq {INPUT} ? 1 : 0}] $x $y PORT" }; foreach t [$n getITerms] { set i [$t getInst]; lassign [$t getAvgXY] ok x y; lappend o "[$i getName] [[$t getMTerm] getName] [expr {[$t isOutputSignal] ? 1 : 0}] $x $y [[$i getMaster] getName]" }; if {[llength $o] > 1} { puts $f "[expr {[$n getSigType] eq {CLOCK} ? {@C} : {}}][$n getName] [join $o " "]" } }
close $f
 }
proc ap {n pre bl sl} { set b [[[ord::get_db] getChip] getBlock]; set M [[ord::get_db] findMaster BUFx12f_ASAP7_75t_R]; set net [$b findNet $n]; set k 0; set NN {}; foreach {p x y} $bl { lappend NN [odb::dbNet_create $b "${pre}_n$k"]; incr k }; set k 0
  foreach {p x y} $bl { set i [odb::dbInst_create $b $M "${pre}_$k"]; $i setLocation $x $y; $i setPlacementStatus PLACED; [$i findITerm A] connect [expr {$p < 0 ? $net : [lindex $NN $p]}]; [$i findITerm Y] connect [lindex $NN $k]; incr k }
  foreach {i t q} $sl { set z [[$b findInst $i] findITerm $t]; $z disconnect; $z connect [lindex $NN $q] } }
proc insert {args} { dump; puts [eval exec env -u PYTHONHOME -u LD_LIBRARY_PATH @S@/venv/bin/python /home/user/ldpc-study/experiments/e15-route/scripts/rins.py @W@ p4f4d g1.08_9.72w @W@/top/p4f4d/g1.08_9.72w/sta_i4 $args 2>@1]; source @W@/top/p4f4d/g1.08_9.72w/sta_i4.eco.tcl; file delete @W@/top/p4f4d/g1.08_9.72w/sta_i4.eco.tcl; own_legal }
proc routed {k args} { dump; puts [eval exec env -u PYTHONHOME -u LD_LIBRARY_PATH @S@/venv/bin/python /home/user/ldpc-study/experiments/e15-route/scripts/rspef.py @W@ p4f4d g1.08_9.72w @W@/top/p4f4d/g1.08_9.72w/sta_i4 $k $args 2>@1]; read_spef @W@/top/p4f4d/g1.08_9.72w/sta_i4_$k.spef; file delete @W@/top/p4f4d/g1.08_9.72w/sta_i4_$k.spef }
read_db @W@/top/p4f4d/g1.08_9.72w/sta_i3.odb
create_clock -name c -period 1000 [get_ports clk]
set din {}; foreach p [all_inputs] { if {[get_property $p full_name] ne "clk"} {lappend din $p} }
create_clock -name io -period 1000
set_max_transition 320 [current_design]
set_clock_latency 550 [get_clocks io]
set_input_delay 300 -clock io $din
set_output_delay 200 -clock io [all_outputs]
set_false_path -from [get_ports {lut* thr* kick* kper* max_it* dump* et_en* max_slots*}]
foreach p {*/*x1p* */*xp* */SDF* */CK* */ICG* */BUFx2_* */BUFx3_* */HB*} {catch {set_dont_use $p}}
set_propagated_clock [get_clocks c]
source @S@/git/orfs/flow/platforms/asap7/setRC.tcl
proc viol {} { with_output_to_variable s {report_check_types -max_slew -max_capacitance -violators}; set b [[[ord::get_db] getChip] getBlock]; set f [open @W@/top/p4f4d/g1.08_9.72w/sta_i4.viol w]; foreach l [split $s "\n"] { if {[regexp {^ *(\S+)/(\S+) .*VIOL} $l x i p]} { set z [$b findInst $i]; if {$z ne "NULL"} { set t [$z findITerm $p]; if {$t ne "NULL" && [$t getNet] ne "NULL"} { puts $f [[$t getNet] getName] } } } }; close $f }
proc newrep {h l} { viol; if {$l} { exec cat @W@/top/p4f4d/g1.08_9.72w/sta_i4.long >> @W@/top/p4f4d/g1.08_9.72w/sta_i4.viol }; exec sort -u -o @W@/top/p4f4d/g1.08_9.72w/sta_i4.viol @W@/top/p4f4d/g1.08_9.72w/sta_i4.viol; set ::env(RPRE) "rc${h}x"; insert --only @W@/top/p4f4d/g1.08_9.72w/sta_i4.viol; routed 1.0; rep "V$h routed after new repeaters" }
use {BUFx4f BUFx6f BUFx12f BUFx16f}
rc 1.0; estimate_parasitics -placement
routed 1.0; rep "R0 routed"
newrep 20 0
set_false_path -from [get_pins m*/clk]; catch {repair_timing -setup -repair_tns 40} e; puts $e; unset_path_exceptions -from [get_pins m*/clk]; own_legal
routed 1.0; rep "S routed after control setup repair"
newrep 21 0
for {set h 0} {$h < 3} {incr h} {
  if {[string trim $::hold] >= 5} break
  catch {repair_timing -hold -hold_margin 25 -allow_setup_violations} e; puts $e; own_legal; routed 1.0; rep "H$h routed after hold repair"
}
check_placement -verbose
puts PLACE_OK
write_db @W@/top/p4f4d/g1.08_9.72w/sta_i4.odb
puts DONE
exit
