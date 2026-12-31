// Load-disconnect relay driver (milestone 5u) for the GF180MCU
// smart-meter SoC. Role: the IS 16444 connect/disconnect switch --
// prepaid exhaustion, over-current/load limiting and remote DLMS
// disconnect all actuate a latching relay (the meter standard: zero
// holding power, state survives supply loss -- a PPA and a safety
// requirement, since a non-latching relay would drop the load on
// every outage and burn ~0.4 W holding).
//
// Drive scheme: timed coil pulses. coil_set / coil_reset energise
// the set/reset coils of the latching relay for PULSE_MS (default
// 50 ms); the two outputs can never be high together (single FSM).
// Switching is synchronised to the voltage zero crossing (zc_in,
// from the metrology AFE comparator) when CTRL.zc_en: breaking load
// current at zero crossing minimises contact arcing/erosion and is
// how commercial meters reach their relay electrical-life rating.
// If no crossing arrives within TIMING.zc_timeout_ms (default 25 ms
// > one 50 Hz half-cycle + margin, e.g. supply already lost) the
// pulse fires anyway and zc_missed pends -- a disconnect command
// must never silently not happen.
//
// Safety interlock: a CMD write is accepted only inside an arm
// window opened by writing the magic 0xA55A to ARM (default 100 ms).
// A runaway firmware loop or a stray MMIO write therefore cannot
// disconnect a consumer; rejected commands pend reject_pend so the
// attempt is visible/loggable. After each operation a cooldown
// (default 200 ms) blocks re-triggering (coil heating, anti-chatter
// on a flapping prepaid balance).
//
// Feedback: relay_fb is the relay auxiliary contact. At the end of
// cooldown (contacts settled) it is compared with the commanded
// state when CTRL.fb_en; a mismatch pends fault_pend -- this is the
// welded-contact / failed-relay detection IS 16444 tamper and
// self-diagnostic tests look for. OP_COUNT counts actuations for
// relay-life logging (typical rating 10k-100k operations).
//
// One shared 1 kHz tick (TICK_DIV from sysclk) times pulse, arm
// window, zero-cross timeout and cooldown: 8-bit ms counters only,
// no wide timers (PPA). Disabled (CTRL.en=0): coils off, FSM idle.
//
// MMIO: 64-byte window at 0x4000_0500 (soc_full decode), word regs:
//   0 CTRL   [0]en [1]irq_en [2]zc_en [3]fb_en
//   1 CMD    W [0]target (1=connect/set, 0=disconnect/reset);
//            accepted only while armed; R [0]state
//   2 ARM    W 0xA55A opens arm window; R [0]armed
//   3 STATUS [0]state [1]busy [2]armed [3]done_pend (W1C)
//            [4]fault_pend (W1C) [5]reject_pend (W1C) [6]fb_in
//            [7]zc_wait [8]zc_missed (W1C)
//   4 PULSE_MS [7:0] coil pulse width, ms (default 50)
//   5 TIMING [7:0]zc_timeout_ms (25) [15:8]cooldown_ms (200)
//            [23:16]arm_window_ms (100)
//   6 OP_COUNT [15:0] actuations since reset (read-only)
`default_nettype none
module relay #(
    parameter TICK_DIV = 10000        // sysclk -> 1 kHz (10 MHz)
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        zc_in,         // voltage zero-crossing square
    input  wire        relay_fb,      // aux contact: 1 = connected
    output wire        coil_set,      // connect pulse
    output wire        coil_reset,    // disconnect pulse
    input  wire        bus_req,       // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,      // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    localparam S_IDLE = 2'd0, S_ZC = 2'd1, S_PULSE = 2'd2, S_COOL = 2'd3;

    reg        ctrl_en, irq_en, zc_en, fb_en;
    reg [7:0]  pulse_ms, zc_timeout_ms, cooldown_ms, arm_window_ms;
    reg        state;                 // 1 = connected (assumed)
    reg        target;
    reg [1:0]  fsm;
    reg [7:0]  ms_cnt;                // counts ms in current phase
    reg [7:0]  arm_cnt;               // ms left in arm window
    reg        done_pend, fault_pend, reject_pend, zc_missed;
    reg [15:0] op_count;

    // ---- 1 kHz tick ----
    reg [13:0] tick_cnt;
    wire tick = (tick_cnt == TICK_DIV - 1);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) tick_cnt <= 14'd0;
        else tick_cnt <= tick ? 14'd0 : tick_cnt + 14'd1;
    end

    // ---- input synchronisers + zero-cross edge ----
    reg [1:0] zc_s, fb_s;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin zc_s <= 2'b00; fb_s <= 2'b00; end
        else begin
            zc_s <= {zc_s[0], zc_in};
            fb_s <= {fb_s[0], relay_fb};
        end
    end
    wire zc_edge = zc_s[1] ^ zc_s[0];
    wire fb_in   = fb_s[1];

    wire armed = (arm_cnt != 8'd0);
    wire busy  = (fsm != S_IDLE);
    assign coil_set   = ctrl_en && (fsm == S_PULSE) &&  target;
    assign coil_reset = ctrl_en && (fsm == S_PULSE) && !target;
    assign irq = irq_en & (done_pend | fault_pend | reject_pend);

    wire bus_wr = bus_req & bus_we;
    wire cmd_wr = bus_wr && (bus_addr == 4'd1);
    wire cmd_ok = cmd_wr && ctrl_en && armed && !busy;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_en <= 1'b0; irq_en <= 1'b0; zc_en <= 1'b0; fb_en <= 1'b0;
            pulse_ms <= 8'd50; zc_timeout_ms <= 8'd25;
            cooldown_ms <= 8'd200; arm_window_ms <= 8'd100;
            state <= 1'b1;            // meters ship connected
            target <= 1'b1; fsm <= S_IDLE; ms_cnt <= 8'd0;
            arm_cnt <= 8'd0;
            done_pend <= 1'b0; fault_pend <= 1'b0;
            reject_pend <= 1'b0; zc_missed <= 1'b0;
            op_count <= 16'd0;
        end else begin
            // ---- arm window countdown ----
            if (tick && armed) arm_cnt <= arm_cnt - 8'd1;

            // ---- FSM ----
            if (!ctrl_en) begin
                fsm <= S_IDLE; ms_cnt <= 8'd0;
            end else begin
                case (fsm)
                S_IDLE: begin
                    if (cmd_ok) begin
                        target  <= bus_wdata[0];
                        arm_cnt <= 8'd0;      // arm is single-use
                        ms_cnt  <= 8'd0;
                        if (zc_en) fsm <= S_ZC;
                        else begin
                            fsm <= S_PULSE;
                            op_count <= op_count + 16'd1;
                        end
                    end
                end
                S_ZC: begin
                    if (zc_edge) begin
                        fsm <= S_PULSE; ms_cnt <= 8'd0;
                        op_count <= op_count + 16'd1;
                    end else if (tick) begin
                        if (ms_cnt + 8'd1 >= zc_timeout_ms) begin
                            fsm <= S_PULSE; ms_cnt <= 8'd0;
                            op_count <= op_count + 16'd1;
                            zc_missed <= 1'b1;  // fired without ZC
                        end else ms_cnt <= ms_cnt + 8'd1;
                    end
                end
                S_PULSE: begin
                    if (tick) begin
                        // >= (not +1 >=): pulse width is then
                        // pulse_ms..pulse_ms+1 ms regardless of tick
                        // phase -- a latching relay needs a guaranteed
                        // minimum coil pulse to actuate (measured
                        // 1.5 ms for PULSE_MS=2 before this, 5u TB).
                        if (ms_cnt >= pulse_ms) begin
                            state <= target;
                            fsm <= S_COOL; ms_cnt <= 8'd0;
                            done_pend <= 1'b1;
                        end else ms_cnt <= ms_cnt + 8'd1;
                    end
                end
                S_COOL: begin
                    if (tick) begin
                        if (ms_cnt + 8'd1 >= cooldown_ms) begin
                            fsm <= S_IDLE; ms_cnt <= 8'd0;
                            if (fb_en && (fb_in != state))
                                fault_pend <= 1'b1;  // welded/failed
                        end else ms_cnt <= ms_cnt + 8'd1;
                    end
                end
                default: fsm <= S_IDLE;
                endcase
            end

            // ---- MMIO writes ----
            if (bus_wr) begin
                case (bus_addr)
                    4'd0: begin
                        ctrl_en <= bus_wdata[0];
                        irq_en  <= bus_wdata[1];
                        zc_en   <= bus_wdata[2];
                        fb_en   <= bus_wdata[3];
                    end
                    4'd1: if (!cmd_ok) reject_pend <= 1'b1;
                    4'd2: if (bus_wdata[15:0] == 16'hA55A)
                              arm_cnt <= arm_window_ms;
                    4'd3: begin               // W1C pendings
                        if (bus_wdata[3]) done_pend   <= 1'b0;
                        if (bus_wdata[4]) fault_pend  <= 1'b0;
                        if (bus_wdata[5]) reject_pend <= 1'b0;
                        if (bus_wdata[8]) zc_missed   <= 1'b0;
                    end
                    4'd4: pulse_ms <= bus_wdata[7:0];
                    4'd5: begin
                        zc_timeout_ms <= bus_wdata[7:0];
                        cooldown_ms   <= bus_wdata[15:8];
                        arm_window_ms <= bus_wdata[23:16];
                    end
                    default: ;
                endcase
            end
        end
    end

    always @* begin
        case (bus_addr)
            4'd0: bus_rdata = {28'd0, fb_en, zc_en, irq_en, ctrl_en};
            4'd1: bus_rdata = {31'd0, state};
            4'd2: bus_rdata = {31'd0, armed};
            4'd3: bus_rdata = {23'd0, zc_missed, (fsm == S_ZC), fb_in,
                               reject_pend, fault_pend, done_pend,
                               armed, busy, state};
            4'd4: bus_rdata = {24'd0, pulse_ms};
            4'd5: bus_rdata = {8'd0, arm_window_ms, cooldown_ms,
                               zc_timeout_ms};
            4'd6: bus_rdata = {16'd0, op_count};
            default: bus_rdata = 32'd0;
        endcase
    end
endmodule
`default_nettype wire
