// Mission069 candidate TB: soc_full8 + boot_verify + SPI flash
// model. Scenario via +FLASH=<hex> +MODE=<n>:
//  0 normal    A(seq2) boots, ovl1 ok, ovl2 corrupt fail-closed,
//              IRQ during overlay, fetch gate faults after
//  1 fallback  A MAC corrupt -> B(seq1) boots, same FW checks
//  2 bothbad   boot_fail, CPU held, mailbox never written
//  3 wrongabi  overlay abi mismatch -> call returns -1
//  4 wrongslot overlay slot_id mismatch -> call returns -1
//  5 big       Mission070: resident 4548B (main >=0x1000),
//              IRQ forced DURING overlay load (assist_busy),
//              hot ISR+poll in bank0 must not fault
`timescale 1ns/1ps
module tb_soc_full8;
    reg clk = 0, rst_n = 0;
    always #50 clk = ~clk;               // 10 MHz
    wire spi_sck, spi_mosi, spi_cs_n0;
    wire [3:0] spi_cs_n;
    reg spi_miso = 1'b1;
    wire cpu_halted, cpu_fault, cpu_sleeping, irq_uart_w;
    integer mode;
    reg [1023:0] flashfile;

    soc_full8 #(.BOOT_ENABLE(1)) dut (
        .otp_key(128'h2b7e151628aed2a6abf7158809cf4f3c),
        .otp_key_valid(1'b1),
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
        .irq_uart(irq_uart_w), .irq_spi(), .irq_lcd(), .irq_relay(),
        .irq_aes(), .irq_trng(),
        .cpu_halted(cpu_halted), .cpu_fault(cpu_fault),
        .cpu_sleeping(cpu_sleeping));
    assign spi_cs_n0 = spi_cs_n[0];

    // ---- SPI NOR flash model (read 0x03, mode 0) ----
    reg [7:0] flash [0:1048575];
    integer fi;
    initial begin
        for (fi = 0; fi < 1048576; fi = fi + 1) flash[fi] = 8'hFF;
        if (!$value$plusargs("FLASH=%s", flashfile))
            flashfile = "flash.hex";
        $readmemh(flashfile, flash);
        if (!$value$plusargs("MODE=%d", mode)) mode = 0;
    end
    reg [31:0] shreg; reg [15:0] bitpos; reg [23:0] rdaddr;
    reg [7:0] outbyte; reg [2:0] outbit;
    always @(negedge spi_cs_n0) begin
        bitpos <= 0; shreg <= 0; outbit <= 7;
    end
    always @(posedge spi_sck) begin
        if (!spi_cs_n0) begin
            shreg <= {shreg[30:0], spi_mosi};
            bitpos <= bitpos + 1;
            if (bitpos == 31) begin
                rdaddr <= {shreg[22:0], spi_mosi};
                outbyte <= flash[{shreg[22:0], spi_mosi}];
                outbit <= 7;
            end
        end
    end
    always @(negedge spi_sck) begin
        if (!spi_cs_n0 && bitpos >= 32) begin
            spi_miso <= outbyte[outbit];
            if (outbit == 0) begin
                rdaddr <= rdaddr + 1;
                outbyte <= flash[rdaddr + 1];
                outbit <= 7;
            end else outbit <= outbit - 1;
        end
    end

    // mailbox peek (dmem word i at 0x4000+4i)
    function [31:0] mb; input integer i;
        mb = dut.u_dmem.mem[i];
    endfunction

    integer errors = 0;
    task check; input [31:0] got, exp; input [255:0] name;
        begin
            if (got !== exp) begin
                errors = errors + 1;
                $display("FAIL %0s got=%08x exp=%08x", name, got, exp);
            end else $display("ok   %0s = %08x", name, got);
        end
    endtask

    integer t; reg irq_sent;
    initial begin
        #1000 rst_n = 1;
        if (mode == 2) begin
            // bothbad: wait for boot_fail, CPU must never run
            t = 0;
            while (!cpu_fault && t < 3000000) begin @(posedge clk); t = t + 1; end
            check({31'd0, cpu_fault}, 32'd1, "boot_fail asserted");
            check(mb(0), 32'd0, "mailbox untouched (CPU held)");
            check(dut.u_cpu.pc, 32'd0, "pc held at 0");
        end else begin
            // wait mailbox done marker, pulse IRQ during overlay
            irq_sent = 0; t = 0;
            while (mb(6) !== 32'hD09E && t < 8000000) begin
                repeat (20) @(posedge clk); t = t + 20;
                if (!irq_sent && mode == 5 && dut.assist_busy &&
                    dut.boot_done && dut.u_cpu.pc < 32'h1000) begin
                    force dut.irq_uart = 1'b1;
                    repeat (50) @(posedge clk);
                    release dut.irq_uart;
                    irq_sent = 1;
                    $display("IRQ forced during overlay LOAD at pc=%x",
                             dut.u_cpu.pc);
                end
                if (!irq_sent && dut.u_cpu.pc >= 32'h1400 &&
                    dut.u_cpu.pc < 32'h2000) begin
                    force dut.irq_uart = 1'b1;
                    repeat (50) @(posedge clk);
                    release dut.irq_uart;
                    irq_sent = 1;
                    $display("IRQ forced during overlay at pc=%x",
                             dut.u_cpu.pc);
                end
            end
            check(mb(0), 32'hB007, "resident booted");
            if (mode == 0 || mode == 1 || mode == 5) begin
                check(mb(1), 32'd42, "overlay entry return");
                check(mb(2), 32'h1AD23894, "overlay ctx result");
                if (mb(3) == 0) begin
                    errors = errors + 1;
                    $display("FAIL IRQ during overlay not taken");
                end else $display("ok   IRQ during overlay count=%0d", mb(3));
            end else begin
                check(mb(1), 32'hFFFFFFFF, "bad overlay rejected -1");
            end
            check(mb(4), 32'hFFFFFFFF, "corrupt slot2 fail-closed -1");
            check(mb(5), 32'd0, "loaded slot cleared");
            check(mb(6), 32'hD09E, "sequence done");
            // fetch gate: resident jumps to invalid window -> fault
            repeat (2000) @(posedge clk);
            check(mb(7), 32'd0, "never executed invalid overlay");
            // illegal-instr fetch -> CPU fault+halt, pc frozen at
            // gate address, payload never executed (mb7==0 above)
            if (!cpu_fault || dut.u_cpu.pc !== 32'h1400) begin
                errors = errors + 1;
                $display("FAIL fetch gate: fault=%b pc=%x",
                         cpu_fault, dut.u_cpu.pc);
            end else $display("ok   fetch gate fault+halt pc=%x",
                              dut.u_cpu.pc);
            if (mode == 1)
                check({31'd0, dut.boot_slot}, 32'd1, "fell back to slot B");
            if (mode == 0 || mode == 5)
                check({31'd0, dut.boot_slot}, 32'd0, "booted slot A seq2");
            if (mode == 5 && !irq_sent) begin
                errors = errors + 1;
                $display("FAIL IRQ during load never forced");
            end
        end
        if (errors == 0) $display("TB_SOC_FULL8 MODE=%0d PASS", mode);
        else $display("TB_SOC_FULL8 MODE=%0d FAIL errors=%0d", mode, errors);
        $finish;
    end
endmodule
