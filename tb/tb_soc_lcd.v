`timescale 1ns/1ps
// SoC-level LCD test (milestone 5t): soc_full runs fw/lcd_test_main.c
// (tb/soc_lcd.hex). Firmware WFI-sleeps through 2 frame IRQs (mip[22],
// DIV=99 fast frame), draws 123456. on the 6-digit glass map, disables
// the frame IRQ. TB then captures a full AC frame off lcd_com/lcd_seg/
// lcd_pol, reconstructs the pixels, decodes the digits back through
// the fw glass map, and checks value, decimal point, blank columns,
// zero-DC polarity inversion, mailbox FB readbacks, no fault, WFI.
// Build+run from project/meter/:
//   riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32 -Os \
//     -ffreestanding -nostdlib -nostartfiles -T fw/soc_fw.ld \
//     fw/boot.S fw/lcd_test_main.c fw/lib.c -lgcc -o fw/soc_lcd.elf
//   riscv64-unknown-elf-objcopy -O binary fw/soc_lcd.elf fw/soc_lcd.bin
//   python3 -c "<bin->hex like build_soc_fw.sh>"  (see tb_soc_fw header)
//   iverilog -DSOC_TEST_HEX='"tb/soc_lcd.hex"' -o tb/sim_soclcd \
//     tb/tb_soc_lcd.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//     rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//     rtl/rtc.v rtl/uart.v rtl/spi.v rtl/lcd.v rtl/soc_mem.v
//   vvp tb/sim_soclcd
module tb;
  reg clk = 0, rst_n = 0;
  wire [3:0] lcd_com;
  wire [31:0] lcd_seg;
  wire lcd_pol, irq_l;
  wire halted, fault, sleeping;

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n), .rtc_clk(1'b0),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .uart_rxd(1'b1), .uart_txd(),
    .spi_sck(), .spi_mosi(), .spi_miso(1'b0), .spi_cs_n(),
    .lcd_com(lcd_com), .lcd_seg(lcd_seg), .lcd_pol(lcd_pol),
    .irq_window(), .irq_result(),
    .irq_rtc_alarm(), .irq_rtc_sec(),
    .irq_uart(), .irq_spi(), .irq_lcd(irq_l),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping(sleeping));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  reg irq_seen = 0;
  always @(posedge clk) if (irq_l) irq_seen = 1;

  wire [31:0] mb0 = dut.u_dmem.mem[0];
  wire [31:0] mb1 = dut.u_dmem.mem[1];

  // capture pixels[com] from a full AC frame; verify pol1 == ~pol0
  reg [31:0] pix [0:3];
  integer cyc, ph, bad;
  reg [31:0] cap [0:7];

  // decode digit at pos from pix[] via fw glass map; -1 if no match
  function integer decode_digit(input integer pos);
    reg [6:0] pat;
    begin
      pat[6] = pix[0][2*pos];     // a
      pat[5] = pix[1][2*pos];     // b
      pat[4] = pix[2][2*pos];     // c
      pat[3] = pix[3][2*pos];     // d
      pat[2] = pix[3][2*pos+1];   // e
      pat[1] = pix[0][2*pos+1];   // f
      pat[0] = pix[1][2*pos+1];   // g
      case (pat)
        7'h7E: decode_digit = 0; 7'h30: decode_digit = 1;
        7'h6D: decode_digit = 2; 7'h79: decode_digit = 3;
        7'h33: decode_digit = 4; 7'h5B: decode_digit = 5;
        7'h5F: decode_digit = 6; 7'h70: decode_digit = 7;
        7'h7F: decode_digit = 8; 7'h7B: decode_digit = 9;
        7'h00: decode_digit = 10;   // blank
        default: decode_digit = -1;
      endcase
    end
  endfunction

  integer d, value;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    cyc = 0;
    while (cyc < 500000 && mb0 !== 32'hC0FFEE05) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat (50) @(posedge clk);
    $display("  irq_count=%0d fb=%h %h %h %h", mb1,
             dut.u_dmem.mem[2], dut.u_dmem.mem[3],
             dut.u_dmem.mem[4], dut.u_dmem.mem[5]);
    check(mb0 === 32'hC0FFEE05, "mailbox magic (firmware completed)");
    check(mb1 === 32'd2, "2 frame IRQs handled via mip[22]+WFI");
    check(irq_seen === 1'b1, "irq_lcd pin asserted");

    // sync to frame start, capture 8 phases (phase = 100 clk)
    wait (lcd_pol === 1'b1 && lcd_com === 4'b1000);
    wait (lcd_pol === 1'b0 && lcd_com === 4'b0001);
    for (ph = 0; ph < 8; ph = ph + 1) begin
      repeat (50) @(posedge clk); #1;
      cap[ph] = lcd_seg;
      if (lcd_com !== (4'b0001 << (ph % 4))) begin
        errors = errors + 1; $display("FAIL: com phase %0d = %b", ph, lcd_com);
      end
      if (ph != 7) begin : adv
        reg [2:0] cur;
        cur = {lcd_pol, (lcd_com==4'b1000)?2'd3:(lcd_com==4'b0100)?2'd2:
               (lcd_com==4'b0010)?2'd1:2'd0};
        wait ({lcd_pol, (lcd_com==4'b1000)?2'd3:(lcd_com==4'b0100)?2'd2:
               (lcd_com==4'b0010)?2'd1:2'd0} !== cur);
      end
    end
    bad = 0;
    for (ph = 0; ph < 4; ph = ph + 1) begin
      pix[ph] = cap[ph];
      if (cap[ph+4] !== ~cap[ph]) bad = bad + 1;   // zero net DC
      if (pix[ph] !== dut.u_dmem.mem[2+ph]) bad = bad + 1;
    end
    check(bad == 0, "pol1 == ~pol0 (zero DC) and pixels == FB readback");

    value = 0;
    for (d = 0; d < 6; d = d + 1) value = value * 10 + decode_digit(d);
    $display("  decoded display value = %0d", value);
    check(value == 123456, "display decodes to 123456");
    check(pix[2][2*5+1] === 1'b1, "decimal point after last digit");
    bad = 0;
    for (ph = 0; ph < 4; ph = ph + 1)
      if (pix[ph][31:12] !== 20'd0) bad = bad + 1;
    check(bad == 0, "SEG columns 12..31 blank (annunciators off)");
    check(fault === 1'b0, "cpu not faulted");
    check(sleeping === 1'b1, "cpu back in WFI (display CPU-free)");

    if (errors == 0) $display("tb_soc_lcd PASS");
    else $display("tb_soc_lcd FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #5000000; $display("tb_soc_lcd TIMEOUT"); $finish;
  end
endmodule
