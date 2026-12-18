`timescale 1ns/1ps
// SoC-level UART test (milestone 5r): soc_full runs fw/uart_test_main.c
// (tb/soc_uart.hex) -- UART 8N1 at sim baud (64 cycles/bit), RX IRQ
// mip[20], WFI between bytes. TB sends "DLMS" on uart_rxd and decodes
// the case-flipped echo "dlms" on uart_txd; checks mailbox count/last,
// irq_uart pin activity, no fault, CPU back in WFI.
// Build+run from project/meter/:
//   riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32 -Os \
//     -ffreestanding -nostdlib -nostartfiles -T fw/soc_fw.ld \
//     fw/boot.S fw/uart_test_main.c fw/lib.c -lgcc -o fw/soc_uart.elf
//   riscv64-unknown-elf-objcopy -O binary fw/soc_uart.elf fw/soc_uart.bin
//   python3 -c "<bin->hex like build_soc_fw.sh>"  (see header of tb_soc_fw)
//   iverilog -DSOC_TEST_HEX='"tb/soc_uart.hex"' -o tb/sim_socuart \
//     tb/tb_soc_uart.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//     rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//     rtl/rtc.v rtl/uart.v rtl/spi.v rtl/soc_mem.v
//   vvp tb/sim_socuart
module tb;
  reg clk = 0, rst_n = 0, rxd = 1;
  wire txd, irq_w, irq_r, irq_rtc_a, irq_rtc_s, irq_u;
  wire halted, fault, sleeping;

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n), .rtc_clk(1'b0),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .uart_rxd(rxd), .uart_txd(txd),
    .spi_sck(), .spi_mosi(), .spi_miso(1'b0), .spi_cs_n(),
    .irq_window(irq_w), .irq_result(irq_r),
    .irq_rtc_alarm(irq_rtc_a), .irq_rtc_sec(irq_rtc_s),
    .irq_uart(irq_u), .irq_spi(),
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
  always @(posedge clk) if (irq_u) irq_seen = 1;

  wire [31:0] mb0 = dut.u_dmem.mem[0];
  wire [31:0] mb1 = dut.u_dmem.mem[1];
  wire [31:0] mb2 = dut.u_dmem.mem[2];

  // send one 8N1 frame at 64 cycles/bit
  task send_byte(input [7:0] b);
    integer i;
    begin
      rxd = 0; repeat (64) @(posedge clk);
      for (i = 0; i < 8; i = i + 1) begin
        rxd = b[i]; repeat (64) @(posedge clk);
      end
      rxd = 1; repeat (96) @(posedge clk);
    end
  endtask

  // receive one 8N1 frame from txd (sync on start edge, mid-bit sample)
  reg [7:0] rx_byte;
  task recv_byte;
    integer i;
    begin
      @(negedge txd);
      repeat (32 + 64) @(posedge clk);    // mid of data bit 0
      for (i = 0; i < 8; i = i + 1) begin
        rx_byte[i] = txd;
        repeat (64) @(posedge clk);
      end
    end
  endtask

  reg [7:0] echo [0:3];
  integer n_echo = 0;
  initial begin : echo_collector
    forever begin
      recv_byte;
      if (n_echo < 4) echo[n_echo] = rx_byte;
      n_echo = n_echo + 1;
    end
  end

  integer cyc;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    repeat (2000) @(posedge clk);          // firmware boot + uart config
    check(sleeping === 1'b1, "cpu in WFI before first byte");

    send_byte("D"); send_byte("L"); send_byte("M"); send_byte("S");

    cyc = 0;
    while (cyc < 200000 && n_echo < 4) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat (500) @(posedge clk);
    $display("  echo: %c%c%c%c  mailbox magic=%h count=%0d last=%c",
             echo[0], echo[1], echo[2], echo[3], mb0, mb1, mb2[7:0]);
    check(n_echo == 4, "4 echo bytes received");
    check(echo[0] === "d" && echo[1] === "l" && echo[2] === "m"
          && echo[3] === "s", "echo is case-flipped \"dlms\"");
    check(mb0 === 32'hC0FFEE03, "mailbox magic");
    check(mb1 === 32'd4, "mailbox rx count == 4");
    check(mb2[7:0] === "S", "mailbox last byte == 'S'");
    check(irq_seen === 1'b1, "irq_uart pin asserted");
    check(fault === 1'b0, "cpu not faulted");
    check(sleeping === 1'b1, "cpu back in WFI after echo");

    if (errors == 0) $display("tb_soc_uart PASS");
    else $display("tb_soc_uart FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #3000000; $display("tb_soc_uart TIMEOUT"); $finish;
  end
endmodule
