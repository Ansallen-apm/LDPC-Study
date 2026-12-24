module gsfc_top #(parameter int LW=5, NW=5)(
  input logic clk, input logic rst,
  input logic eisop, eieop, eieof, eival, eidat, output logic eosop, eooval, eodat,
  input logic [7:0] niter, input logic fmode,
  input logic isop, ieop, ival, input logic [7*LW-1:0] llr,
  output logic obusy, ordy, osop, oeop, oval, output logic [6:0] odat, output logic odecfail, output logic [15:0] oerr);
  logic signed [LW-1:0] l [7];
  always_comb for (int i=0;i<7;i++) l[i] = llr[i*LW +: LW];
  gsfc_ldpc_enc #(.pDAT_W(1),.pTAG_W(1)) enc(.iclk(clk),.ireset(rst),.iclkena(1'b1),.isop(eisop),.ieop(eieop),.ieof(eieof),.ival(eival),.itag('0),.idat(eidat),
    .obusy(),.ordy(),.osop(eosop),.oeop(),.oeof(),.oval(eooval),.otag(),.odat(eodat));
  gsfc_ldpc_dec #(.pLLR_W(LW),.pNODE_W(NW),.pLLR_BY_CYCLE(7),.pNORM_VNODE(1),.pNORM_CNODE(1),.pTAG_W(1)) dec(.iclk(clk),.ireset(rst),.iclkena(1'b1),
    .iNiter(niter),.ifmode(fmode),.isop,.ieop,.ival,.itag('0),.iLLR(l),.obusy,.ordy,.osop,.oeop,.oval,.otag(),.odat,.odecfail,.oerr);
endmodule
