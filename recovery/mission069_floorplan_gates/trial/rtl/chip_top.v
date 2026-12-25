// chip_top.v -- digital-core top for PnR (milestone 5z).
//
// Wraps soc_full (RV32IMC + metrology + peripherals, USE_CIC=0) with
// the ADC digital front-end that soc_full does not contain:
//   adc_timing (mclk domain) -> phi1/phi2/comp_clk1n/comp_clk2/
//     latch_en to the analogue modulator (pins while the analogue
//     block is not yet laid out; internal nets in the mixed-signal
//     top), bit_valid strobe at fs = mclk/16.
//   3x cic_decimator (mclk domain, en = bit_valid) decimating the
//     V / I / I-neutral sigma-delta bitstreams 819.2 kHz -> 6.4 kHz.
//     Before 5z the only CIC path was inside soc_top clocked by the
//     system clock with no enable, which is only correct if
//     clk == fs; at the 10 MHz system clock it would integrate each
//     bit ~12x. The enable port added in 5z fixes that.
//   droop_comp (5au, mclk domain): 4th-order IIR inverse of the
//     sinc3 CIC droop to 2.5 kHz, shared sequential MAC over the
//     3 channels, between the CICs and the CDC hold registers.
//   Toggle synchroniser carrying the 6.4 kHz sample triple from the
//     mclk domain into the clk domain: data registers hold for a
//     full 156.25 us sample period, only the toggle crosses through
//     2 flops, so the multi-bit data is stable long before the
//     synchronised valid pulse samples it (standard MCP formulation;
//     constrain with set_max_delay / false-path on the data bus).
//
// Clock plan (recorded 5z, PNR_PLAN blocker 3):
//   clk     10 MHz system clock (firmware/RTL defaults: UART baud,
//           relay 1 kHz tick TICK_DIV=10000, LCD frame divider).
//   mclk    13.1072 MHz = 16 x 819.2 kHz ADC master clock
//           (= 32.768 kHz x 400, PLL from the RTC crystal or own xtal).
//   rtc_clk 32.768 kHz crystal (RTC peripheral synchronises it).
// Keeping clk at 10 MHz preserves every verified firmware constant;
// unifying on 13.1072 MHz would silently retime the relay ms tick
// (+31%) and LCD/UART defaults. Two clock pins is the cheaper PPA
// trade. STA: clk 100 ns, mclk 76.29 ns, rtc_clk async/false-path.
//
// Pin budget (digital core, this top): 63 signal pins.
//   clocks/reset 4 (clk, mclk, rtc_clk, rst_n)
//   UART 2, SPI 7, LCD 37 (4 COM + 32 SEG + pol), relay 4
//   ADC digital 8 (3 bitstream in, 5 timing out) -- internal once
//     the analogue modulator is on-die, leaving 55 product pins
//     + analogue V/I sense + power/ground pads (pad ring step).
//   status 1 (cpu_fault; IRQs and cpu_sleeping stay internal --
//     sleeping is a clock-gating hint, not a pin).
// LCD is 37 of 55 product pins: a reduced-segment glass or a
// COM/SEG pin-share scheme is the lever if a 48-I/O slot is targeted.
//
// Memories are OCD SRAM macros inside soc_full (imem 16 KB, dmem
// 4 KB); imem is loaded at power-on by the hardware SPI boot
// loader (5aa, BOOT_ENABLE=1: A/B slots + CRC32 on SPI CS0, CPU
// held in reset until verified, boot_fail drives cpu_fault).
`default_nettype none
module chip_top #(
    parameter WINDOW = 12800
) (
    input  wire        clk,        // 10 MHz system clock
    input  wire        mclk,       // 13.1072 MHz ADC master clock
    input  wire        rtc_clk,    // 32.768 kHz crystal
    input  wire        rst_n,
    // sigma-delta bitstreams from the analogue modulators
    input  wire        v_bit,
    input  wire        i_bit,
    input  wire        in_bit,
    // modulator timing to the analogue block (level-shift in pad ring)
    output wire        adc_phi1,
    output wire        adc_phi2,
    output wire        adc_comp_clk1n,
    output wire        adc_comp_clk2,
    output wire        adc_latch_en,
    // HP PRBS dither control to the analogue channels (5as;
    // internal nets in the mixed-signal top, decorrelated seeds)
    output wire        adc_dit_v,  output wire adc_ditb_v,
    output wire        adc_dit_i,  output wire adc_ditb_i,
    output wire        adc_dit_n,  output wire adc_ditb_n,
    // UART: optical port / comms module
    input  wire        uart_rxd,
    output wire        uart_txd,
    // SPI: external flash/FRAM
    output wire        spi_sck,
    output wire        spi_mosi,
    input  wire        spi_miso,
    output wire [3:0]  spi_cs_n,
    // LCD glass
    output wire [3:0]  lcd_com,
    output wire [31:0] lcd_seg,
    output wire        lcd_pol,
    // latching relay
    input  wire        relay_zc,
    input  wire        relay_fb,
    output wire        relay_coil_set,
    output wire        relay_coil_reset,
    // status
    output wire        cpu_fault
);
    // ---- reset synchronisers (5ac) ----
    // mclk domain keeps async-assert reset (phi/CIC outputs must
    // be safe before mclk runs) with synchronous deassertion;
    // clk domain is synchronous-reset (see soc_full) and its
    // toggle synchroniser takes the clk-synchronised reset.
    reg [1:0] rst_sync_m, rst_sync_c;
    always @(posedge mclk or negedge rst_n) begin
        if (!rst_n) rst_sync_m <= 2'b00;
        else rst_sync_m <= {rst_sync_m[0], 1'b1};
    end
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) rst_sync_c <= 2'b00;
        else rst_sync_c <= {rst_sync_c[0], 1'b1};
    end
    wire rst_n_m = rst_sync_m[1];
    wire rst_n_c = rst_sync_c[1];

    // ---- ADC timing (mclk domain) ----
    wire bit_valid;
    adc_timing u_adc_timing (
        .clk(mclk), .rst_n(rst_n_m), .enable(1'b1),
        .phi1(adc_phi1), .phi2(adc_phi2),
        .comp_clk1n(adc_comp_clk1n), .comp_clk2(adc_comp_clk2),
        .latch_en(adc_latch_en), .bit_valid(bit_valid),
        .fs_tick());

    // ---- dither LFSRs (mclk domain, one step per fs sample) ----
    adc_dither #(.SEED(16'hACE1)) u_dit_v (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid), .dit(adc_dit_v), .ditb(adc_ditb_v));
    adc_dither #(.SEED(16'h1D3F)) u_dit_i (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid), .dit(adc_dit_i), .ditb(adc_ditb_i));
    adc_dither #(.SEED(16'h7A5C)) u_dit_n (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid), .dit(adc_dit_n), .ditb(adc_ditb_n));

    // ---- CIC decimators (mclk domain, fs-rate enable) ----
    wire signed [17:0] v_dec, i_dec, in_dec;
    wire cic_valid;
    cic_decimator cic_v (.clk(mclk), .rst_n(rst_n_m), .en(bit_valid),
                         .bit_in(v_bit), .sample_out(v_dec),
                         .sample_valid(cic_valid));
    cic_decimator cic_i (.clk(mclk), .rst_n(rst_n_m), .en(bit_valid),
                         .bit_in(i_bit), .sample_out(i_dec),
                         .sample_valid());
    cic_decimator cic_n (.clk(mclk), .rst_n(rst_n_m), .en(bit_valid),
                         .bit_in(in_bit), .sample_out(in_dec),
                         .sample_valid());

    // ---- droop compensation (mclk domain, 5au) ----
    wire signed [17:0] v_comp, i_comp, in_comp;
    wire comp_valid, comp_sat;
    droop_comp u_droop (.clk(mclk), .rst_n(rst_n_m),
                        .in_valid(cic_valid),
                        .v_in(v_dec), .i_in(i_dec), .n_in(in_dec),
                        .out_valid(comp_valid),
                        .v_out(v_comp), .i_out(i_comp),
                        .n_out(in_comp), .sat(comp_sat));

    // ---- CDC: mclk -> clk, toggle synchroniser ----
    // Hold registers in the source domain; toggle flips per sample.
    reg signed [17:0] v_hold, i_hold, in_hold;
    reg toggle_m;
    always @(posedge mclk or negedge rst_n_m) begin
        if (!rst_n_m) begin
            v_hold <= 0; i_hold <= 0; in_hold <= 0; toggle_m <= 1'b0;
        end else if (comp_valid) begin
            v_hold <= v_comp; i_hold <= i_comp; in_hold <= in_comp;
            toggle_m <= ~toggle_m;
        end
    end
    reg [2:0] toggle_sync;
    always @(posedge clk) begin
        if (!rst_n_c) toggle_sync <= 3'b000;
        else toggle_sync <= {toggle_sync[1:0], toggle_m};
    end
    wire sample_valid = toggle_sync[2] ^ toggle_sync[1];
    // Data sampled by soc_full on sample_valid: v_hold etc. changed
    // >= 2 clk cycles earlier and hold for 156 us (MCP, see header).

    // ---- SoC ----
    soc_full #(.WINDOW(WINDOW), .USE_CIC(0), .BOOT_ENABLE(1)) u_soc (
        .clk(clk), .rst_n(rst_n),
        .sample_valid(sample_valid),
        .v_sample(v_hold), .i_sample(i_hold), .in_sample(in_hold),
        .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
        .rtc_clk(rtc_clk),
        .uart_rxd(uart_rxd), .uart_txd(uart_txd),
        .spi_sck(spi_sck), .spi_mosi(spi_mosi), .spi_miso(spi_miso),
        .spi_cs_n(spi_cs_n),
        .lcd_com(lcd_com), .lcd_seg(lcd_seg), .lcd_pol(lcd_pol),
        .relay_zc(relay_zc), .relay_fb(relay_fb),
        .relay_coil_set(relay_coil_set),
        .relay_coil_reset(relay_coil_reset),
        .irq_window(), .irq_result(), .irq_rtc_alarm(), .irq_rtc_sec(),
        .irq_uart(), .irq_spi(), .irq_lcd(), .irq_relay(), .irq_aes(),
        .irq_trng(),
        .cpu_halted(), .cpu_fault(cpu_fault), .cpu_sleeping());
endmodule
`default_nettype wire
