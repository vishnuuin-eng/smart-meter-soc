`timescale 1ns/1ps
// SoC-level DLMS test (milestone 5y): soc_full runs the real main
// firmware (tb/soc_fw.hex) -- UART comms port 9600 8N1, RX IRQ ring
// buffer, HDLC parser in the main loop. TB sends SNRM then a GET for
// Vrms (1.0.12.7.0.255) on uart_rxd and decodes the UA and
// GET-response frames on uart_txd, byte-exact against independently
// computed vectors (value 0: no metrology window has completed yet).
// Build+run from project/meter/:
//   bash fw/build_soc_fw.sh
//   iverilog -DSOC_TEST_HEX='"tb/soc_fw.hex"' -o tb/sim_socdlms \
//     tb/tb_soc_dlms.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//     rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//     rtl/rtc.v rtl/uart.v rtl/spi.v rtl/lcd.v rtl/relay.v rtl/soc_mem.v
//   vvp tb/sim_socdlms
module tb;
  reg clk = 0, rst_n = 0, rxd = 1;
  wire txd, irq_w, irq_r;
  wire halted, fault, sleeping;
  localparam integer BIT = 1041;   // 9600 baud at 10 MHz sysclk

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n), .rtc_clk(1'b0),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .uart_rxd(rxd), .uart_txd(txd),
    .spi_sck(), .spi_mosi(), .spi_miso(1'b0), .spi_cs_n(),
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

  task send_byte(input [7:0] b);
    integer i;
    begin
      rxd = 0; repeat (BIT) @(posedge clk);
      for (i = 0; i < 8; i = i + 1) begin
        rxd = b[i]; repeat (BIT) @(posedge clk);
      end
      rxd = 1; repeat (BIT + BIT/2) @(posedge clk);
    end
  endtask

  reg [7:0] rxb [0:63];
  integer n_rxb = 0;
  reg [7:0] cur;
  integer bi;
  initial begin : collector
    forever begin
      @(negedge txd);
      repeat (BIT/2 + BIT) @(posedge clk);
      for (bi = 0; bi < 8; bi = bi + 1) begin
        cur[bi] = txd;
        repeat (BIT) @(posedge clk);
      end
      if (n_rxb < 64) rxb[n_rxb] = cur;
      n_rxb = n_rxb + 1;
    end
  end

  // SNRM: 7E A0 07 03 21 93 0F 01 7E ; UA: 7E A0 07 21 03 73 01 40 7E
  // GET Vrms invoke 0x41 ns=0, computed independently (CRC-16/X-25):
  // req  7E A0 19 03 21 10 7F DA E6 E6 00 C0 01 41 00 03
  //      01 00 0C 07 00 FF 02 00 .. .. 7E   (FCS in send list below)
  // resp 7E A0 15 21 03 30 .. .. E6 E7 00 C4 01 41 00 06
  //      00 00 00 00 .. .. 7E
  integer cyc;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    repeat (20000) @(posedge clk);        // firmware boot + uart config
    check(sleeping === 1'b1, "cpu in WFI before SNRM");

    send_byte(8'h7E); send_byte(8'hA0); send_byte(8'h07);
    send_byte(8'h03); send_byte(8'h21); send_byte(8'h93);
    send_byte(8'h0F); send_byte(8'h01); send_byte(8'h7E);

    cyc = 0;
    while (cyc < 400000 && n_rxb < 9) begin @(posedge clk); cyc = cyc + 1; end
    $display("  UA bytes=%0d: %h %h %h %h %h %h %h %h %h", n_rxb,
             rxb[0], rxb[1], rxb[2], rxb[3], rxb[4], rxb[5], rxb[6],
             rxb[7], rxb[8]);
    check(n_rxb == 9, "UA frame received (9 bytes)");
    check(rxb[0]==8'h7E && rxb[1]==8'hA0 && rxb[2]==8'h07 &&
          rxb[3]==8'h21 && rxb[4]==8'h03 && rxb[5]==8'h73 &&
          rxb[6]==8'h01 && rxb[7]==8'h40 && rxb[8]==8'h7E,
          "UA byte-exact");

    // GET 1.0.12.7.0.255 attr 2 (FCS bytes from Python vector)
    send_byte(8'h7E); send_byte(8'hA0); send_byte(8'h19);
    send_byte(8'h03); send_byte(8'h21); send_byte(8'h10);
    send_byte(8'h7F); send_byte(8'hDA); send_byte(8'hE6);
    send_byte(8'hE6); send_byte(8'h00); send_byte(8'hC0);
    send_byte(8'h01); send_byte(8'h41); send_byte(8'h00);
    send_byte(8'h03); send_byte(8'h01); send_byte(8'h00);
    send_byte(8'h0C); send_byte(8'h07); send_byte(8'h00);
    send_byte(8'hFF); send_byte(8'h02); send_byte(8'h00);
    send_byte(8'h0A); send_byte(8'hA5); send_byte(8'h7E);

    cyc = 0;
    while (cyc < 600000 && n_rxb < 9 + 23) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat (2000) @(posedge clk);
    $display("  total rx=%0d resp ctrl=%h apdu=%h %h %h result=%h tag=%h val=%h%h%h%h",
             n_rxb, rxb[14], rxb[20], rxb[21], rxb[22], rxb[23], rxb[24],
             rxb[25], rxb[26], rxb[27], rxb[28]);
    check(n_rxb == 32, "GET-response frame received (23 bytes)");
    check(rxb[9]===8'h7E && rxb[10]==8'hA0 && rxb[11]==8'h15 &&
          rxb[12]==8'h21 && rxb[13]==8'h03 && rxb[14]==8'h30,
          "response header dest/src/ctrl (N(R)=1, final)");
    check(rxb[17]===8'hE6 && rxb[18]==8'hE7 && rxb[19]==8'h00 &&
          rxb[20]==8'hC4 && rxb[21]==8'h01 && rxb[22]==8'h41 &&
          rxb[23]==8'h00 && rxb[24]==8'h06,
          "LLC + GET-response normal, invoke echo, data tag");
    check(rxb[25]===0 && rxb[26]==0 && rxb[27]==0 && rxb[28]==0,
          "Vrms value 0 before first window");
    check(rxb[31]===8'h7E, "closing flag");
    check(fault === 1'b0, "cpu not faulted");

    if (errors == 0) $display("tb_soc_dlms PASS");
    else $display("tb_soc_dlms FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #20000000; $display("tb_soc_dlms TIMEOUT"); $finish;
  end
endmodule
