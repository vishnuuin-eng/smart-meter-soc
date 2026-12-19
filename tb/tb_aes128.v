// Testbench for rtl/aes128.v (milestone 5ai): FIPS-197 vectors
// enc+dec through the MMIO interface, key write-only, zeroize,
// irq, start-while-busy ignored, cycle counts.
// Run: iverilog -o sim_aes tb/tb_aes128.v rtl/aes128.v && vvp sim_aes
// (CXXRTL equivalent used when iverilog is unavailable:
//  tb/aes_cxxrtl_main.cc, same vectors/checks.)
`timescale 1ns/1ps
`default_nettype none
module tb_aes128;
    reg clk = 0, rst_n = 0, bus_req = 0, bus_we = 0;
    reg [5:2] bus_addr = 0;
    reg [31:0] bus_wdata = 0;
    wire [31:0] bus_rdata;
    wire irq;
    integer errors = 0, cycles;

    aes128 dut (.clk(clk), .rst_n(rst_n), .bus_req(bus_req),
                .bus_we(bus_we), .bus_addr(bus_addr),
                .bus_wdata(bus_wdata), .bus_rdata(bus_rdata), .irq(irq));
    always #50 clk = ~clk;

    task wr(input [3:0] a, input [31:0] d);
        begin
            @(negedge clk); bus_req = 1; bus_we = 1;
            bus_addr = a; bus_wdata = d;
            @(negedge clk); bus_req = 0; bus_we = 0;
        end
    endtask
    task rd(input [3:0] a, output [31:0] d);
        begin
            @(negedge clk); bus_req = 1; bus_we = 0; bus_addr = a;
            #10 d = bus_rdata;
            @(negedge clk); bus_req = 0;
        end
    endtask
    task load_block(input [127:0] key, input [127:0] data);
        begin
            wr(1, key[127:96]); wr(2, key[95:64]);
            wr(3, key[63:32]);  wr(4, key[31:0]);
            wr(5, data[127:96]); wr(6, data[95:64]);
            wr(7, data[63:32]);  wr(8, data[31:0]);
        end
    endtask
    task run(input enc, output [127:0] out);
        reg [31:0] st, o0, o1, o2, o3;
        begin
            wr(0, enc ? 32'h5 : 32'h6);  // start + irq_en
            cycles = 0;
            st = 0;
            while (!st[1] && cycles < 5000) begin
                @(posedge clk); cycles = cycles + 1;
                #10 st = {29'd0, 1'b0, dut.done_r, dut.busy};
            end
            if (!st[1]) begin
                $display("FAIL timeout enc=%0d", enc); errors = errors + 1;
            end
            if (!irq) begin
                $display("FAIL irq not asserted enc=%0d", enc);
                errors = errors + 1;
            end
            rd(9, o0); rd(10, o1); rd(11, o2); rd(12, o3);
            out = {o0, o1, o2, o3};
            $display("  %0s cycles=%0d", enc ? "enc" : "dec", cycles);
        end
    endtask
    task check(input [127:0] key, input [127:0] pt, input [127:0] ct);
        reg [127:0] out;
        begin
            load_block(key, pt); run(1, out);
            if (out !== ct) begin
                $display("FAIL enc key=%h got=%h exp=%h", key, out, ct);
                errors = errors + 1;
            end else $display("PASS enc key=%h..", key[127:96]);
            load_block(key, ct); run(0, out);
            if (out !== pt) begin
                $display("FAIL dec key=%h got=%h exp=%h", key, out, pt);
                errors = errors + 1;
            end else $display("PASS dec key=%h..", key[127:96]);
        end
    endtask

    reg [31:0] v;
    reg [127:0] out;
    initial begin
        repeat (4) @(posedge clk);
        rst_n = 1;
        // FIPS-197 C.1, all-zero, Appendix B
        check(128'h000102030405060708090a0b0c0d0e0f,
              128'h00112233445566778899aabbccddeeff,
              128'h69c4e0d86a7b0430d8cdb78070b4c55a);
        check(128'h0, 128'h0,
              128'h66e94bd4ef8a2c3b884cfa59ca342b2e);
        check(128'h2b7e151628aed2a6abf7158809cf4f3c,
              128'h3243f6a8885a308d313198a2e0370734,
              128'h3925841d02dc09fbdc118597196a0b32);
        // key/data write-only
        rd(1, v);
        if (v !== 0) begin $display("FAIL KEY readable"); errors = errors + 1; end
        rd(5, v);
        if (v !== 0) begin $display("FAIL DATA readable"); errors = errors + 1; end
        // zeroize clears result + done/irq
        wr(0, 32'h8);
        rd(9, v);
        if (v !== 0 || irq) begin
            $display("FAIL zeroize out=%h irq=%b", v, irq);
            errors = errors + 1;
        end else $display("PASS zeroize + write-only key/data");
        // start-while-busy ignored: start enc, immediately try dec
        load_block(128'h000102030405060708090a0b0c0d0e0f,
                   128'h00112233445566778899aabbccddeeff);
        wr(0, 32'h1);
        wr(0, 32'h2);  // busy: must be ignored
        cycles = 0;
        while (!dut.done_r && cycles < 5000) begin
            @(posedge clk); cycles = cycles + 1;
        end
        rd(9, v);
        if (v !== 32'h69c4e0d8) begin
            $display("FAIL busy-start out0=%h", v); errors = errors + 1;
        end else $display("PASS start-while-busy ignored");
        if (errors == 0) $display("tb_aes128 PASS");
        else $display("tb_aes128 FAIL errors=%0d", errors);
        $finish;
    end
endmodule
`default_nettype wire
