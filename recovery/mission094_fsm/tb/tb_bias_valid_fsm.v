// Mission094-B self-checking TB for bias_valid_fsm.
// clk = 1 MHz nominal [P], DWELL_CYCLES=300 => 300 us dwell candidate.
// Stimulus timings for ramp tests are taken from Mission091 t_por and
// Mission093 bo_valid early-assert/trip measurements (see REPORT.md);
// this TB verifies the FSM logic, not the transistor comparators.
`timescale 1ns/1ps

module tb_bias_valid_fsm;
    reg clk = 0;
    reg clk_en = 1;
    reg por = 0;
    reg bo  = 0;
    wire bias_valid, ok_raw;
    wire [1:0] state_dbg;

    bias_valid_fsm #(.DWELL_CYCLES(300)) dut (
        .clk(clk), .por_started(por), .bo_valid(bo),
        .bias_valid(bias_valid), .ok_raw(ok_raw), .state_dbg(state_dbg));

    // Second instance: parameter scaling check, 10-cycle dwell.
    reg por2 = 0, bo2 = 0;
    wire bv2, ok2;
    wire [1:0] st2;
    bias_valid_fsm #(.DWELL_CYCLES(10)) dut2 (
        .clk(clk), .por_started(por2), .bo_valid(bo2),
        .bias_valid(bv2), .ok_raw(ok2), .state_dbg(st2));

    always #500 if (clk_en) clk = ~clk;   // 1 MHz

    integer n_pass = 0, n_fail = 0, n_limit = 0, n_mon_err = 0;
    reg mon_en = 0;
    real ok_since_us = -1.0;
    real last_rise_us = -1.0, last_fall_us = -1.0;
    real naive_rise_us = -1.0;

    function real now_us; input dummy; begin now_us = $time / 1000.0; end endfunction

    // Continuous invariant monitor: bias_valid=1 => ok_raw=1 and ok_raw
    // has been continuously high for >= dwell (299 us, 1 us race margin).
    always @(posedge ok_raw) begin
        ok_since_us = now_us(0);
        if (naive_rise_us < 0) naive_rise_us = now_us(0);
    end
    always @(negedge ok_raw) ok_since_us = -1.0;
    always @(posedge bias_valid) last_rise_us = now_us(0);
    always @(negedge bias_valid) last_fall_us = now_us(0);
    always @(bias_valid) begin
        if (mon_en) begin
            #1;
            if (bias_valid === 1'bx) begin
                n_mon_err = n_mon_err + 1;
                $display("MONERR t=%0.3f us bias_valid=X", now_us(0));
            end else if (bias_valid === 1'b1) begin
                if (ok_raw !== 1'b1 || ok_since_us < 0 ||
                    (now_us(0) - ok_since_us) < 299.0) begin
                    n_mon_err = n_mon_err + 1;
                    $display("MONERR t=%0.3f us bias_valid=1 ok=%b ok_age=%0.3f us",
                             now_us(0), ok_raw,
                             (ok_since_us < 0) ? -1.0 : now_us(0) - ok_since_us);
                end
            end
        end
    end

    task check; input [8*48-1:0] name; input cond; input [8*96-1:0] detail;
        begin
            if (cond) begin n_pass = n_pass + 1;
                $display("RESULT %0s PASS %0s", name, detail); end
            else begin n_fail = n_fail + 1;
                $display("RESULT %0s FAIL %0s", name, detail); end
        end
    endtask

    task limit; input [8*48-1:0] name; input [8*96-1:0] detail;
        begin n_limit = n_limit + 1;
            $display("RESULT %0s LIMIT %0s", name, detail); end
    endtask

    task reset_dut; begin
        por = 0; bo = 0; clk_en = 1;
        naive_rise_us = -1.0; last_rise_us = -1.0;
        #5000;  // 5 us, clk running, async reset held
    end endtask

    // Wait until bias_valid rises or timeout_us elapses; returns via globals.
    real t_mark, t_rise;
    task wait_valid; input real timeout_us; output reg got;
        real t0; begin
            t0 = now_us(0); got = 0;
            while (!got && (now_us(0) - t0) < timeout_us) begin
                #1000;
                if (bias_valid === 1'b1) got = 1;
            end
            t_rise = last_rise_us;
        end
    endtask

    reg got;
    integer i;
    real t0, dt;
    reg [31:0] seed;

    initial begin
        // ---- T0 power-on, clk stopped, ok low: output must be 0 ----
        clk_en = 0; por = 0; bo = 0; #2000;
        check("T00_poweron_clkstopped_oklow", bias_valid === 1'b0,
              "bias_valid=0 with clk stopped and por=bo=0 (X state gated by ok_raw)");
        clk_en = 1; #5000; mon_en = 1;

        // ---- T1 fast ramp r50 (093: bo asserts ~0.8V, never drops;
        //      091 ff-40 t_por=31.9 us). Naive AND asserts at 31.9 us
        //      (vdd~2.1 V, vref unsettled); FSM must wait full dwell. ----
        reset_dut; t0 = now_us(0);
        #12000 bo = 1;                    // vdd~0.79 V spurious bo
        #19900 por = 1;                   // t=31.9 us rel
        t_mark = now_us(0);
        #1000;
        check("T01a_fast_ramp_no_early", bias_valid === 1'b0,
              "no valid 1 us after naive AND (por&bo) asserts on fast ramp");
        wait_valid(400, got); dt = t_rise - t_mark;
        $display("INFO T01 naive_and_rel_us=%0.1f fsm_valid_after_ok_us=%0.1f",
                 naive_rise_us - t0, dt);
        check("T01b_fast_ramp_dwell", got && dt >= 300.0 && dt <= 306.0,
              "valid only after 300-306 us continuous ok on fast ramp");

        // ---- T2 slow ramp r1000 (093: bo early, drops vdd1.82,
        //      reasserts 3.012; 091 ff-40 t_por=500.9 us) ----
        reset_dut; t0 = now_us(0);
        #242000 bo = 1;                   // vdd~0.80 V
        #258900 por = 1;                  // 500.9 us
        #51100  bo = 0;                   // 552 us, vdd~1.82 V bo corrects
        #360000 bo = 1;                   // 912 us, vdd~3.01 V
        t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        $display("INFO T02 valid_rel_us=%0.1f after_final_ok_us=%0.1f",
                 t_rise - t0, dt);
        check("T02_slow_ramp_r1000", got && dt >= 300.0 && dt <= 306.0 &&
              (t_rise - t0) >= 1212.0,
              "slow ramp: valid >=1212 us abs, full dwell after final bo rise");

        // ---- T3 very slow ramp r5000 (091 ff-40 t_por=2943 us) ----
        reset_dut; t0 = now_us(0);
        #1212000 bo = 1;                  // vdd~0.80 V
        #1546000 bo = 0;                  // 2758 us, vdd~1.82 V
        #185000  por = 1;                 // 2943 us
        #1621000 bo = 1;                  // 4564 us, vdd~3.01 V
        t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        $display("INFO T03 valid_rel_us=%0.1f after_final_ok_us=%0.1f",
                 t_rise - t0, dt);
        check("T03_slow_ramp_r5000", got && dt >= 300.0 && dt <= 306.0,
              "5 ms ramp: no valid before bo reassert + full dwell");

        // ---- T4 fast ramp r1, ss-40 por at 0.6 us (091 worst early) ----
        reset_dut; t0 = now_us(0);
        #240 bo = 1; #360 por = 1; t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        check("T04_ramp_r1_early_por", got && dt >= 300.0 && dt <= 306.0,
              "por at 0.6 us still dwell-gated 300 us");

        // ---- T5 brownout dip 3.3->2.7 (093: bo drops, por stays) ----
        // DUT is VALID from T4. Dip bo for 100 us, then recover.
        t_mark = now_us(0); bo = 0; #10;
        check("T05a_brownout_async_kill", bias_valid === 1'b0 &&
              (last_fall_us - t_mark) < 0.1,
              "bias_valid falls <0.1 us after bo fall (async, no clk wait)");
        #99990 bo = 1; t_mark = now_us(0);
        #200000;
        check("T05b_brownout_no_fast_revalid", bias_valid === 1'b0,
              "still invalid 200 us after brownout recovery (full re-dwell)");
        wait_valid(200, got); dt = t_rise - t_mark;
        check("T05c_brownout_recovery_dwell", got && dt >= 300.0 && dt <= 306.0,
              "revalid only after full 300 us dwell post-brownout");

        // ---- T6 dip to 2.95 V: inside bo hysteresis, bo stays 1 (093) ----
        #50000;  // bo/por unchanged: comparator holds valid
        check("T06_hysteresis_dip_2v95", bias_valid === 1'b1,
              "dip above trip_dn 2.90 V keeps valid (hysteresis, by design)");

        // ---- T7 deep dip 1.8 V, por also eventually drops ----
        bo = 0; #20000 por = 0; #80000;
        check("T07a_deep_dip_invalid", bias_valid === 1'b0,
              "invalid throughout deep dip");
        por = 1; #50000 bo = 1; t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        check("T07b_deep_dip_recovery", got && dt >= 300.0 && dt <= 306.0,
              "full dwell after deep-dip recovery, por-first order");

        // ---- T8 sub-clock glitch in VALID (bo low 20 ns) ----
        bo = 0; #20 bo = 1; t_mark = now_us(0); #5000;
        check("T08a_glitch_valid_kills", bias_valid === 1'b0,
              "20 ns bo glitch kills valid and does not self-restore");
        wait_valid(400, got); dt = t_rise - t_mark;
        check("T08b_glitch_full_redwell", got && dt >= 299.0 && dt <= 306.0,
              "full re-dwell after sub-clock glitch");

        // ---- T9 glitch at end of DWELL resets counter (no partial credit) ----
        reset_dut; por = 1; bo = 1; #299000;
        por = 0; #20 por = 1; t_mark = now_us(0);
        #200000;
        check("T09a_dwell_glitch_no_partial", bias_valid === 1'b0,
              "glitch at 299 us into dwell: still invalid 200 us later");
        wait_valid(200, got); dt = t_rise - t_mark;
        check("T09b_dwell_glitch_redwell", got && dt >= 299.0 && dt <= 306.0,
              "counter restarted from zero after dwell glitch");

        // ---- T10 chatter: 100 us ok / 10 us off, x5, never valid ----
        reset_dut;
        for (i = 0; i < 5; i = i + 1) begin
            por = 1; bo = 1; #100000; bo = 0; #10000;
        end
        check("T10a_chatter_never_valid", bias_valid === 1'b0 &&
              last_rise_us < 0,
              "chattering ok (100/10 us) never accumulates dwell");
        bo = 1; t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        check("T10b_chatter_then_clean", got && dt >= 300.0 && dt <= 306.0,
              "clean continuous ok after chatter validates after dwell");

        // ---- T11 clk stops in VALID, then brownout: async kill ----
        clk_en = 0; #50000;
        check("T11a_clkstop_holds_valid", bias_valid === 1'b1,
              "valid held while clk stopped and ok high (state retained)");
        t_mark = now_us(0); bo = 0; #10;
        check("T11b_clkstop_brownout_kill", bias_valid === 1'b0 &&
              (last_fall_us - t_mark) < 0.1,
              "brownout kills valid with clk stopped (async path)");
        clk_en = 1; #5000;

        // ---- T12 clk stops mid-DWELL: no assert until clk resumes ----
        reset_dut; por = 1; bo = 1; #100000; clk_en = 0; #500000;
        check("T12a_clkstop_dwell_no_assert", bias_valid === 1'b0,
              "no valid assertion while clk stopped mid-dwell (fail-safe)");
        clk_en = 1; t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        $display("INFO T12 remaining_dwell_after_clk_resume_us=%0.1f", dt);
        check("T12b_clk_resume_completes", got && dt >= 195.0 && dt <= 210.0,
              "dwell resumes and completes ~200 us after clk restart");

        // ---- T13 stall at intermediate vdd: ok spurious 200 us then
        //      bo corrects low before dwell expires -> never valid ----
        reset_dut; por = 1; bo = 1; #200000; bo = 0; #400000;
        check("T13_stall_bo_corrects", bias_valid === 1'b0 &&
              last_rise_us < 0,
              "spurious ok < dwell then bo drops: never valid");

        // ---- T14 por never asserts (degenerate BG, 091 ff-40 stuck) ----
        reset_dut; bo = 1; #600000;
        check("T14_por_never", bias_valid === 1'b0,
              "bo alone never validates (degenerate BG fail-safe)");
        // ---- T15 bo never asserts ----
        reset_dut; por = 1; #600000;
        check("T15_bo_never", bias_valid === 1'b0,
              "por alone never validates (brownout/low-vdd fail-safe)");

        // ---- T16 illegal state recovery ----
        reset_dut; por = 1; bo = 1; #10000;
        force dut.state = 2'b11; #2000;
        check("T16a_illegal_state_safe", bias_valid === 1'b0,
              "illegal state 2'b11 decodes bias_valid=0");
        release dut.state; t_mark = now_us(0);
        wait_valid(500, got);
        check("T16b_illegal_state_recovers", got &&
              (t_rise - t_mark) >= 300.0,
              "recovers via IDLE + full dwell after illegal state");

        // ---- T17 parameter scaling: DWELL_CYCLES=10 ----
        por2 = 0; bo2 = 0; #5000; por2 = 1; bo2 = 1; t_mark = now_us(0);
        #9000;
        check("T17a_param10_no_early", bv2 === 1'b0,
              "10-cycle instance invalid at 9 us");
        #10000;
        check("T17b_param10_asserts", bv2 === 1'b1 &&
              (now_us(0) - t_mark) <= 19.0,
              "10-cycle instance asserts within 19 us");
        bo2 = 0; #20 bo2 = 1; #5000;
        check("T17c_param10_glitch", bv2 === 1'b0,
              "10-cycle instance glitch-killed, re-dwelling");

        // ---- LIMITS (characterised, not passes) ----
        // L1: stall in bo hysteresis band 2.90-3.03 V entered from below
        // with spurious bo=1 held > dwell: FSM validates. FSM cannot
        // distinguish this from legitimate hysteresis hold (T06).
        reset_dut; por = 1; bo = 1; #400000;
        if (bias_valid === 1'b1)
            limit("L01_hysteresis_band_stall",
                  "continuous spurious ok >dwell in 2.90-3.03V band validates; needs bo trip/sequence fix upstream");
        else
            check("L01_hysteresis_band_stall", 0, "unexpected: did not validate");
        // L2: 093 seed312 alternate vref 1.178 V: por+bo both assert,
        // FSM has no vref-window input and validates.
        reset_dut; por = 1; bo = 1; #400000;
        if (bias_valid === 1'b1)
            limit("L02_seed312_alt_vref",
                  "wrong-but-plausible vref invisible to FSM; needs vref window/root-cause upstream");
        else
            check("L02_seed312_alt_vref", 0, "unexpected: did not validate");

        // ---- T18 randomised stimulus, invariant monitor only ----
        reset_dut; seed = 32'h094B_0001;
        for (i = 0; i < 200000; i = i + 1) begin
            @(posedge clk); #100;
            // biased random walk: mostly hold, sometimes toggle one input
            if (($random(seed) % 100) < 3) por = ~por;
            if (($random(seed) % 100) < 3) bo  = ~bo;
            if (($random(seed) % 1000) < 2) begin // sub-clock glitch
                bo = ~bo; #20; bo = ~bo;
            end
        end
        $display("INFO T18 random_cycles=200000 mon_err=%0d", n_mon_err);
        check("T18_random_invariant", n_mon_err == 0,
              "200k randomised cycles + glitches: invariant never violated");
        // End clean: continuous ok must validate.
        reset_dut; por = 1; bo = 1; t_mark = now_us(0);
        wait_valid(400, got); dt = t_rise - t_mark;
        check("T19_final_clean_valid", got && dt >= 300.0 && dt <= 306.0,
              "clean ok validates after random phase");

        $display("SUMMARY pass=%0d fail=%0d limit=%0d mon_err=%0d",
                 n_pass, n_fail, n_limit, n_mon_err);
        if (n_fail == 0 && n_mon_err == 0) $display("TB_OVERALL PASS");
        else $display("TB_OVERALL FAIL");
        $finish;
    end
endmodule
