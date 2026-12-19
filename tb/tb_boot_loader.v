// tb_boot_loader.v -- milestone 5aa: hardware SPI boot loader.
// soc_full with BOOT_ENABLE=1 + SPI NOR flash model (mode 0,
// cmd 0x03). The test program writes a marker to dmem[0]
// (0x111 from slot A image, 0x222 from slot B), so the slot that
// actually booted is observable. Scenarios:
//   1. A valid seq1, B erased          -> boot A
//   2. A seq1, B seq2 (both valid)     -> boot B (higher seq)
//   3. A seq1 valid, B seq2 bad CRC    -> fallback to A
//   4. both erased                     -> boot_fail, CPU held
//   5. A seq5, B seq3 (both valid)     -> boot A (higher seq)
// CRC-32 function cross-checked against the standard
// "123456789" -> 0xCBF43926 vector (same CRC as
// fw/pack_boot_image.py binascii.crc32).
`timescale 1ns/1ps
module tb_boot_loader;
    reg clk = 0, rst_n = 0;
    always #50 clk = ~clk;   // 10 MHz

    wire spi_sck, spi_mosi, spi_miso;
    wire [3:0] spi_cs_n;
    wire cpu_fault;

    soc_full #(.BOOT_ENABLE(1)) dut (
        .clk(clk), .rst_n(rst_n),
        .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
        .in_sample(18'sd0), .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
        .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(),
        .spi_sck(spi_sck), .spi_mosi(spi_mosi), .spi_miso(spi_miso),
        .spi_cs_n(spi_cs_n),
        .lcd_com(), .lcd_seg(), .lcd_pol(),
        .relay_zc(1'b0), .relay_fb(1'b0),
        .relay_coil_set(), .relay_coil_reset(),
        .irq_window(), .irq_result(), .irq_rtc_alarm(), .irq_rtc_sec(),
        .irq_uart(), .irq_spi(), .irq_lcd(), .irq_relay(),
        .cpu_halted(), .cpu_fault(cpu_fault), .cpu_sleeping());

    // ---- SPI NOR flash model (CS0, mode 0, read cmd 0x03) ----
    reg [7:0] flash [0:262143];
    reg [31:0] cmd_shift;
    reg [9:0]  bit_cnt;
    reg [23:0] rd_addr;
    reg [7:0]  tx_byte;
    reg        miso_r;
    assign spi_miso = miso_r;

    always @(negedge spi_cs_n[0]) begin
        bit_cnt <= 0; cmd_shift <= 0; miso_r <= 0;
    end
    always @(posedge spi_sck) begin
        if (!spi_cs_n[0]) begin
            cmd_shift <= {cmd_shift[30:0], spi_mosi};
            bit_cnt <= bit_cnt + 1;
            if (bit_cnt == 31) begin
                if ({cmd_shift[30:0], spi_mosi} >> 24 != 8'h03)
                    $display("FLASH MODEL: bad cmd %02x",
                             {cmd_shift[30:0], spi_mosi} >> 24);
                rd_addr <= {cmd_shift[22:0], spi_mosi};
                tx_byte <= flash[{cmd_shift[22:0], spi_mosi}];
            end
        end
    end
    always @(negedge spi_sck) begin
        if (!spi_cs_n[0] && bit_cnt >= 32) begin
            miso_r <= tx_byte[7];
            tx_byte <= {tx_byte[6:0], 1'b0};
            if ((bit_cnt - 32) % 8 == 7) begin
                rd_addr <= rd_addr + 1;
                tx_byte <= flash[rd_addr + 1];
            end
        end
    end

    // ---- helpers ----
    function [31:0] crc32_byte;
        input [31:0] crc_in; input [7:0] data;
        integer i; reg [31:0] c;
        begin
            c = crc_in ^ {24'd0, data};
            for (i = 0; i < 8; i = i + 1)
                c = c[0] ? ((c >> 1) ^ 32'hEDB88320) : (c >> 1);
            crc32_byte = c;
        end
    endfunction

    integer errors = 0;
    task check;
        input cond; input [255:0] name;
        begin
            if (cond) $display("  ok: %0s", name);
            else begin
                $display("  FAIL: %0s", name); errors = errors + 1;
            end
        end
    endtask

    // Pack a 16 B test program (marker -> dmem[0], loop) into a slot.
    task pack_slot;
        input [23:0] base; input [31:0] seq; input [31:0] marker;
        input corrupt_crc;
        reg [31:0] prog [0:3];
        reg [31:0] crc; integer i, j;
        begin
            prog[0] = 32'h00000093 | (marker << 20); // addi x1,x0,marker
            prog[1] = 32'h00004137;                  // lui x2,0x4 (0x4000, 5an)
            prog[2] = 32'h00112023;                  // sw x1,0(x2)
            prog[3] = 32'h0000006F;                  // jal x0,0
            crc = 32'hFFFFFFFF;
            for (i = 0; i < 4; i = i + 1)
                for (j = 0; j < 4; j = j + 1)
                    crc = crc32_byte(crc, prog[i][8*j +: 8]);
            crc = ~crc;
            if (corrupt_crc) crc = crc ^ 32'h1;
            flash[base+0] = "S"; flash[base+1] = "M";
            flash[base+2] = "E"; flash[base+3] = "T";
            for (j = 0; j < 4; j = j + 1) begin
                flash[base+4+j]  = (16 >> (8*j)) & 8'hFF;
                flash[base+8+j]  = seq[8*j +: 8];
                flash[base+12+j] = crc[8*j +: 8];
            end
            for (i = 0; i < 4; i = i + 1)
                for (j = 0; j < 4; j = j + 1)
                    flash[base+16+4*i+j] = prog[i][8*j +: 8];
        end
    endtask

    task run_scenario;
        input [255:0] name;
        integer t;
        begin
            $display("scenario: %0s", name);
            rst_n = 0;
            dut.u_dmem.mem[0] = 32'd0;
            repeat (10) @(posedge clk);
            rst_n = 1;
            t = 0;
            while (!dut.boot_done && !dut.boot_fail && t < 200000) begin
                @(posedge clk); t = t + 1;
            end
            repeat (200) @(posedge clk);  // let CPU run the marker store
            $display("  boot_done=%b boot_fail=%b slot=%b dmem0=0x%03x cycles=%0d",
                     dut.boot_done, dut.boot_fail, dut.boot_slot,
                     dut.u_dmem.mem[0], t);
        end
    endtask

    integer i;
    reg [31:0] crc_vec;
    initial begin
        // CRC cross-check vs standard vector
        crc_vec = 32'hFFFFFFFF;
        begin : vec
            reg [71:0] s; integer k;
            s = "123456789";
            for (k = 8; k >= 0; k = k - 1)
                crc_vec = crc32_byte(crc_vec, s[8*k +: 8]);
        end
        check((~crc_vec) == 32'hCBF43926, "crc32 123456789 vector");

        for (i = 0; i < 262144; i = i + 1) flash[i] = 8'hFF;

        // 1: A only
        pack_slot(24'h000000, 1, 32'h111, 0);
        run_scenario("1 A seq1 only");
        check(dut.boot_done && !dut.boot_slot, "1 boots slot A");
        check(dut.u_dmem.mem[0] == 32'h111, "1 marker 0x111");

        // 2: B newer
        pack_slot(24'h020000, 2, 32'h222, 0);
        run_scenario("2 A seq1 B seq2");
        check(dut.boot_done && dut.boot_slot, "2 boots slot B");
        check(dut.u_dmem.mem[0] == 32'h222, "2 marker 0x222");

        // 3: B newer but corrupt -> fallback A
        pack_slot(24'h020000, 2, 32'h222, 1);
        run_scenario("3 B seq2 corrupt CRC");
        check(dut.boot_done && !dut.boot_slot, "3 falls back to A");
        check(dut.u_dmem.mem[0] == 32'h111, "3 marker 0x111");

        // 5: A newer than B
        pack_slot(24'h000000, 5, 32'h111, 0);
        pack_slot(24'h020000, 3, 32'h222, 0);
        run_scenario("5 A seq5 B seq3");
        check(dut.boot_done && !dut.boot_slot, "5 boots slot A");
        check(dut.u_dmem.mem[0] == 32'h111, "5 marker 0x111");

        // 4: both erased -> fail, CPU held
        for (i = 0; i < 262144; i = i + 1) flash[i] = 8'hFF;
        run_scenario("4 both erased");
        check(dut.boot_fail && !dut.boot_done, "4 boot_fail asserted");
        check(cpu_fault, "4 cpu_fault pin driven");
        check(dut.u_dmem.mem[0] == 32'd0, "4 CPU never ran");

        if (errors == 0) $display("tb_boot_loader PASS");
        else $display("tb_boot_loader FAIL (%0d errors)", errors);
        $finish;
    end
endmodule
