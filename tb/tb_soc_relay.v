`timescale 1ns/1ps
// SoC-level relay test (milestone 5u): soc_full runs
// fw/relay_test_main.c (tb/soc_relay.hex). TB toggles relay_zc every
// 5000 clk (50 Hz zero crossings at 10 MHz sysclk scale) and models
// the latching relay aux contact: relay_fb follows the last coil
// pulse. Firmware: un-armed disconnect rejected via mip[23] IRQ,
// armed disconnect + connect complete via WFI/done IRQ. TB checks
// coil pulse count/width (2 ms = 20000 clk), mailbox, no fault pend
// (fb always matched), cpu sleeping at end.
// Build+run from project/meter/:
//   riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32 -Os \
//     -ffreestanding -nostdlib -nostartfiles -T fw/soc_fw.ld \
//     fw/boot.S fw/relay_test_main.c fw/lib.c -lgcc -o fw/soc_relay.elf
//   riscv64-unknown-elf-objcopy -O binary fw/soc_relay.elf fw/soc_relay.bin
//   python3 -c "<bin->hex like build_soc_fw.sh>"  (see tb_soc_fw header)
//   iverilog -DSOC_TEST_HEX='"tb/soc_relay.hex"' -o tb/sim_socrelay \
//     tb/tb_soc_relay.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//     rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//     rtl/rtc.v rtl/uart.v rtl/spi.v rtl/lcd.v rtl/relay.v rtl/soc_mem.v
//   vvp tb/sim_socrelay
module tb;
  reg clk = 0, rst_n = 0, zc = 0, fb = 1;
  wire coil_set, coil_reset, irq_y;
  wire halted, fault, sleeping;

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n), .rtc_clk(1'b0),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .uart_rxd(1'b1), .uart_txd(),
    .spi_sck(), .spi_mosi(), .spi_miso(1'b0), .spi_cs_n(),
    .lcd_com(), .lcd_seg(), .lcd_pol(),
    .relay_zc(zc), .relay_fb(fb),
    .relay_coil_set(coil_set), .relay_coil_reset(coil_reset),
    .irq_window(), .irq_result(),
    .irq_rtc_alarm(), .irq_rtc_sec(),
    .irq_uart(), .irq_spi(), .irq_lcd(), .irq_relay(irq_y),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping(sleeping));
  always #5 clk = ~clk;

  // 50 Hz mains zero crossings: edge every 10 ms = 100000 clk would
  // exceed the 3 ms zc timeout; use 5000-clk half period (fast mains)
  // so pulses are genuinely zero-cross synchronised, not timeouts.
  integer zc_cnt = 0;
  always @(posedge clk) begin
    zc_cnt = zc_cnt + 1;
    if (zc_cnt == 5000) begin zc_cnt = 0; zc = ~zc; end
  end

  // latching relay + aux contact model
  integer set_pulses = 0, reset_pulses = 0;
  integer set_width = 0, reset_width = 0, both_on = 0;
  always @(posedge clk) begin
    if (coil_set && coil_reset) both_on = both_on + 1;
    if (coil_set) set_width = set_width + 1;
    if (coil_reset) reset_width = reset_width + 1;
  end
  always @(negedge coil_set)   if (rst_n) begin fb = 1; set_pulses = set_pulses + 1; end
  always @(negedge coil_reset) if (rst_n) begin fb = 0; reset_pulses = reset_pulses + 1; end

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  integer cyc;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    cyc = 0;
    while (cyc < 2000000 && dut.u_dmem.mem[0] !== 32'hC0FFEE06) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat (100) @(posedge clk);
    $display("  irq_count=%0d pend_or=%h state_disc=%0d state_fin=%0d ops=%0d",
             dut.u_dmem.mem[1], dut.u_dmem.mem[2], dut.u_dmem.mem[3],
             dut.u_dmem.mem[4], dut.u_dmem.mem[5]);
    $display("  set_pulses=%0d (%0d clk) reset_pulses=%0d (%0d clk)",
             set_pulses, set_width, reset_pulses, reset_width);
    check(dut.u_dmem.mem[0] === 32'hC0FFEE06, "mailbox magic (fw done)");
    check(dut.u_dmem.mem[1] === 32'd3,
          "3 relay IRQs via mip[23]+WFI (reject, done, done)");
    check(dut.u_dmem.mem[2] === 32'h28,
          "pendings seen = reject|done, no fault/zc_missed");
    check(dut.u_dmem.mem[3] === 32'd0, "state disconnected after CMD 0");
    check(dut.u_dmem.mem[4] === 32'd1, "state connected after CMD 1");
    check(dut.u_dmem.mem[5] === 32'd2, "op_count = 2");
    check(reset_pulses == 1 && set_pulses == 1,
          "exactly one reset + one set coil pulse");
    check(reset_width >= 20000 && reset_width <= 30000 &&
          set_width >= 20000 && set_width <= 30000,
          "coil pulses >= 2 ms programmed (tick-phase quantisation)");
    check(both_on == 0, "coils never both on");
    check(fb === 1'b1, "aux contact ends connected");
    check(fault === 1'b0, "cpu not faulted");
    check(sleeping === 1'b1, "cpu back in WFI");
    if (errors == 0) $display("tb_soc_relay PASS");
    else $display("tb_soc_relay FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #30000000; $display("tb_soc_relay TIMEOUT"); $finish;
  end
endmodule
