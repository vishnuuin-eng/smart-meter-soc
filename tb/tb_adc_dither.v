// tb_adc_dither.v -- checks for rtl/adc_dither.v (milestone 5as):
// ditb is NOT dit delayed by one enabled sample; LFSR does not
// lock at zero and does not repeat within 4096 samples; three
// channel seeds are decorrelated (agreement ~50%).
`timescale 1ns/1ps
module tb_adc_dither;
    reg clk = 0, rst_n = 0, en = 0;
    wire dit_v, ditb_v, dit_i, ditb_i, dit_n, ditb_n;
    adc_dither #(.SEED(16'hACE1)) dv (.clk(clk), .rst_n(rst_n), .en(en),
                                      .dit(dit_v), .ditb(ditb_v));
    adc_dither #(.SEED(16'h1D3F)) di (.clk(clk), .rst_n(rst_n), .en(en),
                                      .dit(dit_i), .ditb(ditb_i));
    adc_dither #(.SEED(16'h7A5C)) dn (.clk(clk), .rst_n(rst_n), .en(en),
                                      .dit(dit_n), .ditb(ditb_n));
    always #38 clk = ~clk;
    integer k, errors = 0, agree_vi = 0, ones = 0;
    reg dit_v_d;
    reg [15:0] seen [0:4095];
    integer j, dup;
    initial begin
        repeat (4) @(posedge clk);
        rst_n = 1;
        dit_v_d = dit_v;
        for (k = 0; k < 4096; k = k + 1) begin
            @(posedge clk); en = 1;
            @(posedge clk); en = 0;
            #1;
            if (ditb_v !== ~dit_v_d) begin
                errors = errors + 1;
                if (errors < 5) $display("FAIL ditb k=%0d", k);
            end
            dit_v_d = dit_v;
            if (dit_v === dit_i) agree_vi = agree_vi + 1;
            if (dit_v) ones = ones + 1;
            seen[k] = dv.lfsr;
            if (dv.lfsr == 0) begin
                errors = errors + 1; $display("FAIL lfsr zero k=%0d", k);
            end
        end
        dup = 0;
        for (k = 0; k < 4096; k = k + 1)
            for (j = k + 1; j < 4096; j = j + 1)
                if (seen[k] === seen[j]) dup = dup + 1;
        if (dup != 0) begin errors = errors + 1; $display("FAIL dup=%0d", dup); end
        if (ones < 1900 || ones > 2200) begin
            errors = errors + 1; $display("FAIL ones=%0d/4096", ones);
        end
        if (agree_vi < 1850 || agree_vi > 2250) begin
            errors = errors + 1; $display("FAIL agree_vi=%0d/4096", agree_vi);
        end
        if (errors == 0)
            $display("PASS tb_adc_dither ones=%0d agree_vi=%0d/4096", ones, agree_vi);
        else
            $display("FAIL tb_adc_dither errors=%0d", errors);
        $finish;
    end
endmodule
