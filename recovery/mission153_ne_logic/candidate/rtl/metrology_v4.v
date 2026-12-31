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
    output wire signed [63:0] p_sum,
    output wire signed [63:0] q_sum,
    output wire signed [63:0] v2_sum,
    output wire signed [63:0] i2_sum,
    output wire signed [63:0] in2_sum,
    output wire [31:0] period_samples,     // samples per mains cycle
    output wire [31:0] q_count,            // Q terms accumulated this window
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
    wire signed [25:0] hpf_x  = (phase==3'd5)? {v_r,8'b0} : (phase==3'd6)? {i_r,8'b0} : {in_r,8'b0};
    wire signed [25:0] hpf_xp = (phase==3'd5)? xv_p : (phase==3'd6)? xi_p : xn_p;
    wire signed [25:0] hpf_y  = (phase==3'd5)? yv : (phase==3'd6)? yi : yn;
    wire signed [25:0] y_n = hpf_next(hpf_x, hpf_xp, hpf_y);
    function signed [17:0] sat18;
        input signed [25:0] s;
        reg signed [25:0] t;
        begin
            t = s >>> 8;
            if (t[25:17] == 9'd0 || t[25:17] == 9'h1FF) sat18 = t[17:0];
            else sat18 = {t[25], {17{~t[25]}}};
        end
    endfunction
    wire signed [17:0] f_f = sat18(y_n);

    reg signed [48:0] p_acc,q_acc,v2_acc,i2_acc,in2_acc;
reg signed [48:0] p_sum49,q_sum49,v2_sum49,i2_sum49,in2_sum49;
assign p_sum={{15{p_sum49[48]}},p_sum49}; assign q_sum={{15{q_sum49[48]}},q_sum49};
assign v2_sum={{15{v2_sum49[48]}},v2_sum49}; assign i2_sum={{15{i2_sum49[48]}},i2_sum49};
assign in2_sum={{15{in2_sum49[48]}},in2_sum49};
    reg [13:0] count;
    reg [13:0] q_terms;
    reg [13:0] q_count14; assign q_count={18'd0,q_count14};
    reg [2:0] phase;
    reg signed [17:0] v_r,i_r,in_r;
    reg busy;
    reg signed [17:0] vdelay [0:QDELAY-1];
    reg [4:0] dptr;   // QDELAY=32
    reg signed [17:0] v_q;
    reg v_prev_neg;
    reg [16:0] since_zc;
    reg [16:0] period17; assign period_samples={15'd0,period17};
    reg filled;   // delay line has been written QDELAY times (since reset)

    wire signed [17:0] mul_a = (phase==3'd0)? v_r :
                               (phase==3'd1)? v_q :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    wire signed [17:0] mul_b = (phase==3'd0)? i_r :
                               (phase==3'd1)? i_r :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    reg signed [48:0] a_shift; reg [17:0] b_shift;
    reg [4:0] bitcnt; reg mul_load;
    wire [17:0] a_mag = mul_a[17] ? (~mul_a+18'd1) : mul_a;
    wire [17:0] b_mag = mul_b[17] ? (~mul_b+18'd1) : mul_b;
    wire signed [48:0] a_signed = (mul_a[17]^mul_b[17]) ? -$signed({31'd0,a_mag}) : $signed({31'd0,a_mag});

    integer k;
    always @(posedge clk) begin
        if (!rst_n) begin
            p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
            count<=0;q_terms<=0;phase<=0;busy<=0;mul_load<=0;bitcnt<=0;a_shift<=0;b_shift<=0;dptr<=0;v_q<=0;v_prev_neg<=0;
            since_zc<=0;period17<=0;q_count14<=0;window_done<=0;
            p_sum49<=0;q_sum49<=0;v2_sum49<=0;i2_sum49<=0;in2_sum49<=0;
            v_r<=0;i_r<=0;in_r<=0; filled<=0;
            xv_p<=0;yv<=0;xi_p<=0;yi<=0;xn_p<=0;yn<=0;
            for(k=0;k<QDELAY;k=k+1) vdelay[k]<=0;
        end else begin
            window_done <= 0;
            if (!busy && sample_valid) begin
                v_r<=v_sample; i_r<=i_sample; in_r<=in_sample;
                phase <= 3'd5; busy <= 1; mul_load <= 0;
            end else if (busy) begin
                if (phase >= 3'd5) begin
                    case (phase)
                        3'd5: begin
                            xv_p <= {v_r,8'b0}; yv <= y_n; v_r <= f_f;
                            v_q <= vdelay[dptr];
                            vdelay[dptr] <= f_f;
                            if (dptr==QDELAY-1) filled <= 1;
                            dptr <= (dptr==QDELAY-1)? 0 : dptr+1;
                            if (v_prev_neg && f_f >= 0) begin
                                period17 <= (since_zc==17'h1FFFF)?17'h1FFFF:since_zc+1;
                                since_zc <= 0;
                            end else begin
                                since_zc <= (since_zc==17'h1FFFF)?17'h1FFFF:since_zc+1;
                            end
                            v_prev_neg <= f_f[17];
                            phase <= 3'd6;
                        end
                        3'd6: begin xi_p <= {i_r,8'b0}; yi <= y_n; i_r <= f_f; phase <= 3'd7; end
                        default: begin xn_p <= {in_r,8'b0}; yn <= y_n; in_r <= f_f; phase <= 3'd0; mul_load <= 1; end
                    endcase
                end else if (mul_load) begin
                    a_shift <= a_signed; b_shift <= b_mag;
                    bitcnt <= 0; mul_load <= 0;
                end else if (bitcnt < 5'd18) begin
                    if (b_shift[0]) begin
                        case (phase)
                            3'd0: p_acc   <= p_acc   + a_shift;
                            3'd1: if (filled) q_acc <= q_acc + a_shift;
                            3'd2: v2_acc  <= v2_acc  + a_shift;
                            3'd3: i2_acc  <= i2_acc  + a_shift;
                            3'd4: in2_acc <= in2_acc + a_shift;
                            default: ;
                        endcase
                    end
                    a_shift <= {a_shift[47:0],1'b0};
                    b_shift <= {1'b0,b_shift[17:1]};
                    bitcnt <= bitcnt + 5'd1;
                end else begin
                    if (phase == 3'd1 && filled) q_terms <= q_terms + 1;
                    if (phase == 3'd4) begin
                        busy <= 0;
                        if (count == WINDOW-1) begin
                            p_sum49<=p_acc; q_sum49<=q_acc; v2_sum49<=v2_acc;
                            i2_sum49<=i2_acc; in2_sum49<=in2_acc;
                            q_count14 <= q_terms;
                            p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
                            q_terms<=0;
                            count<=0; window_done<=1;
                        end else count <= count+1;
                    end else begin phase <= phase+1; mul_load <= 1; end
                end
            end
        end
    end
endmodule
`default_nettype wire
