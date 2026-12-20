`timescale 1ns/1ps
// Testbench for gcc rv32imc firmware boot (milestone 5g): soc_full runs
// fw/soc_fw.elf (tb/soc_fw.hex via -DSOC_TEST_HEX) — _start -> main ->
// metrology enable -> WFI; window IRQ (mip16) -> ISR drops window 1
// (HPF settling), processes window 2 via dlms_on_window (fixed-point
// energy), mirrors results to the SRAM mailbox @0x1000.
// Checks:
//  - mailbox magic + seq==1 (exactly one accepted window)
//  - P_CAL > 0 (PF0.8 lag import) and Q_COUNT == WINDOW (steady state)
//  - fixed-point energy accumulator == (P_CAL>>8)*81843 rotated by
//    the 5bc phase correction (+0.23% at PF0.8, eps=3100 urad) and
//    active_import == acc>>56 (dlms_model.c formula, recomputed here)
//  - active_export == 0, tamper_count == 0
//  - CPU not faulted; cpu_sleeping==1 (back in WFI after the ISR)
// Run from project/meter/:
//   bash fw/build_soc_fw.sh
//   iverilog -DSOC_TEST_HEX='"tb/soc_fw.hex"' -o tb/sim_socfw tb/tb_soc_fw.v
//     rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v rtl/meter_post_serial.v
//     rtl/cic_decimator.v rtl/cpu_rv32imc.v rtl/rtc.v rtl/uart.v
//     rtl/spi.v rtl/soc_mem.v
//   vvp tb/sim_socfw
module tb;
  localparam integer WINDOW = 12800;
  localparam integer SPC = 128;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0, inn=0;
  wire irq_w, irq_r, halted, fault, sleeping;

  soc_full #(.WINDOW(WINDOW), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(valid), .v_sample(v), .i_sample(i), .in_sample(inn),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(), .irq_uart(), .spi_sck(), .spi_mosi(),
    .spi_miso(1'b0), .spi_cs_n(), .irq_spi(),
    .irq_window(irq_w), .irq_result(irq_r),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping(sleeping));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  // continuous sample feed: 230V/10A-class, PF 0.8 lag (negedge driven)
  integer n;
  initial begin
    n = 0;
    forever begin
      @(negedge clk);
      v   = $rtoi(100000.0*$sin(6.283185307179586*(n%SPC)/SPC));
      i   = $rtoi(45000.0*$sin(6.283185307179586*(n%SPC)/SPC-0.6435));
      inn = i;
      valid = 1;
      @(negedge clk); valid = 0; repeat(6) @(posedge clk);
      n = n + 1;
    end
  end

  wire [31:0] mb0  = dut.u_dmem.mem[0];
  wire [31:0] mb1  = dut.u_dmem.mem[1];
  wire [31:0] mb2  = dut.u_dmem.mem[2];
  wire [31:0] mb3  = dut.u_dmem.mem[3];
  wire [31:0] mb6  = dut.u_dmem.mem[6];
  wire [31:0] mb10 = dut.u_dmem.mem[10];
  wire [31:0] mb11 = dut.u_dmem.mem[11];
  wire [31:0] mb12 = dut.u_dmem.mem[12];
  wire [31:0] mb13 = dut.u_dmem.mem[13];
  wire [31:0] mb14 = dut.u_dmem.mem[14];
  wire [31:0] mb15 = dut.u_dmem.mem[15];

  integer cyc; integer pk; integer lowest;
  reg signed [63:0] p_cal, acc, exp_acc, aimp;
  initial begin
    // CP004 stack paint: 0xA5 pattern over stack space
    // 0x478C-0x4B80 (word idx 0x1E3-0x2DF in dmem)
    for (cyc = 0; cyc < 1024; cyc = cyc + 1)
      dut.u_dmem.mem[cyc] = 32'hA5A5A5A5;
    repeat(4) @(posedge clk); rst_n = 1;
    // wait for firmware to accept window 2 (window 1 dropped: HPF)
    cyc = 0;
    while (cyc < 600000 && !(mb0 == 32'hC0FFEE01 && mb1 >= 32'd1)) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat(200) @(posedge clk);   // let mailbox_sync finish
    $display("  mailbox magic=%h seq=%0d after %0d cycles, samples fed=%0d",
             mb0, mb1, cyc, n);
    $display("  mb: aimp=%0d/%0d rimp=%0d/%0d aexp=%0d/%0d pcal=%0d/%0d qcnt=%0d tamper=%0d pacc=%0d/%0d",
             mb2, mb3, dut.u_dmem.mem[4], dut.u_dmem.mem[5], mb6, dut.u_dmem.mem[7],
             mb10, mb11, mb12, mb13, mb14, mb15);
    check(mb0 == 32'hC0FFEE01, "firmware booted: mailbox magic written");
    check(mb1 == 32'd1, "exactly one accepted window (window 1 dropped)");
    p_cal = $signed({mb11, mb10});
    $display("  P_CAL=%0d  Q_COUNT=%0d", p_cal, mb12);
    check(p_cal > 0, "P_CAL positive (PF0.8 lag import, gain 1.0)");
    check(mb12 == WINDOW, "Q_COUNT == WINDOW (steady-state window)");
    acc = $signed({mb15, mb14});
    exp_acc = (p_cal >>> 8) * 64'sd81843;
    $display("  p_acc=%0d unrotated=%0d", acc, exp_acc);
    // 5bc: P rotated by eps=3100 urad intrinsic phase cal; at PF0.8
    // lag P_corr/P = cos(eps) + (Q/P)sin(eps) = 1.002325. Exact
    // rotation arithmetic is verified in fw/meter_cal_test.c; here
    // check the firmware path applies it (band 0.1%..0.5%).
    check(acc > exp_acc + exp_acc/1000 && acc < exp_acc + exp_acc/200,
          "p_acc = (P_CAL>>8)*81843 with 5bc phase rotation (+0.23%)");
    aimp = $signed({mb3, mb2});
    check(aimp == (acc >>> 56), "active_import == p_acc>>56");
    check(mb6 == 32'd0, "active_export == 0 (import-only window)");
    check(mb13 == 32'd0, "tamper_count == 0");
    // 5y instantaneous objects: 230 Vrms / 10 Arms / 50 Hz stimulus
    $display("  vrms=%0d mV irms=%0d mA freq=%0d cHz",
             dut.u_dmem.mem[21], dut.u_dmem.mem[22], dut.u_dmem.mem[23]);
    check(dut.u_dmem.mem[21] > 225000 && dut.u_dmem.mem[21] < 235000,
          "Vrms object ~230000 mV");
    check(dut.u_dmem.mem[22] > 9700 && dut.u_dmem.mem[22] < 10300,
          "Irms object ~10000 mA");
    check(dut.u_dmem.mem[23] == 5000, "freq object == 5000 cHz");
    // ISR software divisions take ~15k cycles (5y); poll for WFI
    cyc = 0;
    while (cyc < 100000 && sleeping !== 1'b1) begin
      @(posedge clk); cyc = cyc + 1;
    end
    $display("  sleeping after %0d extra cycles", cyc);
    check(fault == 1'b0 && halted == 1'b0, "CPU running, no fault/halt");
    check(sleeping == 1'b1, "CPU back in WFI sleep after ISR (clock-gateable)");
    begin
      lowest = 1024;
      for (pk = 0; pk < 1024; pk = pk + 1)
        if (dut.u_dmem.mem[pk] !== 32'hA5A5A5A5 && pk < lowest
            && pk >= 32'h1E3) lowest = pk;
      $display("  stack paint: lowest word %0d addr %h high-water %0d B of 1012", lowest, 32'h4000 + lowest*4, 32'h4B80 - (32'h4000 + lowest*4));
      $display("  mailbox MS_STAT word32 = %h", dut.u_dmem.mem[32]);
    end
    if (errors==0) $display("SOC_FW TEST PASS");
    else $display("SOC_FW TEST FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
