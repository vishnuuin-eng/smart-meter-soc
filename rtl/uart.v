// UART peripheral (milestone 5r) for the GF180MCU smart-meter SoC.
// One UART serves the two meter serial ports by configuration:
//  - optical port: IEC 62056-21 mode C, 300 baud wake-up then negotiated
//    baud, 7 data bits / even parity / 1 stop (7E1);
//  - comms-module port (RF/PLC/cellular modem): 8N1, up to 115200 baud
//    for DLMS/COSEM HDLC frames.
// Features:
//  - fractional-N baud generator: 16x tick from a 16-bit phase
//    accumulator, BAUD_INC = round(16*baud*65536/f_sysclk). Exact
//    average baud at any sysclk (a plain divider at 10 MHz gives
//    +3.5% error at 115200 with 16x oversampling; the NCO gives <0.01%).
//  - 8-byte TX and RX FIFOs (DLMS frame bursts without per-byte IRQ).
//  - RX: 2-flop synchroniser, start-edge detect, majority-of-3 sampling
//    around mid-bit (ticks 6/7/8 of 16), false-start rejection.
//  - parity (none/even/odd), 7/8 data bits, 1/2 stop bits; sticky
//    overrun / parity / framing / break flags (write-1-to-clear).
//  - loopback bit for factory self-test.
// MMIO: 64-byte window at 0x4000_0200 (soc_full decode), word registers,
// bus_addr[5:2] selects. DATA read pops the RX FIFO, DATA write pushes
// the TX FIFO -- both need the CPU's true bus_req strobe (S_MEM only);
// a combinational-read-only bus would pop on speculative addresses.
// IRQ (level): (rx_not_empty & rx_irq_en) | (tx_empty & tx_irq_en) |
// (any sticky error & err_irq_en) -> cpu mip[20].
// PPA: baud NCO + counters toggle only while CTRL.en=1; FIFOs are
// registers (8x8 x2). Idle UART (en=0) draws no dynamic power.
`default_nettype none
module uart (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        rxd,           // serial in (idle high)
    output reg         txd,           // serial out (idle high)
    input  wire        bus_req,       // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,      // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    // ---- registers ----
    reg        ctrl_en, rx_irq_en, tx_irq_en, err_irq_en, loopback;
    reg [1:0]  parity_mode;           // 0 none, 1 even, 2 odd
    reg        data7;                 // 0: 8 data bits, 1: 7 data bits
    reg        stop2;                 // 0: 1 stop bit, 1: 2 stop bits
    reg [15:0] baud_inc;
    reg        err_overrun, err_parity, err_framing, err_break;

    wire [3:0] ndata = data7 ? 4'd7 : 4'd8;
    wire       has_parity = (parity_mode != 2'd0);

    // ---- fractional-N 16x baud tick ----
    reg [15:0] nco_acc;
    wire [16:0] nco_next = {1'b0, nco_acc} + {1'b0, baud_inc};
    wire tick16 = ctrl_en && nco_next[16];

    // ---- FIFOs (8 deep) ----
    reg [7:0] tx_mem [0:7];
    reg [7:0] rx_mem [0:7];
    reg [2:0] tx_wr, tx_rd, rx_wr, rx_rd;
    reg [3:0] tx_cnt, rx_cnt;
    wire tx_full  = (tx_cnt == 4'd8);
    wire tx_empty = (tx_cnt == 4'd0);
    wire rx_full  = (rx_cnt == 4'd8);
    wire rx_empty = (rx_cnt == 4'd0);

    wire bus_wr = bus_req && bus_we;
    wire bus_rd = bus_req && !bus_we;
    wire tx_push = bus_wr && (bus_addr == 4'd3) && !tx_full;
    wire rx_pop  = bus_rd && (bus_addr == 4'd3) && !rx_empty;

    // ---- TX engine ----
    reg        tx_busy;
    reg [11:0] tx_shift;              // frame bits, LSB first
    reg [3:0]  tx_bits_left;
    reg [3:0]  tx_phase;              // 16x ticks within current bit
    wire       tx_pop = tick16 && !tx_busy && !tx_empty && ctrl_en;

    // frame construction for the byte at the FIFO head
    wire [7:0] tx_byte = tx_mem[tx_rd];
    wire [7:0] tx_data = data7 ? {1'b0, tx_byte[6:0]} : tx_byte;
    wire       tx_par  = (parity_mode == 2'd1) ? (^tx_data) : ~(^tx_data);
    // {stop(s), parity?, data, start} packed LSB-first; unused top = 1
    reg [11:0] tx_frame;
    reg [3:0]  tx_frame_bits;
    always @* begin
        tx_frame = 12'hFFF;
        tx_frame[0] = 1'b0;                       // start
        if (data7) tx_frame[7:1] = tx_byte[6:0];
        else       tx_frame[8:1] = tx_byte;
        tx_frame_bits = 4'd1 + ndata + (has_parity ? 4'd1 : 4'd0)
                      + (stop2 ? 4'd2 : 4'd1);
        if (has_parity) tx_frame[1 + ndata] = tx_par;
        // stop bits are already 1 in the 12'hFFF fill
    end

    // ---- RX engine ----
    wire rx_in = loopback ? txd : rxd;
    reg rx_s1, rx_s2, rx_prev;
    localparam RX_IDLE = 3'd0, RX_START = 3'd1, RX_DATA = 3'd2,
               RX_PARITY = 3'd3, RX_STOP = 3'd4;
    reg [2:0] rx_state;
    reg [3:0] rx_phase;               // 16x ticks within current bit
    reg [3:0] rx_bit_idx;
    reg [7:0] rx_shift;
    reg       rx_parity_err;          // for the frame in progress
    reg       samp_a, samp_b;         // majority samples at ticks 6,7
    wire      rx_sample = (samp_a & samp_b) | (samp_a & rx_s2)
                        | (samp_b & rx_s2);
    wire      rx_edge = ctrl_en && (rx_state == RX_IDLE)
                        && rx_prev && !rx_s2;
    // a completed frame is pushed at the mid-stop-bit sample
    wire      rx_frame_done = tick16 && (rx_state == RX_STOP)
                              && (rx_phase == 4'd8);
    wire      rx_push = rx_frame_done && !rx_full;

    assign irq = ((rx_irq_en && !rx_empty)
               || (tx_irq_en && tx_empty && !tx_busy)
               || (err_irq_en && (err_overrun || err_parity
                                  || err_framing || err_break)));

    // ---- register read (combinational; DATA shows FIFO head) ----
    always @* begin
        case (bus_addr)
            4'd0: bus_rdata = {22'd0, stop2, data7, parity_mode, loopback,
                               err_irq_en, tx_irq_en, rx_irq_en, ctrl_en};
            4'd1: bus_rdata = {16'd0, baud_inc};
            4'd2: bus_rdata = {16'd0, tx_cnt, rx_cnt, 1'b0,
                               err_break, err_framing, err_parity,
                               err_overrun, !tx_busy && tx_empty,
                               !tx_full, !rx_empty};
            4'd3: bus_rdata = {24'd0, rx_mem[rx_rd]};
            default: bus_rdata = 32'd0;
        endcase
    end

    integer i;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_en <= 1'b0; rx_irq_en <= 1'b0; tx_irq_en <= 1'b0;
            err_irq_en <= 1'b0; loopback <= 1'b0;
            parity_mode <= 2'd0; data7 <= 1'b0; stop2 <= 1'b0;
            baud_inc <= 16'd1007;     // 9600 baud @ 10 MHz sysclk
            err_overrun <= 1'b0; err_parity <= 1'b0;
            err_framing <= 1'b0; err_break <= 1'b0;
            nco_acc <= 16'd0;
            tx_wr <= 3'd0; tx_rd <= 3'd0; rx_wr <= 3'd0; rx_rd <= 3'd0;
            tx_cnt <= 4'd0; rx_cnt <= 4'd0;
            txd <= 1'b1; tx_busy <= 1'b0; tx_shift <= 12'hFFF;
            tx_bits_left <= 4'd0; tx_phase <= 4'd0;
            rx_s1 <= 1'b1; rx_s2 <= 1'b1; rx_prev <= 1'b1;
            rx_state <= RX_IDLE; rx_phase <= 4'd0; rx_bit_idx <= 4'd0;
            rx_shift <= 8'd0; rx_parity_err <= 1'b0;
            samp_a <= 1'b1; samp_b <= 1'b1;
            for (i = 0; i < 8; i = i + 1) begin
                tx_mem[i] <= 8'd0; rx_mem[i] <= 8'd0;
            end
        end else begin
            // ---- baud NCO ----
            if (ctrl_en) nco_acc <= nco_next[15:0];

            // ---- RX synchroniser ----
            rx_s1 <= rx_in; rx_s2 <= rx_s1; rx_prev <= rx_s2;

            // ---- register writes ----
            if (bus_wr) begin
                case (bus_addr)
                    4'd0: begin
                        ctrl_en    <= bus_wdata[0];
                        rx_irq_en  <= bus_wdata[1];
                        tx_irq_en  <= bus_wdata[2];
                        err_irq_en <= bus_wdata[3];
                        loopback   <= bus_wdata[4];
                        parity_mode <= bus_wdata[6:5];
                        data7      <= bus_wdata[7];
                        stop2      <= bus_wdata[8];
                    end
                    4'd1: baud_inc <= bus_wdata[15:0];
                    4'd2: begin       // write-1-to-clear sticky errors
                        if (bus_wdata[3]) err_overrun <= 1'b0;
                        if (bus_wdata[4]) err_parity  <= 1'b0;
                        if (bus_wdata[5]) err_framing <= 1'b0;
                        if (bus_wdata[6]) err_break   <= 1'b0;
                    end
                    default: ;
                endcase
            end

            // ---- TX FIFO push / pop ----
            if (tx_push) begin
                tx_mem[tx_wr] <= bus_wdata[7:0];
                tx_wr <= tx_wr + 3'd1;
            end
            if (tx_pop) tx_rd <= tx_rd + 3'd1;
            case ({tx_push, tx_pop})
                2'b10: tx_cnt <= tx_cnt + 4'd1;
                2'b01: tx_cnt <= tx_cnt - 4'd1;
                default: ;
            endcase

            // ---- RX FIFO push / pop ----
            if (rx_push) begin
                rx_mem[rx_wr] <= data7 ? {1'b0, rx_shift[6:0]} : rx_shift;
                rx_wr <= rx_wr + 3'd1;
            end
            if (rx_pop) rx_rd <= rx_rd + 3'd1;
            case ({rx_push, rx_pop})
                2'b10: rx_cnt <= rx_cnt + 4'd1;
                2'b01: rx_cnt <= rx_cnt - 4'd1;
                default: ;
            endcase
            if (rx_frame_done && rx_full) err_overrun <= 1'b1;

            // ---- TX engine ----
            if (!ctrl_en) begin
                tx_busy <= 1'b0; txd <= 1'b1; tx_phase <= 4'd0;
            end else if (tx_pop) begin
                tx_shift <= tx_frame;
                tx_bits_left <= tx_frame_bits;
                txd <= 1'b0;                  // start bit
                tx_busy <= 1'b1;
                tx_phase <= 4'd0;
            end else if (tx_busy && tick16) begin
                if (tx_phase == 4'd15) begin
                    tx_phase <= 4'd0;
                    if (tx_bits_left == 4'd1) begin
                        tx_busy <= 1'b0;
                        txd <= 1'b1;
                    end else begin
                        tx_bits_left <= tx_bits_left - 4'd1;
                        tx_shift <= {1'b1, tx_shift[11:1]};
                        txd <= tx_shift[1];
                    end
                end else tx_phase <= tx_phase + 4'd1;
            end

            // ---- RX engine ----
            if (!ctrl_en) begin
                rx_state <= RX_IDLE; rx_phase <= 4'd0;
            end else if (rx_edge) begin
                rx_state <= RX_START;
                rx_phase <= 4'd0;
                rx_parity_err <= 1'b0;
            end else if (rx_state != RX_IDLE && tick16) begin
                if (rx_phase == 4'd6) samp_a <= rx_s2;
                if (rx_phase == 4'd7) samp_b <= rx_s2;
                if (rx_phase == 4'd15) begin
                    rx_phase <= 4'd0;
                end else begin
                    rx_phase <= rx_phase + 4'd1;
                end
                if (rx_phase == 4'd8) begin   // mid-bit decision point
                    case (rx_state)
                        RX_START: begin
                            if (rx_sample) rx_state <= RX_IDLE; // false start
                            else begin
                                rx_state <= RX_DATA;
                                rx_bit_idx <= 4'd0;
                                rx_shift <= 8'd0;
                            end
                        end
                        RX_DATA: begin
                            rx_shift[rx_bit_idx[2:0]] <= rx_sample;
                            if (rx_bit_idx == ndata - 4'd1)
                                rx_state <= has_parity ? RX_PARITY : RX_STOP;
                            else rx_bit_idx <= rx_bit_idx + 4'd1;
                        end
                        RX_PARITY: begin
                            // expected parity over received data bits
                            if (rx_sample != ((parity_mode == 2'd1)
                                    ? (^(data7 ? {1'b0, rx_shift[6:0]}
                                               : rx_shift))
                                    : ~(^(data7 ? {1'b0, rx_shift[6:0]}
                                                : rx_shift))))
                                rx_parity_err <= 1'b1;
                            rx_state <= RX_STOP;
                        end
                        RX_STOP: begin
                            rx_state <= RX_IDLE;
                            if (rx_parity_err) err_parity <= 1'b1;
                            if (!rx_sample) begin
                                err_framing <= 1'b1;
                                if (rx_shift == 8'd0) err_break <= 1'b1;
                            end
                        end
                        default: rx_state <= RX_IDLE;
                    endcase
                end
            end
        end
    end
endmodule
`default_nettype wire
