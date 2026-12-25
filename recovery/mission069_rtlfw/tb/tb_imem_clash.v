// Mission073: macro-timing collision test (owner gap).
// Full soc_full8 compiled with GF180_SRAM_MACRO + synchronous
// macro model (tb/sram_macro_model.v: Q valid cycle after address,
// stale-hold on write). CPU data-reads bank1 constants while TB
// forces boot_verify assist writes to bank1 (overlay window
// 0x1500) colliding with the read wait cycle:
//   read 0x1200: 1-cycle clash in wait cycle
//   read 0x1204: 3-cycle clash spanning wait cycle
//   read 0x0800: bank0 read, assist writes bank1 (no clash)
// Pre-fix bus_ready stalled only the clash cycle itself, so the
// CPU sampled Q from the assist-write address cycle (stale).
// Fix must re-present the read address for a full cycle after the
// clash ends before asserting bus_ready.
`timescale 1ns/1ps
module tb_imem_clash;
    reg clk = 0, rst_n = 0;
    always #50 clk = ~clk;
    wire [3:0] spi_cs_n;
    wire cpu_halted, cpu_fault, cpu_sleeping;
    soc_full8 #(.BOOT_ENABLE(0)) dut (
        .otp_key(128'd0), .otp_key_valid(1'b0),
        .clk(clk), .rst_n(rst_n),
        .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
        .in_sample(18'sd0), .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
        .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(),
        .spi_sck(), .spi_mosi(), .spi_miso(1'b1), .spi_cs_n(spi_cs_n),
        .lcd_com(), .lcd_seg(), .lcd_pol(),
        .relay_zc(1'b0), .relay_fb(1'b0),
        .relay_coil_set(), .relay_coil_reset(),
        .irq_window(), .irq_result(), .irq_rtc_alarm(), .irq_rtc_sec(),
        .irq_uart(), .irq_spi(), .irq_lcd(), .irq_relay(),
        .irq_aes(), .irq_trng(),
        .cpu_halted(cpu_halted), .cpu_fault(cpu_fault),
        .cpu_sleeping(cpu_sleeping));

    reg [31:0] prog [0:63];
    integer i, lane;
    task put_b0; input [9:0] a; input [31:0] v; begin
        dut.u_imem.g_lane[0].u_b0.mem[a] = v[7:0];
        dut.u_imem.g_lane[1].u_b0.mem[a] = v[15:8];
        dut.u_imem.g_lane[2].u_b0.mem[a] = v[23:16];
        dut.u_imem.g_lane[3].u_b0.mem[a] = v[31:24];
    end endtask
    task put_b1; input [9:0] a; input [31:0] v; begin
        dut.u_imem.g_lane[0].u_b1.mem[a] = v[7:0];
        dut.u_imem.g_lane[1].u_b1.mem[a] = v[15:8];
        dut.u_imem.g_lane[2].u_b1.mem[a] = v[23:16];
        dut.u_imem.g_lane[3].u_b1.mem[a] = v[31:24];
    end endtask
    function [31:0] mb; input integer w; begin
        mb = {dut.u_dmem.g_lane[3].u_lane.mem[w],
              dut.u_dmem.g_lane[2].u_lane.mem[w],
              dut.u_dmem.g_lane[1].u_lane.mem[w],
              dut.u_dmem.g_lane[0].u_lane.mem[w]};
    end endfunction

    // clash injector: on first sight of the target bus read
    // (cycle A = address-presentation cycle, ready=0), force
    // assist write from that cycle onward: the macro port takes
    // the write address, so the read address is never presented
    // during the clash; Q afterwards is stale unless RTL
    // re-presents the read address after the clash ends.
    reg done1200 = 0, done1204 = 0, done0800 = 0, done1208 = 0;
    task clash; input integer cycles; begin
        force dut.boot_wr_en = 1'b1;
        force dut.boot_wr_addr = 11'h540;      // 0x1500 overlay
        force dut.boot_wr_data = 32'hBAD0BAD0;
        force dut.assist_busy = 1'b1;
        repeat (cycles) @(negedge clk);
        release dut.boot_wr_en;
        release dut.boot_wr_addr;
        release dut.boot_wr_data;
        release dut.assist_busy;
    end endtask
    initial begin : injector
        forever begin
            @(negedge clk);
            if (dut.bus_req && !dut.bus_we && !done1200 &&
                dut.bus_addr == 32'h1200) begin
                done1200 = 1;
                clash(1);
                $display("clash 1cyc injected on read 0x1200");
            end else if (dut.bus_req && !dut.bus_we && !done1204 &&
                dut.bus_addr == 32'h1204) begin
                done1204 = 1;
                clash(3);
                $display("clash 3cyc injected on read 0x1204");
            end else if (dut.bus_req && !dut.bus_we && !done1208 &&
                dut.bus_addr == 32'h1208) begin
                done1208 = 1;
                @(negedge clk); clash(1);
                $display("clash 1cyc in wait cycle on read 0x1208");
            end else if (dut.bus_req && !dut.bus_we && !done0800 &&
                dut.bus_addr == 32'h0800) begin
                done0800 = 1;
                clash(2);
                $display("assist bank1 write during bank0 read 0x0800");
            end
        end
    end

`ifdef CLASH_DEBUG
    always @(negedge clk)
        if (dut.bus_req)
            $display("t=%0t pc=%x addr=%x we=%b ready=%b wait=%b clash=%b wr_en=%b q=%08x",
                     $time, dut.u_cpu.pc, dut.bus_addr, dut.bus_we,
                     dut.bus_ready, dut.dmem_wait, dut.imem_wr_clash,
                     dut.boot_wr_en, dut.imem_q);
`endif
    integer errors = 0, t;
    task check; input [31:0] got, exp; input [255:0] name; begin
        if (got !== exp) begin
            errors = errors + 1;
            $display("FAIL %0s got=%08x exp=%08x", name, got, exp);
        end else $display("ok   %0s = %08x", name, got);
    end endtask
    initial begin
        for (i = 0; i < 64; i = i + 1) prog[i] = 32'h00000013;
        $readmemh("tb/clash_prog.hex", prog);
        for (i = 0; i < 64; i = i + 1) put_b0(i[9:0], prog[i]);
        put_b1(10'h080, 32'hC0FFEE11);   // 0x1200
        put_b1(10'h081, 32'h12345678);   // 0x1204
        put_b0(10'h200, 32'h0B0B0B0B);   // 0x0800
        put_b1(10'h082, 32'h5A5AA5A5);   // 0x1208
        #1000 rst_n = 1;
        t = 0;
        while (mb(4) !== 32'hD09E && t < 200000) begin
            @(posedge clk); t = t + 1;
        end
        check(mb(0), 32'hC0FFEE11, "bank1 read 1cyc clash");
        check(mb(1), 32'h12345678, "bank1 read 3cyc clash");
        check(mb(2), 32'h0B0B0B0B, "bank0 read bank1 write");
        check(mb(3), 32'h5A5AA5A5, "bank1 read wait-cyc clash");
        check(mb(4), 32'hD09E, "sequence done");
        if (!done1200 || !done1204 || !done0800 || !done1208) begin
            errors = errors + 1;
            $display("FAIL clash not injected %b%b%b%b",
                     done1200, done1204, done0800, done1208);
        end
        if (errors == 0) $display("TB_IMEM_CLASH PASS");
        else $display("TB_IMEM_CLASH FAIL errors=%0d", errors);
        $finish;
    end
endmodule
