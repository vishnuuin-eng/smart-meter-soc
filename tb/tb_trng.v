// Testbench for rtl/trng.v (milestone 5al). Drives raw_bit directly
// (the RO loop cannot run in zero-delay simulation; see
// rtl/ro_entropy.v). DIV_LOG2=1 for speed. Same checks as
// tb/trng_cxxrtl_main.cc, which is what runs when iverilog is absent.
`timescale 1ns/1ps
`default_nettype none
module tb_trng;
    reg clk = 0, rst_n = 0, raw_bit = 0;
    reg bus_req = 0, bus_we = 0;
    reg [5:2] bus_addr = 0;
    reg [31:0] bus_wdata = 0;
    wire [31:0] bus_rdata;
    wire ro_enable, irq;
    integer errors = 0, fed, i;
    reg [31:0] st, w0, w1, xs;

    trng #(.DIV_LOG2(1)) dut (
        .clk(clk), .rst_n(rst_n), .raw_bit(raw_bit),
        .ro_enable(ro_enable), .bus_req(bus_req), .bus_we(bus_we),
        .bus_addr(bus_addr), .bus_wdata(bus_wdata),
        .bus_rdata(bus_rdata), .irq(irq));

    always #5 clk = ~clk;

    task wr(input [5:2] a, input [31:0] d);
        begin
            @(negedge clk); bus_req = 1; bus_we = 1;
            bus_addr = a; bus_wdata = d;
            @(negedge clk); bus_req = 0; bus_we = 0;
        end
    endtask
    task rd(input [5:2] a, output [31:0] d);
        begin
            @(negedge clk); bus_req = 1; bus_we = 0; bus_addr = a;
            #1 d = bus_rdata;
            @(negedge clk); bus_req = 0;
        end
    endtask
    // Background feeder (5am fix): the original feed()+rd() loop held
    // raw_bit constant across each 2-cycle bus read, duplicating
    // every sample -- von Neumann pairs were all 00/11 and discarded,
    // so the bench could never pass under a timing simulator (it had
    // only ever run as CXXRTL). raw_bit now advances every DIV=2
    // clks from a mode-selected source, independent of bus traffic,
    // like the real asynchronous RO output.
    integer mode = 0;   // 0=prng 1=stuck-1 2=alternating
    reg alt = 0;
    always begin
        @(negedge clk); @(negedge clk);
        case (mode)
            1: raw_bit = 1'b1;
            2: begin alt = ~alt; raw_bit = alt; end
            default: begin
                xs = xs ^ (xs << 13); xs = xs ^ (xs >> 17);
                xs = xs ^ (xs << 5);
                raw_bit = xs[31];
            end
        endcase
    end
    task feed(input b);   // wait ~1 sample period (feeder drives)
        begin repeat (2) @(posedge clk); #1; end
    endtask
    task feed_prng;
        begin feed(1'b0); end
    endtask
    task check(input [31:0] cond, input [255:0] msg);  // 5am: was 1-bit, st&4 truncated to 0
        begin
            if (!cond) begin
                $display("FAIL %0s", msg); errors = errors + 1;
            end
        end
    endtask

    initial begin
        xs = 32'h12345678;
        repeat (4) @(posedge clk); rst_n = 1;

        // good stream -> startup + data
        wr(0, 32'h3);
        check(ro_enable === 1'b1, "ro_enable on");
        fed = 0; st = 0;
        while (!(st & 32'h4) && fed < 20000) begin
            feed_prng; fed = fed + 1; rd(0, st);
        end
        check(st & 32'h4, "data_ready good stream");
        check(st & 32'h2, "startup_done");
        check(!(st & 32'h8), "no fail good stream");
        check(irq === 1'b1, "irq data_ready");
        rd(1, w0);
        fed = 0; st = 0;
        while (!(st & 32'h4) && fed < 20000) begin
            feed_prng; fed = fed + 1; rd(0, st);
        end
        rd(1, w1);
        check(w0 !== w1, "words differ");
        check(w0 !== 32'd0 && w0 !== 32'hFFFFFFFF, "word not constant");

        // disable zeroizes
        wr(0, 32'h0); rd(0, st);
        check(!(st & 32'h4), "fifo zeroized on disable");
        check(ro_enable === 1'b0, "ro_enable off");

        // stuck-at-1 -> RCT fail
        mode = 1; wr(0, 32'h3); fed = 0; st = 0;
        while (!(st & 32'h8) && fed < 200) begin
            feed(1'b1); fed = fed + 1; rd(0, st);
        end
        check(st & 32'h8, "RCT fail stuck");
        check(fed <= 60, "RCT fail fast");
        wr(0, 32'h7); rd(0, st);
        check(st & 32'h8, "clear_fail ignored while enabled");
        wr(0, 32'h0); wr(0, 32'h4); rd(0, st);
        check(!(st & 32'h8), "fail cleared while disabled");

        // alternating -> transition fail, no startup
        mode = 2; wr(0, 32'h3); fed = 0; st = 0;
        while (!(st & 32'h8) && fed < 2000) begin
            feed(fed[0]); fed = fed + 1; rd(0, st);
        end
        check(st & 32'h8, "transition fail alternating");
        check(!(st & 32'h2), "no startup alternating");
        wr(0, 32'h0); wr(0, 32'h4);

        if (errors == 0) $display("tb_trng PASS");
        else $display("tb_trng FAIL errors=%0d", errors);
        $finish;
    end
endmodule
`default_nettype wire
