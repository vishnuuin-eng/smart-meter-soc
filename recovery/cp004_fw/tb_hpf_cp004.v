`timescale 1ns/1ps
// CP004 HPF deadband + step-wrap qualification (metrology_v4).
// Probes HPF state/output hierarchically; window sums checked
// separately by the metrology model script.
module tb_hpf_cp004;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0, inn=0;
  wire signed [63:0] p_sum,q_sum,v2_sum,i2_sum,in2_sum;
  wire [31:0] period, qcount; wire done;
  metrology_v4 dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(i),.in_sample(inn),.p_sum(p_sum),
    .q_sum(q_sum),.v2_sum(v2_sum),.i2_sum(i2_sum),
    .in2_sum(in2_sum),.period_samples(period),.q_count(qcount),
    .window_done(done));
  always #5 clk=~clk;
  integer errors=0;
  task sample(input signed [17:0] vv);
    begin
      @(posedge clk); v<=vv; i<=vv; inn<=vv; valid<=1;
      @(posedge clk); valid<=0; repeat(6) @(posedge clk);
    end
  endtask
  task run_dc(input signed [17:0] vv, input integer n);
    integer k;
    begin for(k=0;k<n;k=k+1) sample(vv); end
  endtask
  task check(input cond, input [1023:0] msg);
    begin
      if(cond) $display("ok: %0s",msg);
      else begin $display("FAIL: %0s",msg); errors=errors+1; end
    end
  endtask
  initial begin
    repeat(4) @(posedge clk); rst_n=1;
    // DC deadband: +1000 codes, settle >> tau (4096 samples)
    run_dc(1000, 30000);
    $display("  +DC1000 residual v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r==0, "positive DC decays to exactly 0");
    run_dc(-1000, 30000);
    $display("  -DC1000 residual v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r==0, "negative DC decays to exactly 0");
    // Small DC: +15 codes (deadband edge)
    run_dc(15, 30000);
    $display("  +DC15 residual v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r==0, "small positive DC decays to 0");
    // Full-scale step wrap: settle at -FS then step to +FS
    run_dc(-131072, 30000);
    sample(131071);
    $display("  step -FS->+FS v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r>0, "step -FS to +FS: output positive (no wrap)");
    run_dc(131071, 30000);
    sample(-131072);
    $display("  step +FS->-FS v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r<0, "step +FS to -FS: output negative (no wrap)");
    // Step of exactly 131072 codes from 0
    run_dc(0, 30000);
    sample(131071);
    $display("  step 0->+FS v_r=%0d yv=%0d", dut.v_r, dut.yv);
    check(dut.v_r>100000, "step 0 to +FS near full scale");
    if(errors==0) $display("TB_HPF_CP004 PASS");
    else $display("TB_HPF_CP004 FAILURES %0d",errors);
    $finish;
  end
endmodule
