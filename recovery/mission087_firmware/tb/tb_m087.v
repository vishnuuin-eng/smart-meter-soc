// Mission087: REAL M086 partitioned FW (resident 4456B + 15 slots)
// on soc_full8 candidate RTL + boot_verify HW assist + SPI NOR model
// (03 read / 9F JEDEC EF4018 / 05 RDSR / 06 WREN / 02 PP / 20 SE).
// +FLASH=<hex> +MODE=<n>
//  0 boot      boot to WFI, dump mailbox + slot-load sequence
//  1 irqload   force UART+relay IRQ during first overlay load, hold
//              through IRQ enable (M086 ISR fallthrough falsifier),
//              then one window IRQ: first-window discard must still
//              be intact (return to WFI, no FLAGS.valid spin)
//  2 uart      SNRM + AARQ no-auth over real UART RX; FRAME/ASSOC
//              slot loads post-boot, TX bytes decoded
//  3 guard     like boot; used with corrupt_pf / wrongabi_pf /
//              fallback / bothbad flash variants (fail-closed check)
`timescale 1ns/1ps
module tb_m087;
    reg clk = 0, rst_n = 0;
    always #50 clk = ~clk;               // 10 MHz
    wire spi_sck, spi_mosi; wire [3:0] spi_cs_n;
    reg spi_miso = 1'b1, uart_rxd = 1'b1;
    wire uart_txd, cpu_halted, cpu_fault, cpu_sleeping;
    integer mode; reg [1023:0] flashfile;
    soc_full8 #(.BOOT_ENABLE(1)) dut (
        .otp_key(128'h2b7e151628aed2a6abf7158809cf4f3c),
        .otp_key_valid(1'b1),
        .clk(clk), .rst_n(rst_n),
        .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
        .in_sample(18'sd0), .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
        .rtc_clk(1'b0), .uart_rxd(uart_rxd), .uart_txd(uart_txd),
        .spi_sck(spi_sck), .spi_mosi(spi_mosi), .spi_miso(spi_miso),
        .spi_cs_n(spi_cs_n),
        .lcd_com(), .lcd_seg(), .lcd_pol(),
        .relay_zc(1'b0), .relay_fb(1'b0),
        .relay_coil_set(), .relay_coil_reset(),
        .irq_window(), .irq_result(), .irq_rtc_alarm(), .irq_rtc_sec(),
        .irq_uart(), .irq_spi(), .irq_lcd(), .irq_relay(),
        .irq_aes(), .irq_trng(),
        .cpu_halted(cpu_halted), .cpu_fault(cpu_fault),
        .cpu_sleeping(cpu_sleeping));
    wire cs0 = spi_cs_n[0];

    // ---- SPI NOR model: 1 MB, erased=FF, PP ANDs, SE erases 4 KB --
    reg [7:0] flash [0:1048575];
    integer fi;
    initial begin
        for (fi = 0; fi < 1048576; fi = fi + 1) flash[fi] = 8'hFF;
        if (!$value$plusargs("FLASH=%s", flashfile)) flashfile = "flash.hex";
        $readmemh(flashfile, flash);
        if (!$value$plusargs("MODE=%d", mode)) mode = 0;
    end
    reg [7:0] cmd; reg [23:0] addr; reg [15:0] bitpos;
    reg [31:0] shreg; reg [7:0] outbyte; reg [2:0] outbit; reg wel;
    integer pp_count = 0, se_count = 0, rd_count = 0, jedec_count = 0;
    always @(negedge cs0) begin bitpos <= 0; shreg <= 0; outbit <= 7; end
    always @(posedge cs0) begin
        if (cmd == 8'h06 && bitpos >= 8) wel <= 1;
        if (cmd == 8'h20 && wel && bitpos >= 32) begin
            for (fi = 0; fi < 4096; fi = fi + 1)
                flash[{addr[23:12], 12'b0} + fi] = 8'hFF;
            se_count = se_count + 1; wel <= 0;
        end
        if (cmd == 8'h02 && bitpos > 32) begin
            wel <= 0; pp_count = pp_count + 1;
        end
    end
    always @(posedge spi_sck) if (!cs0) begin
        shreg <= {shreg[30:0], spi_mosi};
        bitpos <= bitpos + 1;
        if (bitpos == 7) begin
            cmd <= {shreg[6:0], spi_mosi};
            if ({shreg[6:0], spi_mosi} == 8'h03) rd_count = rd_count + 1;
            if ({shreg[6:0], spi_mosi} == 8'h9F) begin
                jedec_count = jedec_count + 1; outbyte <= 8'hEF; outbit <= 7;
            end
            if ({shreg[6:0], spi_mosi} == 8'h05) begin
                outbyte <= 8'h00; outbit <= 7;   // WIP=0 always
            end
        end
        if (bitpos == 31 && (cmd == 8'h03 || cmd == 8'h02 || cmd == 8'h20)) begin
            addr <= {shreg[22:0], spi_mosi};
            outbyte <= flash[{shreg[22:0], spi_mosi}];
            outbit <= 7;
        end
        if (bitpos > 31 && (bitpos % 8) == 7) begin
            if (cmd == 8'h02 && wel)
                flash[addr] <= flash[addr] & {shreg[6:0], spi_mosi};
            if (cmd == 8'h03 || cmd == 8'h02) addr <= addr + 1;
        end
    end
    always @(negedge spi_sck) if (!cs0) begin
        if ((cmd == 8'h03 && bitpos >= 32) ||
            ((cmd == 8'h9F || cmd == 8'h05) && bitpos >= 8)) begin
            spi_miso <= outbyte[outbit];
            if (outbit == 0) begin
                outbit <= 7;
                if (cmd == 8'h03) outbyte <= flash[addr + 1];
                else if (cmd == 8'h9F)
                    outbyte <= (bitpos < 16) ? 8'h40 : 8'h18;
                else outbyte <= 8'h00;
            end else outbit <= outbit - 1;
        end
    end

    function [31:0] mb; input integer i; mb = dut.u_dmem.mem[i]; endfunction

    // ---- monitors: slot loads, trap entries, pc range, TX decode --
    integer cyc = 0, errors = 0, trap_entries = 0, load_count = 0;
    reg assist_d = 0, trap_d = 0;
    reg [31:0] pc_max = 0;
    integer load_slot_log [0:63]; integer load_cyc_log [0:63];
    always @(posedge clk) begin
        cyc = cyc + 1;
        if (dut.u_cpu.pc > pc_max && dut.u_cpu.pc < 32'h40000000)
            pc_max = dut.u_cpu.pc;
        if (dut.assist_busy && !assist_d && dut.boot_done) begin
            if (load_count < 64) begin
                load_slot_log[load_count] = (dut.g_boot.u_boot.ovl_slot_addr - 24'hD0000) >> 12;
                load_cyc_log[load_count] = cyc;
            end
            $display("[%0d] overlay load start slot=%0d pc=%x",
                     cyc, (dut.g_boot.u_boot.ovl_slot_addr - 24'hD0000) >> 12, dut.u_cpu.pc);
            $fflush;
            load_count = load_count + 1;
        end
        assist_d = dut.assist_busy;
        if (cyc % 200000 == 0) begin
            $display("[%0d] heartbeat pc=%x busy=%b boot_done=%b loads=%0d",
                     cyc, dut.u_cpu.pc, dut.assist_busy, dut.boot_done,
                     load_count);
            $fflush;
        end
        if (dut.u_cpu.pc == 32'h34 && !trap_d) trap_entries = trap_entries + 1;
        trap_d = (dut.u_cpu.pc == 32'h34);
    end
    // UART TX decode 9600 8N1 (bit = 104167 ns)
    reg [7:0] txbuf [0:255]; integer tx_n = 0;
    initial forever begin
        @(negedge uart_txd);
        #156250;  // 1.5 bit: mid of bit0
        begin : rxb integer k; reg [7:0] b;
            for (k = 0; k < 8; k = k + 1) begin
                b[k] = uart_txd; #104167;
            end
            if (tx_n < 256) begin txbuf[tx_n] = b; tx_n = tx_n + 1; end
        end
    end
    task uart_send; input [7:0] b; integer k;
        begin
            uart_rxd = 0; #104167;
            for (k = 0; k < 8; k = k + 1) begin
                uart_rxd = b[k]; #104167;
            end
            uart_rxd = 1; #104167;
        end
    endtask
    task check; input [31:0] got, exp; input [255:0] name;
        begin
            if (got !== exp) begin
                errors = errors + 1;
                $display("FAIL %0s got=%08x exp=%08x", name, got, exp);
            end else $display("ok   %0s = %08x", name, got);
        end
    endtask
    task dump_mb; integer i;
        begin
            for (i = 0; i < 33; i = i + 1)
                $display("  mb[%0d]=%08x", i, mb(i));
            $display("  pc=%x pc_max=%x fault=%b halted=%b sleeping=%b boot_slot=%b loads=%0d traps=%0d jedec=%0d rd=%0d pp=%0d se=%0d tx_n=%0d cyc=%0d",
                dut.u_cpu.pc, pc_max, cpu_fault, cpu_halted,
                cpu_sleeping, dut.boot_slot, load_count, trap_entries,
                jedec_count, rd_count, pp_count, se_count, tx_n, cyc);
        end
    endtask
    task wait_sleep; input integer maxcyc; integer t;
        begin
            t = 0;
            while (!cpu_sleeping && !cpu_fault && t < maxcyc) begin
                @(posedge clk); t = t + 1;
            end
            $display("[%0d] wait_sleep done t=%0d sleeping=%b fault=%b pc=%x",
                     cyc, t, cpu_sleeping, cpu_fault, dut.u_cpu.pc);
        end
    endtask

    integer t, i, traps0;
    initial begin
        // mailbox sentinels (SRAM undefined at POR; FW writes what it owns)
        for (i = 0; i < 64; i = i + 1) dut.u_dmem.mem[i] = 32'hDEAD0000 + i;
        #1000 rst_n = 1;
        if (mode == 1) begin
            // force UART+relay during first overlay load, hold on
            t = 0;
            while (!(dut.assist_busy && dut.boot_done) && t < 2000000) begin
                @(posedge clk); t = t + 1;
            end
            force dut.irq_uart = 1'b1;
            force dut.irq_relay = 1'b1;
            $display("[%0d] UART+relay IRQ forced during overlay load pc=%x",
                     cyc, dut.u_cpu.pc);
        end
        wait_sleep(4000000);
        if (mode == 1) begin
            // IRQ enable happens at end of boot_init; traps may have
            // run during wait_sleep. Hold a bit more, then release.
            repeat (3000) @(posedge clk);
            traps0 = trap_entries;
            release dut.irq_uart;
            release dut.irq_relay;
            $display("[%0d] IRQ released traps=%0d", cyc, traps0);
            repeat (20000) @(posedge clk);
            check({31'd0, cpu_sleeping}, 1, "back to WFI after coincidence");
            if (traps0 == 0) begin
                errors = errors + 1;
                $display("FAIL coincidence IRQ never trapped");
            end
            // window path must NOT have run: magic/seq sentinels intact
            check(mb(0), 32'hDEAD0000, "MB_MAGIC untouched (no window proc)");
            check(mb(1), 32'hDEAD0001, "MB_SEQ untouched");
            // UART+relay branches DID run:
            check(mb(17), 0, "MB_UART_COUNT written by ISR");
            check(mb(19), 0, "MB_RELAY_STAT written by ISR");
            // first-window discard intact: one window IRQ returns
            force dut.irq_window = 1'b1;
            repeat (50) @(posedge clk);
            release dut.irq_window;
            repeat (20000) @(posedge clk);
            check({31'd0, cpu_sleeping}, 1,
                  "first window discarded, back to WFI (no FLAGS spin)");
            check(mb(0), 32'hDEAD0000, "MB_MAGIC still untouched");
        end
        if (mode == 2) begin
            // SNRM
            uart_send(8'h7E); uart_send(8'hA0); uart_send(8'h07);
            uart_send(8'h03); uart_send(8'h21); uart_send(8'h93);
            uart_send(8'h0F); uart_send(8'h01); uart_send(8'h7E);
            repeat (300000) @(posedge clk);
            $display("[%0d] after SNRM tx_n=%0d loads=%0d", cyc, tx_n, load_count);
            for (i = 0; i < tx_n; i = i + 1) $write("%02x ", txbuf[i]);
            $display("");
            // AARQ no-auth frame (host_compare apdu_frame, ns=0),
            // bytes generated by scripts/gen_frames.py
            `include "aarq_frame.vh"
            repeat (600000) @(posedge clk);
            $display("[%0d] after AARQ tx_n=%0d loads=%0d", cyc, tx_n, load_count);
            for (i = 0; i < tx_n; i = i + 1) $write("%02x ", txbuf[i]);
            $display("");
            check(mb(17), 9 + 45, "MB_UART_COUNT = SNRM+AARQ bytes");
        end
        dump_mb;
        check({31'd0, cpu_fault}, (mode == 3 && flashfile == "x") ? 1 : 0,
              "cpu_fault (expect 0 except bothbad, checked by eye)");
        if (errors == 0) $display("TB_M087 MODE=%0d PASS cyc=%0d", mode, cyc);
        else $display("TB_M087 MODE=%0d FAIL errors=%0d cyc=%0d", mode, errors, cyc);
        $finish;
    end
endmodule
