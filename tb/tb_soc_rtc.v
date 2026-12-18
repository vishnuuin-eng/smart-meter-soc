`timescale 1ns/1ps
// SoC-level RTC test (milestone 5q): soc_full runs fw/rtc_test_main.c
// (tb/soc_rtc.hex) — sets 2026-02-28 23:59:58, alarm 00:00:01, WFI;
// mip[18] alarm ISR snapshots RTC regs to the SRAM mailbox @0x1000.
// Checks: magic+count==1, snapshot == 2026-03-01 00:00:01 (non-leap
// Feb rollover), SUBSEC small (alarm at a second boundary), the
// irq_rtc_alarm pin pulsed, CPU not faulted, back in WFI after ISR.
// Build+run from project/meter/:
//   riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32 -Os \
//     -ffreestanding -nostdlib -nostartfiles -T fw/soc_fw.ld \
//     fw/boot.S fw/rtc_test_main.c fw/lib.c -lgcc -o fw/soc_rtc.elf
//   riscv64-unknown-elf-objcopy -O binary fw/soc_rtc.elf fw/soc_rtc.bin
//   python3 -c "<bin->hex like build_soc_fw.sh>"  (see header of tb_soc_fw)
//   iverilog -DSOC_TEST_HEX='"tb/soc_rtc.hex"' -o tb/sim_socrtc tb/tb_soc_rtc.v \
//     rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v rtl/meter_post_serial.v \
//     rtl/cic_decimator.v rtl/cpu_rv32imc.v rtl/rtc.v rtl/uart.v \
//     rtl/spi.v rtl/soc_mem.v
//   vvp tb/sim_socrtc
module tb;
  reg clk=0, rst_n=0;
  wire irq_w, irq_r, irq_rtc_a, irq_rtc_s, halted, fault, sleeping;

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0), .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(), .irq_uart(), .spi_sck(), .spi_mosi(),
    .spi_miso(1'b0), .spi_cs_n(), .irq_spi(),
    .irq_window(irq_w), .irq_result(irq_r),
    .irq_rtc_alarm(irq_rtc_a), .irq_rtc_sec(irq_rtc_s),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping(sleeping));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  reg alarm_seen = 0;
  always @(posedge clk) if (irq_rtc_a) alarm_seen = 1;

  wire [31:0] mb0 = dut.u_dmem.mem[0];
  wire [31:0] mb1 = dut.u_dmem.mem[1];
  wire [31:0] mb2 = dut.u_dmem.mem[2];
  wire [31:0] mb3 = dut.u_dmem.mem[3];
  wire [31:0] mb4 = dut.u_dmem.mem[4];
  wire [31:0] mb5 = dut.u_dmem.mem[5];
  wire [31:0] mb6 = dut.u_dmem.mem[6];
  wire [31:0] mb7 = dut.u_dmem.mem[7];
  wire [31:0] mb8 = dut.u_dmem.mem[8];

  integer cyc;
  initial begin
    repeat(4) @(posedge clk); rst_n = 1;
    cyc = 0;
    while (cyc < 400000 && !(mb0 == 32'hC0FFEE02 && mb1 >= 32'd1)) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat(600) @(posedge clk);  // ISR tail + trap exit (~200+ cycles;
                                  // 200 was borderline, 5ac reset phase)
    $display("  mailbox magic=%h count=%0d after %0d cycles", mb0, mb1, cyc);
    $display("  snapshot %0d-%0d-%0d %0d:%0d:%0d subsec=%0d",
             2024+mb7, mb6, mb5, mb4, mb3, mb2, mb8);
    check(mb0 == 32'hC0FFEE02, "mailbox magic (RTC alarm ISR ran)");
    check(mb1 == 32'd1, "exactly one alarm interrupt");
    check(mb7 == 2 && mb6 == 3 && mb5 == 1, "date rolled 2026-02-28 -> 03-01");
    check(mb4 == 0 && mb3 == 0 && mb2 == 1, "alarm fired at 00:00:01");
    check(mb8 < 2000, "SUBSEC small at alarm (second boundary)");
    check(alarm_seen == 1, "irq_rtc_alarm pin pulsed");
    check(fault == 0, "cpu not faulted");
    check(sleeping == 1, "cpu back in WFI after ISR");
    if (errors == 0) $display("TB_SOC_RTC PASS (all checks)");
    else $display("TB_SOC_RTC FAIL: %0d errors", errors);
    $finish;
  end
endmodule
