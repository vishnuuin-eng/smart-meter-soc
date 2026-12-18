`timescale 1ns/1ps
// SoC-level SPI test (milestone 5s): soc_full runs fw/spi_test_main.c
// (tb/soc_spi.hex) against a mode-0 flash-slave model on CS0.
// Firmware: JEDEC ID read, 20-byte burst write (cmd+addr+16 pattern),
// burst read of 16 bytes, then a loopback byte via RX IRQ mip[21]+WFI.
// TB checks mailbox results, captured MOSI stream, CS behaviour
// (held across each burst, 4 transactions), irq_spi activity, no
// fault, CPU back in WFI.
// Build+run from project/meter/:
//   riscv64-unknown-elf-gcc -march=rv32imc_zicsr -mabi=ilp32 -Os \
//     -ffreestanding -nostdlib -nostartfiles -T fw/soc_fw.ld \
//     fw/boot.S fw/spi_test_main.c fw/lib.c -lgcc -o fw/soc_spi.elf
//   riscv64-unknown-elf-objcopy -O binary fw/soc_spi.elf fw/soc_spi.bin
//   python3 -c "<bin->hex like build_soc_fw.sh>"  (see header of tb_soc_fw)
//   iverilog -DSOC_TEST_HEX='"tb/soc_spi.hex"' -o tb/sim_socspi \
//     tb/tb_soc_spi.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//     rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//     rtl/rtc.v rtl/uart.v rtl/spi.v rtl/soc_mem.v
//   vvp tb/sim_socspi
module tb;
  reg clk = 0, rst_n = 0;
  wire sck, mosi, irq_w, irq_r, irq_rtc_a, irq_rtc_s, irq_u, irq_s;
  wire [3:0] cs_n;
  reg miso_r = 0;
  wire halted, fault, sleeping;

  soc_full #(.WINDOW(12800), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n), .rtc_clk(1'b0),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .uart_rxd(1'b1), .uart_txd(),
    .spi_sck(sck), .spi_mosi(mosi), .spi_miso(miso_r), .spi_cs_n(cs_n),
    .irq_window(irq_w), .irq_result(irq_r),
    .irq_rtc_alarm(irq_rtc_a), .irq_rtc_sec(irq_rtc_s),
    .irq_uart(irq_u), .irq_spi(irq_s),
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
  always @(posedge clk) if (irq_s) irq_seen = 1;

  wire [31:0] mb0 = dut.u_dmem.mem[0];
  wire [31:0] mb1 = dut.u_dmem.mem[1];
  wire [31:0] mb2 = dut.u_dmem.mem[2];
  wire [31:0] mb3 = dut.u_dmem.mem[3];
  wire [31:0] mb4 = dut.u_dmem.mem[4];
  wire [31:0] mb5 = dut.u_dmem.mem[5];
  wire [31:0] mb6 = dut.u_dmem.mem[6];
  wire [31:0] mb7 = dut.u_dmem.mem[7];

  // ---- mode-0 MSB-first flash slave on CS0 ----
  // Byte stream is fully scripted: txn1 JEDEC (4 B), txn2 write
  // (20 B), txn3 read (20 B), txn4 loopback (slave ignored, but CS0
  // still asserts; resp bytes beyond the script are zero).
  reg [7:0] resp [0:63];
  reg [7:0] cap  [0:63];
  integer resp_idx = 0, cap_idx = 0, bit_idx = 0, cs_count = 0;
  reg [7:0] slave_tx = 0, slave_rx = 0;
  integer i;

  always @(negedge cs_n[0]) begin
    cs_count = cs_count + 1;
    bit_idx = 0; slave_rx = 0;
    slave_tx = resp[resp_idx];
    miso_r = slave_tx[7];
  end
  always @(posedge sck) begin           // mode 0: sample MOSI rising
    if (!cs_n[0]) begin
      slave_rx = {slave_rx[6:0], mosi};
      bit_idx = bit_idx + 1;
      if (bit_idx == 8) begin
        cap[cap_idx] = slave_rx;
        cap_idx = cap_idx + 1;
        bit_idx = 0; slave_rx = 0;
      end
    end
  end
  always @(negedge sck) begin           // mode 0: shift MISO falling
    if (!cs_n[0]) begin
      slave_tx = {slave_tx[6:0], 1'b0};
      miso_r = slave_tx[7];
      if (bit_idx == 0) begin
        resp_idx = resp_idx + 1;
        slave_tx = resp[resp_idx];
        miso_r = slave_tx[7];
      end
    end
  end

  integer cyc, bad;
  initial begin
    for (i = 0; i < 64; i = i + 1) begin resp[i] = 0; cap[i] = 0; end
    resp[1] = 8'hEF; resp[2] = 8'h40; resp[3] = 8'h18;   // JEDEC ID
    for (i = 0; i < 16; i = i + 1) resp[28 + i] = 8'h50 + i[7:0];

    repeat (4) @(posedge clk); rst_n = 1;

    cyc = 0;
    while (cyc < 500000 && mb0 !== 32'hC0FFEE04) begin
      @(posedge clk); cyc = cyc + 1;
    end
    repeat (200) @(posedge clk);
    $display("  jedec=%h rd_first=%h rd_sum=%0d rd_last=%h irq_byte=%h irq_cnt=%0d ovr=%h cs_txns=%0d cap_bytes=%0d",
             mb1, mb2, mb3, mb4, mb5, mb6, mb7, cs_count, cap_idx);
    check(mb0 === 32'hC0FFEE04, "mailbox magic (firmware completed)");
    check(mb1 === 32'h00EF4018, "JEDEC ID EF4018");
    check(mb2 === 32'h50, "burst read first byte 0x50");
    // sum 0x50..0x5F = 16*0x50 + (0+..+15) = 1280 + 120 = 1400
    check(mb3 === 32'd1400, "burst read sum == 1400");
    check(mb4 === 32'h5F, "burst read last byte 0x5F");
    check(mb7 === 32'd0, "no fifo overruns during bursts");
    check(mb5 === 32'h5A && mb6 === 32'd1, "loopback IRQ byte 0x5A count 1");
    check(irq_seen === 1'b1, "irq_spi pin asserted");
    check(cs_count == 4, "4 CS0 transactions (jedec/write/read/loopback)");

    // captured MOSI: [9F 00 00 00] [02 00 10 00 A0..AF] [03 00 10 00 FF..]
    bad = 0;
    if (cap[0] !== 8'h9F) bad = bad + 1;
    if (cap[4] !== 8'h02 || cap[5] !== 8'h00 || cap[6] !== 8'h10
        || cap[7] !== 8'h00) bad = bad + 1;
    for (i = 0; i < 16; i = i + 1)
      if (cap[8 + i] !== (8'hA0 + i[7:0])) bad = bad + 1;
    if (cap[24] !== 8'h03 || cap[26] !== 8'h10) bad = bad + 1;
    for (i = 0; i < 16; i = i + 1)
      if (cap[28 + i] !== 8'hFF) bad = bad + 1;
    if (bad != 0)
      $display("  cap: %h %h %h %h | %h %h %h %h %h..%h | %h %h %h %h %h..",
               cap[0], cap[1], cap[2], cap[3], cap[4], cap[5], cap[6],
               cap[7], cap[8], cap[23], cap[24], cap[25], cap[26],
               cap[27], cap[28]);
    check(bad == 0, "MOSI stream exact (cmd/addr/pattern/dummies)");
    check(cap_idx >= 44, "at least 44 MOSI bytes captured");
    check(fault === 1'b0, "cpu not faulted");
    check(sleeping === 1'b1, "cpu back in WFI");

    if (errors == 0) $display("tb_soc_spi PASS");
    else $display("tb_soc_spi FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #5000000; $display("tb_soc_spi TIMEOUT"); $finish;
  end
endmodule
