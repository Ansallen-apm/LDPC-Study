. $W/env.sh
# fin.sh CFG TAG OUT: write the final netlist and build it inside the unchanged test bench
printf "read_db top/$1/$2/sta$3.odb\nwrite_verilog log/y/$1_f.v\nexit\n" > q5_$1.tcl; ./or.sh q5_$1.tcl q5_$1.log; rm -rf sim/g_$1; $PY $X/scripts/gatetop.py . $1 $2 sim/g_$1 log/y/$1_f.v; bash gate.sh $1 $2 sim/g_$1; echo FIN
