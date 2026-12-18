// tb_adc_timing.v -- milestone 5v: digital ADC phase/enable generator.
// mclk = 13.1072 MHz (76.2939 ns slot), fs = 819.2 kHz.
// Checks the exact phase map over several cycles, non-overlap, enable
// timing margins vs the step-11 comparator decision times, and safe
// park/restart on enable drop and reset.
`timescale 1ns/1ps
module tb_adc_timing;
    reg clk = 0, rst_n = 0, enable = 0;
    wire phi1, phi2, comp_clk1n, comp_clk2, latch_en, bit_valid, fs_tick;
    integer errors = 0, checks = 0;
    integer slot_i, cyc;
    real t_phi2_rise, t_en_rise, t_en_fall, t_clk2_rise, t_phi1_rise;
    real t_prev_fs, period_ns;

    adc_timing dut (.clk(clk), .rst_n(rst_n), .enable(enable),
        .phi1(phi1), .phi2(phi2), .comp_clk1n(comp_clk1n),
        .comp_clk2(comp_clk2), .latch_en(latch_en),
        .bit_valid(bit_valid), .fs_tick(fs_tick));

    always #38.14697265625 clk = ~clk;   // 13.1072 MHz

    task check(input cond, input [255:0] name);
        begin
            checks = checks + 1;
            if (!cond) begin
                errors = errors + 1;
                $display("FAIL: %0s (t=%0.1f ns)", name, $realtime);
            end
        end
    endtask

    // expected {phi1,phi2,clk2,en,bit_valid,fs_tick} per slot
    function [5:0] expect_map(input integer s);
        begin
            expect_map = {
                (s <= 6),
                (s >= 8) && (s <= 14),
                (s >= 9) && (s <= 13),
                (s == 13),
                (s == 15),
                (s == 0)
            };
        end
    endfunction

    initial begin
        // ---- reset park ----
        repeat (4) @(posedge clk); #1;
        check({phi1,phi2,comp_clk2,latch_en,bit_valid,fs_tick} == 6'b0,
              "reset parks all outputs");
        check(comp_clk1n === 1'b1, "clk1n inactive in reset");

        // ---- enable: deterministic start at slot 0 ----
        rst_n = 1; enable = 1;
        @(posedge clk); #1;   // enters slot 0
        check(fs_tick === 1'b1 && phi1 === 1'b1, "starts at slot 0");

        // ---- exact phase map, 4 full cycles, sampled mid-slot ----
        // currently in slot 0; step slot by slot
        for (cyc = 0; cyc < 4; cyc = cyc + 1) begin
            for (slot_i = (cyc == 0 ? 0 : 0); slot_i < 16; slot_i = slot_i + 1) begin
                if (!(cyc == 0 && slot_i == 0)) begin
                    @(posedge clk); #1;
                end
                check({phi1,phi2,comp_clk2,latch_en,bit_valid,fs_tick}
                      == expect_map(slot_i), "phase map");
                check(!(phi1 && phi2), "phi1/phi2 non-overlap");
                check(comp_clk1n === ~phi2, "clk1n = ~phi2");
                check(!latch_en || phi2, "en only inside phi2");
                check(!comp_clk2 || phi2, "clk2 only inside phi2");
            end
        end

        // ---- timing measurements over one cycle (edge timestamps) ----
        fork
            begin @(posedge phi1); t_phi1_rise = $realtime; end
            begin @(posedge phi2); t_phi2_rise = $realtime; end
            begin @(posedge comp_clk2); t_clk2_rise = $realtime; end
            begin @(posedge latch_en); t_en_rise = $realtime; end
            begin @(negedge latch_en); t_en_fall = $realtime; end
        join
        $display("phi2-phi1 = %0.1f ns, clk2-phi2 = %0.1f ns, en-phi2 = %0.1f ns, en width = %0.1f ns",
                 t_phi2_rise - t_phi1_rise, t_clk2_rise - t_phi2_rise,
                 t_en_rise - t_phi2_rise, t_en_fall - t_en_rise);
        check(t_phi2_rise - t_phi1_rise > 609 && t_phi2_rise - t_phi1_rise < 612,
              "phi2 half period 610.4ns");
        check(t_clk2_rise - t_phi2_rise > 75 && t_clk2_rise - t_phi2_rise < 78,
              "clk2 delay 1 slot 76.3ns");
        // en must rise after worst-case ss comparator decision (226 ns
        // from clk1n, step 11) with margin, and fall with phi2
        check(t_en_rise - t_phi2_rise > 380 && t_en_rise - t_phi2_rise < 383,
              "en delay 5 slots 381.5ns");
        check(t_en_rise - t_phi2_rise - 226 > 150,
              "en margin over ss decision >150ns");
        check(t_en_fall - t_en_rise > 75 && t_en_fall - t_en_rise < 78,
              "en width 1 slot 76.3ns");

        // fs period from fs_tick to fs_tick
        @(posedge fs_tick); t_prev_fs = $realtime;
        @(posedge fs_tick); period_ns = $realtime - t_prev_fs;
        $display("fs period = %0.2f ns (819.2 kHz = 1220.70 ns)", period_ns);
        check(period_ns > 1220.6 && period_ns < 1220.8, "fs = 819.2kHz");

        // ---- enable drop mid-phi2: park within 1 slot, no en ----
        @(posedge phi2); #10 enable = 0;
        @(posedge clk); #1;
        check({phi1,phi2,comp_clk2,latch_en} == 4'b0,
              "enable drop parks phases");
        repeat (20) begin
            @(posedge clk); #1;
            check({phi1,phi2,comp_clk2,latch_en,bit_valid,fs_tick} == 6'b0,
                  "stays parked while disabled");
        end
        // restart is deterministic at slot 0 (no partial phase)
        enable = 1;
        @(posedge clk); #1;
        check(fs_tick === 1'b1 && phi1 === 1'b1 && !latch_en,
              "restart at slot 0");

        // ---- async reset mid-cycle ----
        repeat (10) @(posedge clk);
        #5 rst_n = 0; #1;
        check({phi1,phi2,comp_clk2,latch_en} == 4'b0, "async reset parks");
        rst_n = 1;
        @(posedge clk); #1;
        check(fs_tick === 1'b1 && phi1 === 1'b1, "reset restart slot 0");

        if (errors == 0)
            $display("tb_adc_timing PASS (%0d checks)", checks);
        else
            $display("tb_adc_timing FAIL (%0d/%0d errors)", errors, checks);
        $finish;
    end
endmodule
