// Metrology engine v4: v3 + robustness fixes from the 4c test suite.
//  (a) DC-blocking HPF on V/I/IN ahead of all sums:
//      y[n] = x[n]-x[n-1] + y[n-1] - (y[n-1]>>>12),  alpha = 4095/4096
//      fs=6.4kHz -> tau = 4096 samples (0.64 s), fc ~= 0.25 Hz.
//      Gain at 50 Hz ~= 0.99999 (both channels alike, cancels in P).
//      No multiplier: one subtract + shift per channel. Internal state
//      is 26-bit (x<<8) so the >>>12 term keeps resolution; output is
//      the top 18 bits, saturated.
//      NOTE: HPF settles in ~3 tau ~= 2 s = one window. Firmware must
//      discard the first window after reset (standard practice).
//  (b) Q delay-buffer warm-up correction: the 32-sample delay line is
//      zero-filled at reset, which biased Q by -0.05% @PF0.8 .. -0.27%
//      @PF0.1 (v3 finding). v4 does not accumulate Q until the delay
//      line is filled, and reports q_count (Q terms in the window).
//      Firmware averages Q with q_count, not WINDOW. Only the first
//      window after reset is affected (buffer persists across windows).
//  (c) Frequency zero-crossing uses the HPF'd voltage (DC-immune).
// One shared multiplier, 5 phases/sample (unchanged from v3).
`default_nettype none
module metrology_v4 #(
    parameter WINDOW = 12800,
    parameter QDELAY = 32
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    input  wire signed [17:0] in_sample,   // neutral current
    output reg  signed [63:0] p_sum,
    output reg  signed [63:0] q_sum,
    output reg  signed [63:0] v2_sum,
    output reg  signed [63:0] i2_sum,
    output reg  signed [63:0] in2_sum,
    output reg  [31:0] period_samples,     // samples per mains cycle
    output reg  [31:0] q_count,            // Q terms accumulated this window
    output reg         window_done
);
    // ---- DC-blocking HPF, 26-bit internal state (x << 8) ----
    reg signed [25:0] xv_p, yv, xi_p, yi, xn_p, yn;
    wire signed [25:0] xv = {v_sample, 8'b0};
    wire signed [25:0] xi = {i_sample, 8'b0};
    wire signed [25:0] xn = {in_sample, 8'b0};
    // CP004 HPF fixes (D-22/D-23, failing-first tb_hpf_cp004):
    // (a) step wrap: the 26-bit difference wrapped for sample
    //     steps >= 131072 codes (fault transient / mux glitch /
    //     ADC saturation recovery), sign-flipping the output
    //     for ~tau. Compute in 28 bits and saturate to the
    //     26-bit state range: correct sign, bounded decay.
    // (b) DC deadband: y>>>12 is 0 for y in [0,4095], leaving
    //     up to +15 output codes residual for positive DC
    //     (negative DC decayed to 0). Magnitude-ceil leak
    //     (ceil(|y|/4096) with sign) decays DC to exactly 0
    //     both signs; leak differs by <=1 state LSB/sample,
    //     50 Hz gain/phase impact negligible (model-checked).
    function signed [25:0] hpf_next;
        input signed [25:0] x;
        input signed [25:0] xp;
        input signed [25:0] y;
        reg signed [27:0] t;
        reg signed [25:0] leak;
        begin
            leak = (y >>> 12)
                 + ((y > 0 && y[11:0] != 12'b0) ? 26'sd1 : 26'sd0);
            t = x - xp + y - leak;
            // In range iff t[27:25] is 000 or 111; else clamp
            // to {sign, ~sign...} = max/min state value.
            if (t[27:25] == 3'b000 || t[27:25] == 3'b111)
                hpf_next = t[25:0];
            else
                hpf_next = {t[27], {25{~t[27]}}};
        end
    endfunction
    wire signed [25:0] yv_n = hpf_next(xv, xv_p, yv);
    wire signed [25:0] yi_n = hpf_next(xi, xi_p, yi);
    wire signed [25:0] yn_n = hpf_next(xn, xn_p, yn);
    function signed [17:0] sat18;
        input signed [25:0] s;
        reg signed [25:0] t;
        begin
            t = s >>> 8;
            if (t > 26'sd131071)       sat18 =  18'sd131071;
            else if (t < -26'sd131072) sat18 = -18'sd131072;
            else sat18 = t[17:0];
        end
    endfunction
    wire signed [17:0] v_f = sat18(yv_n);
    wire signed [17:0] i_f = sat18(yi_n);
    wire signed [17:0] in_f = sat18(yn_n);

    reg signed [63:0] p_acc,q_acc,v2_acc,i2_acc,in2_acc;
    reg [31:0] count;
    reg [31:0] q_terms;
    reg [2:0] phase;
    reg signed [17:0] v_r,i_r,in_r;
    reg busy;
    reg signed [17:0] vdelay [0:QDELAY-1];
    reg [4:0] dptr;   // QDELAY=32
    reg signed [17:0] v_q;
    reg signed [17:0] v_prev;
    reg [31:0] since_zc;
    reg filled;   // delay line has been written QDELAY times (since reset)

    wire signed [17:0] mul_a = (phase==3'd0)? v_r :
                               (phase==3'd1)? v_q :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    wire signed [17:0] mul_b = (phase==3'd0)? i_r :
                               (phase==3'd1)? i_r :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    wire signed [35:0] prod = mul_a * mul_b;

    integer k;
    always @(posedge clk) begin
        if (!rst_n) begin
            p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
            count<=0;q_terms<=0;phase<=0;busy<=0;dptr<=0;v_q<=0;v_prev<=0;
            since_zc<=0;period_samples<=0;q_count<=0;window_done<=0;
            p_sum<=0;q_sum<=0;v2_sum<=0;i2_sum<=0;in2_sum<=0;
            v_r<=0;i_r<=0;in_r<=0; filled<=0;
            xv_p<=0;yv<=0;xi_p<=0;yi<=0;xn_p<=0;yn<=0;
            for(k=0;k<QDELAY;k=k+1) vdelay[k]<=0;
        end else begin
            window_done <= 0;
            if (!busy && sample_valid) begin
                // HPF update on sample accept; filtered values feed the DSP
                xv_p<=xv; yv<=yv_n; xi_p<=xi; yi<=yi_n; xn_p<=xn; yn<=yn_n;
                v_r<=v_f; i_r<=i_f; in_r<=in_f;
                v_q <= vdelay[dptr];
                vdelay[dptr] <= v_f;
                if (dptr==QDELAY-1) filled <= 1;
                dptr <= (dptr==QDELAY-1)? 0 : dptr+1;
                // frequency: rising zero crossing of HPF'd voltage
                if (v_prev < 0 && v_f >= 0) begin
                    period_samples <= since_zc + 1;
                    since_zc <= 0;
                end else begin
                    since_zc <= since_zc + 1;
                end
                v_prev <= v_f;
                phase <= 0; busy <= 1;
            end else if (busy) begin
                case (phase)
                    3'd0: p_acc   <= p_acc   + prod;
                    3'd1: if (filled) q_acc <= q_acc + prod;
                    3'd2: v2_acc  <= v2_acc  + prod;
                    3'd3: i2_acc  <= i2_acc  + prod;
                    3'd4: in2_acc <= in2_acc + prod;
                    default: ;
                endcase
                if (phase == 3'd1 && filled) q_terms <= q_terms + 1;
                if (phase == 3'd4) begin
                    busy <= 0;
                    if (count == WINDOW-1) begin
                        p_sum<=p_acc; q_sum<=q_acc; v2_sum<=v2_acc;
                        i2_sum<=i2_acc; in2_sum<=in2_acc+prod;
                        q_count <= q_terms;  // incl. current sample (counted at phase 1)
                        p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
                        q_terms<=0;
                        count<=0; window_done<=1;
                    end else count <= count+1;
                end else phase <= phase+1;
            end
        end
    end
endmodule
`default_nettype wire
