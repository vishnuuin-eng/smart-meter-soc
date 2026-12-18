// Real-time clock peripheral (milestone 5q) for the GF180MCU smart-meter
// SoC. Calendar RTC (sec/min/hour/date/month/year, leap years) with:
//  - tick source: external 32.768 kHz crystal pin (rtc_clk, 2-flop
//    synchronised, rising-edge detect) OR internal sysclk prescaler
//    (PRESCALE reg = sysclk cycles per tick - 1) — firmware picks.
//  - sub-second counter 0..32767 (DLMS timestamp resolution ~30.5 us).
//  - alarm (h:m:s match -> sticky pending + irq_alarm level).
//  - 1 Hz tick interrupt (sec_pend sticky, set each second rollover).
//  - crystal calibration TRIM: signed ticks added (positive) or dropped
//    (negative) per second via a phase accumulator; 1 step = 30.5 ppm,
//    range +-127 steps = +-3877 ppm (covers 32.768 kHz crystal tolerance).
// MMIO: 64-byte window at 0x4000_0100 (soc_full decode), word registers,
// bus_addr[5:2] selects the register (soc_top-style zero-wait-state bus:
// combinational read, writes land on posedge when bus_req && bus_we).
// YEAR register is years since 2024 (leap when YEAR[1:0]==0).
// PPA: all calendar counters update only on the tick pulse (gated by
// tick_eff); the only always-toggling logic while enabled is the 16-bit
// prescaler (internal mode) or the 2-flop synchroniser (external mode).
// In the real chip the counters + prescaler sit in the always-on RTC
// power domain (battery-backed); here they share the SoC clock for sim.
// Default after reset: CTRL=0 (RTC held stopped until firmware enables).
`default_nettype none
module rtc (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        rtc_clk,       // 32.768 kHz crystal (ext mode)
    input  wire        bus_req,
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,      // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq_alarm,     // level: alarm_pend & alarm_en
    output wire        irq_sec        // level: sec_pend & sec_irq_en
);
    // ---- registers ----
    reg        ctrl_en, ctrl_ext, alarm_en, sec_irq_en;
    reg [15:0] prescale;
    reg [5:0]  seconds, minutes;
    reg [4:0]  hours, days;
    reg [3:0]  month;
    reg [7:0]  year;                  // since 2024
    reg [14:0] subsec;                // 0..32767
    reg [5:0]  alm_s, alm_m;
    reg [4:0]  alm_h;
    reg        alarm_pend, sec_pend;
    reg signed [7:0] trim;

    // ---- tick generation: prescaler (internal) ----
    reg [15:0] pre_cnt;
    wire tick_int = ctrl_en && !ctrl_ext && (pre_cnt == prescale);

    // ---- tick generation: external crystal (2-flop sync + edge) ----
    reg rtc_s1, rtc_s2, rtc_prev;
    wire tick_ext = ctrl_en && ctrl_ext && rtc_s2 && !rtc_prev;

    wire raw_tick = tick_int || tick_ext;

    // ---- calibration phase accumulator ----
    // Every raw tick: acc += trim. Crossing +32768 injects one extra
    // tick; crossing -32768 drops one tick. 32768 ticks = 1 s, so each
    // trim step shifts the clock by 1 tick/s = 30.5 ppm.
    reg signed [16:0] cal_acc;
    wire signed [17:0] cal_next = {cal_acc[16], cal_acc} +
                                  {{10{trim[7]}}, trim};
    wire inject = (trim > 0) && (cal_next >= 18'sd32768);
    wire skip   = (trim < 0) && (cal_next <= -18'sd32768);
    // effective ticks this cycle: raw tick (unless dropped by negative
    // trim) PLUS an injected tick (positive trim) — injection always
    // coincides with a raw tick, so it must count as a second tick.
    wire [1:0] tick_cnt = ((raw_tick && !skip) ? 2'd1 : 2'd0) +
                          (inject ? 2'd1 : 2'd0);

    // ---- calendar ----
    function [4:0] days_in_month(input [3:0] m, input [7:0] y);
        begin
            case (m)
                4'd1, 4'd3, 4'd5, 4'd7, 4'd8, 4'd10, 4'd12: days_in_month = 5'd31;
                4'd4, 4'd6, 4'd9, 4'd11:                   days_in_month = 5'd30;
                4'd2: days_in_month = (y[1:0] == 2'b00) ? 5'd29 : 5'd28;
                default:                                   days_in_month = 5'd31;
            endcase
        end
    endfunction

    wire [15:0] subsec_next = {1'b0, subsec} + {14'd0, tick_cnt};
    wire sec_roll = (tick_cnt != 2'd0) && (subsec_next >= 16'd32768);

    // next-time values after a second increment (for alarm compare)
    reg [5:0] nsec, nmin;
    reg [4:0] nhour;
    always @* begin
        nsec = seconds; nmin = minutes; nhour = hours;
        if (seconds >= 6'd59) begin
            nsec = 6'd0;
            if (minutes >= 6'd59) begin
                nmin = 6'd0;
                nhour = (hours >= 5'd23) ? 5'd0 : hours + 5'd1;
            end else nmin = minutes + 6'd1;
        end else nsec = seconds + 6'd1;
    end
    wire alarm_match = sec_roll && alarm_en &&
                       (nsec == alm_s) && (nmin == alm_m) && (nhour == alm_h);

    assign irq_alarm = alarm_pend && alarm_en;
    assign irq_sec   = sec_pend && sec_irq_en;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_en <= 1'b0; ctrl_ext <= 1'b0;
            alarm_en <= 1'b0; sec_irq_en <= 1'b0;
            prescale <= 16'd0;
            seconds <= 6'd0; minutes <= 6'd0; hours <= 5'd0;
            days <= 5'd1; month <= 4'd1; year <= 8'd0;
            subsec <= 15'd0;
            alm_s <= 6'd0; alm_m <= 6'd0; alm_h <= 5'd0;
            alarm_pend <= 1'b0; sec_pend <= 1'b0;
            trim <= 8'sd0;
            pre_cnt <= 16'd0;
            cal_acc <= 17'sd0;
            rtc_s1 <= 1'b0; rtc_s2 <= 1'b0; rtc_prev <= 1'b0;
        end else begin
            // synchroniser (runs regardless; cheap, 3 FF)
            rtc_prev <= rtc_s2;
            rtc_s1   <= rtc_clk;
            rtc_s2   <= rtc_s1;

            // prescaler counter (internal mode only; holds 0 otherwise)
            if (ctrl_en && !ctrl_ext)
                pre_cnt <= tick_int ? 16'd0 : pre_cnt + 16'd1;
            else
                pre_cnt <= 16'd0;

            // calibration accumulator updates on raw ticks and injects
            if (raw_tick || inject) begin
                if (inject)      cal_acc <= cal_next[16:0] - 17'sd32768;
                else if (skip)   cal_acc <= cal_next[16:0] + 17'sd32768;
                else             cal_acc <= cal_next[16:0];
            end

            // calendar advance on effective tick(s)
            if (tick_cnt != 2'd0) begin
                if (sec_roll) begin
                    subsec  <= subsec_next[14:0]; // subsec_next-32768 (0 or 1)
                    seconds <= nsec;
                    minutes <= nmin;
                    hours   <= nhour;
                    sec_pend <= 1'b1;
                    if (alarm_match) alarm_pend <= 1'b1;
                    if (nsec == 6'd0 && nmin == 6'd0 && nhour == 5'd0) begin
                        // midnight: advance date
                        if (days >= days_in_month(month, year)) begin
                            days <= 5'd1;
                            if (month >= 4'd12) begin
                                month <= 4'd1;
                                year  <= year + 8'd1;
                            end else month <= month + 4'd1;
                        end else days <= days + 5'd1;
                    end
                end else begin
                    subsec <= subsec_next[14:0];
                end
            end

            // MMIO writes
            if (bus_req && bus_we) begin
                case (bus_addr)
                    4'd0: begin // CTRL
                        ctrl_en    <= bus_wdata[0];
                        ctrl_ext   <= bus_wdata[1];
                        alarm_en   <= bus_wdata[2];
                        sec_irq_en <= bus_wdata[3];
                    end
                    4'd1: prescale <= bus_wdata[15:0];
                    4'd2: seconds  <= bus_wdata[5:0];
                    4'd3: minutes  <= bus_wdata[5:0];
                    4'd4: hours    <= bus_wdata[4:0];
                    4'd5: days     <= bus_wdata[4:0];
                    4'd6: month    <= bus_wdata[3:0];
                    4'd7: year     <= bus_wdata[7:0];
                    4'd9: alm_s    <= bus_wdata[5:0];
                    4'd10: alm_m   <= bus_wdata[5:0];
                    4'd11: alm_h   <= bus_wdata[4:0];
                    4'd12: begin // STATUS write-1-to-clear
                        if (bus_wdata[0]) alarm_pend <= 1'b0;
                        if (bus_wdata[1]) sec_pend   <= 1'b0;
                    end
                    4'd13: trim <= bus_wdata[7:0];
                    default: begin end
                endcase
            end
        end
    end

    // ---- combinational read mux ----
    always @* begin
        case (bus_addr)
            4'd0:  bus_rdata = {28'd0, 2'b00, sec_irq_en, alarm_en, ctrl_ext, ctrl_en};
            4'd1:  bus_rdata = {16'd0, prescale};
            4'd2:  bus_rdata = {26'd0, seconds};
            4'd3:  bus_rdata = {26'd0, minutes};
            4'd4:  bus_rdata = {27'd0, hours};
            4'd5:  bus_rdata = {27'd0, days};
            4'd6:  bus_rdata = {28'd0, month};
            4'd7:  bus_rdata = {24'd0, year};
            4'd8:  bus_rdata = {17'd0, subsec};
            4'd9:  bus_rdata = {26'd0, alm_s};
            4'd10: bus_rdata = {26'd0, alm_m};
            4'd11: bus_rdata = {27'd0, alm_h};
            4'd12: bus_rdata = {30'd0, sec_pend, alarm_pend};
            4'd13: bus_rdata = {24'd0, trim};
            default: bus_rdata = 32'd0;
        endcase
    end
endmodule
`default_nettype wire
