// tb_droop_comp.v -- checks for rtl/droop_comp.v (milestone 5au).
// 1) Bit-exact vs the Python fixed-point model
//    (adc/run_droop.py part 3): 256 triples from droop_in.hex
//    (50/550/2450 Hz droop-scaled sines, full-scale step,
//    random neutral channel) vs droop_expected.hex incl. sat.
// 2) DC settles exactly (no limit cycle) on all channels.
// 3) out_valid latency 211 clk cycles after in_valid, 1-cycle pulse.
`timescale 1ns/1ps
module tb_droop_comp;
    reg clk = 0, rst_n = 0, in_valid = 0;
    reg signed [17:0] v_in = 0, i_in = 0, n_in = 0;
    wire out_valid, sat;
    wire signed [17:0] v_out, i_out, n_out;
    droop_comp dut (.clk(clk), .rst_n(rst_n), .in_valid(in_valid),
                    .v_in(v_in), .i_in(i_in), .n_in(n_in),
                    .out_valid(out_valid), .v_out(v_out),
                    .i_out(i_out), .n_out(n_out), .sat(sat));
    always #38 clk = ~clk;   // ~13.16 MHz, mclk-like

    reg [53:0] vec_in [0:255];
    reg [54:0] vec_exp [0:255];
    integer k, errors = 0, sat_seen = 0, lat;
    reg signed [17:0] ev, ei, en;

    task send_and_check;
        input signed [17:0] xv, xi, xn;
        input signed [17:0] yv, yi, yn;
        input esat;
        begin
            @(negedge clk);
            v_in = xv; i_in = xi; n_in = xn; in_valid = 1;
            @(negedge clk); in_valid = 0;
            lat = 0;
            while (!out_valid && lat < 300) begin
                @(posedge clk); #1; lat = lat + 1;
            end
            if (!out_valid) begin
                errors = errors + 1;
                $display("FAIL no out_valid");
            end else begin
                if (lat != 211) begin
                    errors = errors + 1;
                    $display("FAIL latency %0d (expect 211)", lat);
                end
                if (v_out !== yv || i_out !== yi || n_out !== yn ||
                    sat !== esat) begin
                    errors = errors + 1;
                    if (errors < 8)
                        $display("FAIL got v=%0d i=%0d n=%0d sat=%b expect v=%0d i=%0d n=%0d sat=%b",
                                 v_out, i_out, n_out, sat,
                                 yv, yi, yn, esat);
                end
                if (sat) sat_seen = sat_seen + 1;
            end
            @(posedge clk); #1;
            if (out_valid) begin
                errors = errors + 1;
                $display("FAIL out_valid not 1-cycle pulse");
            end
        end
    endtask

    initial begin
        $readmemh("droop_in.hex", vec_in);
        $readmemh("droop_expected.hex", vec_exp);
        repeat (4) @(posedge clk);
        rst_n = 1;
        repeat (600) @(posedge clk);  // reset flush (2 dummy samples)
        for (k = 0; k < 256; k = k + 1) begin
            ev = vec_exp[k][53:36];
            ei = vec_exp[k][35:18];
            en = vec_exp[k][17:0];
            send_and_check(vec_in[k][53:36], vec_in[k][35:18],
                           vec_in[k][17:0], ev, ei, en,
                           vec_exp[k][54]);
        end
        if (sat_seen == 0) begin
            errors = errors + 1;
            $display("FAIL saturation never exercised");
        end
        // DC exact settle after reset (fresh state)
        rst_n = 0; repeat (4) @(posedge clk); rst_n = 1;
        repeat (600) @(posedge clk);  // reset flush
        for (k = 0; k < 120; k = k + 1) begin
            @(negedge clk);
            v_in = 18'sd65536; i_in = -18'sd40000; n_in = 18'sd1;
            in_valid = 1;
            @(negedge clk); in_valid = 0;
            wait (out_valid); @(posedge clk); #1;
        end
        if (v_out !== 18'sd65536 || i_out !== -18'sd40000 ||
            n_out !== 18'sd1 || sat !== 1'b0) begin
            errors = errors + 1;
            $display("FAIL DC settle v=%0d i=%0d n=%0d sat=%b",
                     v_out, i_out, n_out, sat);
        end
        if (errors == 0)
            $display("PASS tb_droop_comp (256 vectors bit-exact, %0d saturated, DC exact)", sat_seen);
        else
            $display("FAIL tb_droop_comp errors=%0d", errors);
        $finish;
    end
endmodule
