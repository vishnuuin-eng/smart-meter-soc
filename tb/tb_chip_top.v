`timescale 1ns/1ps
// tb_chip_top (5z): chip_top ADC front-end integration.
// Feeds constant-density bitstreams (V 3/4 -> +200 mV equiv,
// I 1/4 -> -200 mV equiv, I-neutral 1/2 -> 0) at fs = mclk/16 and
// checks: phi1/phi2 never overlap, latch_en only inside phi2,
// CIC+CDC delivers sample_valid pulses in the clk domain with the
// expected held values (FS = 131072 counts = 400 mV, so
// +200 mV = +65536, -200 mV = -65536, 0 = 0; sinc3 settling
// allowed +/- 2000 counts by the 3rd output sample).
// Note (5aa): spi_miso=0, so the boot loader finds no valid image
// and holds the CPU in reset; this TB checks the ADC path only.
// Boot itself is covered by tb_boot_loader.
module tb;
  reg clk = 0, mclk = 0, rtc_clk = 0, rst_n = 0;
  reg v_bit = 0, i_bit = 0, in_bit = 0;
  wire phi1, phi2, clk1n, clk2, latch_en;
  wire uart_txd, spi_sck, spi_mosi, lcd_pol, coil_set, coil_reset, cpu_fault;
  wire [3:0] spi_cs_n, lcd_com;
  wire [31:0] lcd_seg;
  integer errors = 0;
  integer valid_count = 0;
  integer fs_count = 0;
  reg [1:0] pat = 0;

  chip_top #(.WINDOW(128)) dut (
    .clk(clk), .mclk(mclk), .rtc_clk(rtc_clk), .rst_n(rst_n),
    .v_bit(v_bit), .i_bit(i_bit), .in_bit(in_bit),
    .adc_phi1(phi1), .adc_phi2(phi2), .adc_comp_clk1n(clk1n),
    .adc_comp_clk2(clk2), .adc_latch_en(latch_en),
    .uart_rxd(1'b1), .uart_txd(uart_txd),
    .spi_sck(spi_sck), .spi_mosi(spi_mosi), .spi_miso(1'b0),
    .spi_cs_n(spi_cs_n),
    .lcd_com(lcd_com), .lcd_seg(lcd_seg), .lcd_pol(lcd_pol),
    .relay_zc(1'b0), .relay_fb(1'b0),
    .relay_coil_set(coil_set), .relay_coil_reset(coil_reset),
    .cpu_fault(cpu_fault));

  always #50 clk = ~clk;          // 10 MHz
  always #38.147 mclk = ~mclk;    // 13.1072 MHz
  always #15259 rtc_clk = ~rtc_clk;

  // advance bitstream pattern once per fs period, just after the
  // bit_valid strobe has sampled the current bit
  always @(negedge mclk) begin
    if (dut.bit_valid) begin
      fs_count = fs_count + 1;
      pat = pat + 2'd1;
      v_bit  = (pat != 2'd3);        // 1110 -> density 3/4
      i_bit  = (pat == 2'd0);        // 1000 -> density 1/4
      in_bit = pat[0];               // 1010 -> density 1/2
    end
  end

  always @(posedge mclk) begin
    if (rst_n && phi1 && phi2) begin
      $display("FAIL: phi1/phi2 overlap"); errors = errors + 1;
    end
    if (rst_n && latch_en && !phi2) begin
      $display("FAIL: latch_en outside phi2"); errors = errors + 1;
    end
  end

  always @(posedge clk) begin
    if (rst_n && dut.sample_valid) begin
      valid_count = valid_count + 1;
      $display("sample %0d: v=%0d i=%0d in=%0d", valid_count,
               dut.v_hold, dut.i_hold, dut.in_hold);
      if (valid_count >= 3) begin
        if (dut.v_hold < 63536 || dut.v_hold > 67536) begin
          $display("FAIL: v_hold %0d, expect ~65536", dut.v_hold);
          errors = errors + 1;
        end
        if (dut.i_hold < -67536 || dut.i_hold > -63536) begin
          $display("FAIL: i_hold %0d, expect ~-65536", dut.i_hold);
          errors = errors + 1;
        end
        if (dut.in_hold < -2000 || dut.in_hold > 2000) begin
          $display("FAIL: in_hold %0d, expect ~0", dut.in_hold);
          errors = errors + 1;
        end
      end
    end
  end

  initial begin
    v_bit = 1; i_bit = 1; in_bit = 0;
    #1000 rst_n = 1;
    // 3 CIC outputs = 3*128 fs periods = 6144 mclk cycles ~ 469 us
    #700000;
    if (valid_count < 3) begin
      $display("FAIL: only %0d sample_valid pulses", valid_count);
      errors = errors + 1;
    end
    if (fs_count < 384) begin
      $display("FAIL: only %0d fs periods", fs_count);
      errors = errors + 1;
    end
    if (errors == 0) $display("tb_chip_top PASS (%0d samples, %0d fs periods)",
                              valid_count, fs_count);
    else $display("tb_chip_top FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
