// SPI master peripheral (milestone 5s) for the GF180MCU smart-meter SoC.
// Role: external non-volatile storage for the 15-min load profile,
// event/tamper log and DLMS billing data (IS 15959) -- SPI NOR flash
// or FRAM (SMART_METER.md: 35-90 days interval data). Also usable for
// a comms-module / tamper-sensor SPI slave on the spare chip selects.
// Features:
//  - all four SPI modes (CPOL/CPHA), MSB- or LSB-first, 8-bit frames
//    (flash/FRAM command sets are byte-oriented; wider frames buy
//    nothing here and cost shift-register area -- PPA).
//  - SCK = f_sysclk / (2*(DIV+1)), DIV 8-bit: 5 MHz max at the 10 MHz
//    sim/board clock, down to ~19.5 kHz for slow slaves / bring-up.
//  - 4 chip selects, firmware-asserted (CTRL.cs_sel + CTRL.cs_assert)
//    so a flash transaction (cmd + 24-bit addr + 256 B page) holds CS
//    across the whole burst -- auto-CS-per-byte would break it.
//  - 8-byte TX and RX FIFOs (page-program bursts without per-byte IRQ;
//    same register-FIFO style as uart.v). Sticky RX/TX overrun (W1C).
//  - loopback bit for factory self-test (MISO := MOSI internally).
// MMIO: 64-byte window at 0x4000_0300 (soc_full decode), word registers,
// bus_addr[5:2] selects. DATA read pops the RX FIFO, DATA write pushes
// the TX FIFO -- both need the CPU's true bus_req strobe (S_MEM only,
// see 5r bus fix). Configure CPOL/CPHA/DIV while CTRL.en=0.
// IRQ (level): (rx_not_empty & rx_irq_en) | (tx_empty & !busy &
// tx_irq_en) | (any sticky overrun & err_irq_en) -> cpu mip[21].
// PPA: divider + shift registers toggle only while a byte is in flight
// (CTRL.en=1 and TX FIFO non-empty); idle SPI draws no dynamic power.
// MISO is sampled directly (no synchroniser): the slave is synchronous
// to the SCK this block generates, so a 2-flop sync would only eat the
// setup margin at high DIV=0 rates.
`default_nettype none
module spi (
    input  wire        clk,
    input  wire        rst_n,
    output reg         sck,
    output reg         mosi,
    input  wire        miso,
    output wire [3:0]  cs_n,          // active-low, one asserted at a time
    input  wire        bus_req,       // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,      // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    // ---- registers ----
    reg        ctrl_en, cpol, cpha, lsb_first, loopback;
    reg        rx_irq_en, tx_irq_en, err_irq_en;
    reg [1:0]  cs_sel;
    reg        cs_assert;
    reg [7:0]  clk_div;
    reg        err_rx_overrun, err_tx_overrun;

    assign cs_n = (ctrl_en && cs_assert) ? ~(4'b0001 << cs_sel) : 4'b1111;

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
    wire tx_drop = bus_wr && (bus_addr == 4'd3) &&  tx_full;
    wire rx_pop  = bus_rd && (bus_addr == 4'd3) && !rx_empty;

    // bit-reverse for LSB-first (wiring only, engine stays MSB-first)
    function [7:0] brev(input [7:0] b);
        brev = {b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]};
    endfunction

    // ---- transfer engine ----
    // 16 SCK edges per byte (8 cycles): even edges are "leading"
    // (away from CPOL idle), odd edges "trailing" (back to idle).
    // CPHA=0: sample on leading, shift on trailing, first MOSI bit
    //         presented at load, before the first edge.
    // CPHA=1: shift on leading (first leading presents bit 7),
    //         sample on trailing.
    reg        busy;
    reg [7:0]  div_cnt;
    reg [3:0]  edge_cnt;              // 0..15
    reg [7:0]  tx_shift, rx_shift;

    wire miso_in = loopback ? mosi : miso;
    wire div_tick = busy && (div_cnt == clk_div);
    wire leading  = ~edge_cnt[0];
    wire sample_edge = div_tick && (leading != cpha);
    wire shift_edge  = div_tick && (leading == cpha);
    wire last_edge   = div_tick && (edge_cnt == 4'd15);

    wire [7:0] tx_head_norm = lsb_first ? brev(tx_mem[tx_rd])
                                        : tx_mem[tx_rd];
    // byte completes on the last (trailing) edge: for CPHA=1 that edge
    // also samples bit 0, so fold miso_in in combinationally.
    wire [7:0] rx_done_norm = cpha ? {rx_shift[6:0], miso_in} : rx_shift;
    wire [7:0] rx_done = lsb_first ? brev(rx_done_norm) : rx_done_norm;
    wire rx_push = last_edge && !rx_full;
    wire rx_drop = last_edge &&  rx_full;

    // load next byte at the last edge (back-to-back, half-period gap)
    // or from idle as soon as the TX FIFO is non-empty.
    wire load_next = ctrl_en && !tx_empty && (!busy || last_edge);

    assign irq = ((rx_irq_en && !rx_empty)
               || (tx_irq_en && tx_empty && !busy)
               || (err_irq_en && (err_rx_overrun || err_tx_overrun)));

    // ---- register read (combinational; DATA shows FIFO head) ----
    always @* begin
        case (bus_addr)
            4'd0: bus_rdata = {19'd0, cs_assert, cs_sel, err_irq_en,
                               tx_irq_en, rx_irq_en, loopback, lsb_first,
                               cpha, cpol, ctrl_en};
            4'd1: bus_rdata = {24'd0, clk_div};
            4'd2: bus_rdata = {16'd0, tx_cnt, rx_cnt, 2'b00,
                               err_tx_overrun, err_rx_overrun,
                               tx_empty, busy, tx_full, !rx_empty};
            4'd3: bus_rdata = {24'd0, rx_mem[rx_rd]};
            default: bus_rdata = 32'd0;
        endcase
    end

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_en <= 1'b0; cpol <= 1'b0; cpha <= 1'b0;
            lsb_first <= 1'b0; loopback <= 1'b0;
            rx_irq_en <= 1'b0; tx_irq_en <= 1'b0; err_irq_en <= 1'b0;
            cs_sel <= 2'd0; cs_assert <= 1'b0;
            clk_div <= 8'd0;
            err_rx_overrun <= 1'b0; err_tx_overrun <= 1'b0;
            tx_wr <= 3'd0; tx_rd <= 3'd0; rx_wr <= 3'd0; rx_rd <= 3'd0;
            tx_cnt <= 4'd0; rx_cnt <= 4'd0;
            busy <= 1'b0; div_cnt <= 8'd0; edge_cnt <= 4'd0;
            tx_shift <= 8'd0; rx_shift <= 8'd0;
            sck <= 1'b0; mosi <= 1'b0;
        end else begin
            // ---- register writes ----
            if (bus_wr) begin
                case (bus_addr)
                    4'd0: begin
                        ctrl_en    <= bus_wdata[0];
                        cpol       <= bus_wdata[1];
                        cpha       <= bus_wdata[2];
                        lsb_first  <= bus_wdata[3];
                        loopback   <= bus_wdata[4];
                        rx_irq_en  <= bus_wdata[5];
                        tx_irq_en  <= bus_wdata[6];
                        err_irq_en <= bus_wdata[7];
                        cs_sel     <= bus_wdata[9:8];
                        cs_assert  <= bus_wdata[10];
                    end
                    4'd1: clk_div <= bus_wdata[7:0];
                    4'd2: begin   // W1C sticky overruns
                        if (bus_wdata[4]) err_rx_overrun <= 1'b0;
                        if (bus_wdata[5]) err_tx_overrun <= 1'b0;
                    end
                    default: ;
                endcase
            end
            if (tx_drop) err_tx_overrun <= 1'b1;
            if (rx_drop) err_rx_overrun <= 1'b1;

            // ---- FIFOs ----
            if (tx_push) begin
                tx_mem[tx_wr] <= bus_wdata[7:0];
                tx_wr <= tx_wr + 3'd1;
            end
            if (rx_pop) rx_rd <= rx_rd + 3'd1;
            if (rx_push) begin
                rx_mem[rx_wr] <= rx_done;
                rx_wr <= rx_wr + 3'd1;
            end
            case ({tx_push, load_next})
                2'b10: tx_cnt <= tx_cnt + 4'd1;
                2'b01: tx_cnt <= tx_cnt - 4'd1;
                default: ;
            endcase
            case ({rx_push, rx_pop})
                2'b10: rx_cnt <= rx_cnt + 4'd1;
                2'b01: rx_cnt <= rx_cnt - 4'd1;
                default: ;
            endcase

            // ---- engine ----
            if (!ctrl_en) begin
                busy <= 1'b0;
                div_cnt <= 8'd0;
                edge_cnt <= 4'd0;
                sck <= cpol;
            end else if (load_next) begin
                // start (or chain) a byte: SCK rests at CPOL for one
                // half period before the first leading edge.
                busy <= 1'b1;
                div_cnt <= 8'd0;
                edge_cnt <= 4'd0;
                tx_shift <= tx_head_norm;
                rx_shift <= 8'd0;
                tx_rd <= tx_rd + 3'd1;
                sck <= cpol;
                if (!cpha) mosi <= tx_head_norm[7];
            end else if (busy) begin
                if (div_tick) begin
                    div_cnt <= 8'd0;
                    sck <= ~sck;
                    if (sample_edge)
                        rx_shift <= {rx_shift[6:0], miso_in};
                    if (shift_edge) begin
                        if (cpha) begin
                            mosi <= tx_shift[7];
                            tx_shift <= {tx_shift[6:0], 1'b0};
                        end else begin
                            tx_shift <= {tx_shift[6:0], 1'b0};
                            mosi <= tx_shift[6];
                        end
                    end
                    if (last_edge) begin
                        busy <= 1'b0;
                        edge_cnt <= 4'd0;
                    end else begin
                        edge_cnt <= edge_cnt + 4'd1;
                    end
                end else begin
                    div_cnt <= div_cnt + 8'd1;
                end
            end else begin
                sck <= cpol;
                div_cnt <= 8'd0;
                edge_cnt <= 4'd0;
            end
        end
    end
endmodule
`default_nettype wire
