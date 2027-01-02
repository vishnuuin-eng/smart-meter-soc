// chip_top_iface.v -- Mission174 child B candidate: Mission173
// candidate rtl/chip_top.v copy with Mission172 analog_if
// integrated. CANDIDATE ONLY: production HOLD, 0 fully qualified,
// production RTL untouched, no BG change, not pushed.
//
// Changes vs chip_top.v (everything else identical in structure):
//  1. v_bit/i_bit/in_bit top inputs REMOVED. COMP differential
//     bits enter via analog_if (comp_*_outp/outb), are captured
//     on adc_timing bit_valid, and feed the CICs registered,
//     one mclk later, en = bit_valid_out. All 3 channels shift
//     together; droop/CDC/soc path unchanged.
//  2. adc_timing.enable = analog_if.adc_timing_en (= CLK_EN)
//     instead of 1'b1. adc_phi*/adc_comp_clk*/adc_latch_en stay
//     top outputs as TEST ONLY: they must NOT drive the analog
//     assembly internal PHI1/2, COMP_CLK1N/2, RST (internal-only
//     class, Mission171; CLK134 generates them from CLK_EN/M,
//     assumed A3/A5 in analog_if README). East test pads in
//     chip_pads become test-only or are removed -- pad-map
//     decision owed, not made here.
//  3. adc_dit* dither outputs kept as top/test outputs. NOTE:
//     ANALOG170F 136-port list has NO dither port [M Mission171]
//     and chip_pads.v does not connect adc_dit* at all [M read];
//     dither destination is an open analog slice, not wired here.
//  4. analog_if instantiated; its 91 analog-side signals are top
//     ports (83 out / 8 in, counted in iface_integration.md) for
//     PnR pin placement along analog north edge / east channel.
//     In final integration these are ANALOG170F macro pins, not
//     pads. Missing-source 10 (CLK_V16, POR_NT1, BG_ib/ic x8)
//     have NO ports here, deliberately unconnected. Supply 3 +
//     sense 6 are pads/PDN only, not RTL. Sense VIN/INP vs pad
//     p/n assignment undocumented [U].
//  5. soc_full -> soc_full_iface: CPU MMIO cfg window
//     0x4000_0080.. (see that file). Firmware sequence owed:
//     write TRIM_SHADOW/BG_CTRL_SHADOW -> commit -> bg_ctrl_en
//     -> clk_en_req after POR_OUT/BO_VALID. No eFuse block
//     exists; trim source data is firmware/flash, owed.
//  6. por_ok/bias_valid/trim_loaded are status only here (also
//     readable via cfg STATUS). They deliberately do NOT reset
//     or gate the CPU: CPU must run to load trim before CLK_EN
//     can assert, and must stay alive with AVDD off to diagnose.
//     Gating metrology sample_valid on bias_valid is NOT done:
//     it would drop samples mid-window; owner decision owed.
//
// Clock/reset: clk 10 MHz, mclk 13.1072 MHz, rtc 32.768 kHz as
// chip_top. analog_if takes raw rst_n (async assert both
// domains, as designed in Mission172); recovery/removal STA and
// async-reset flop cost are owed checks. Level/isolation when
// AVDD off is not RTL (physical slice, Mission171 blocker 6).
`default_nettype none
module chip_top_iface #(
    parameter WINDOW = 12800
) (
    input  wire        clk,        // 10 MHz system clock
    input  wire        mclk,       // 13.1072 MHz ADC master clock
    input  wire        rtc_clk,    // 32.768 kHz crystal
    input  wire        rst_n,
    // ---- analog interface: from ANALOG170F (8) ----
    input  wire        por_out,    // POR_OUT
    input  wire        bo_valid,   // BO_VALID
    input  wire        comp_v_outp, input wire comp_v_outb,
    input  wire        comp_i_outp, input wire comp_i_outb,
    input  wire        comp_n_outp, input wire comp_n_outb,
    // ---- analog interface: to ANALOG170F clock ctrl (2) ----
    output wire        clk_en,     // CLK_EN
    output wire        clk_m,      // CLK_M
    // ---- analog interface: BG trim (56) ----
    output wire [7:0]  bg_s_a,  output wire [7:0] bg_sb_a,
    output wire [7:0]  bg_s_b,  output wire [7:0] bg_sb_b,
    output wire [5:0]  bg_t_a,  output wire [5:0] bg_tb_a,
    output wire [5:0]  bg_t_b,  output wire [5:0] bg_tb_b,
    // ---- analog interface: BG ctrl (25) ----
    output wire        bg_bch,  output wire bg_bchb,
    output wire        bg_sch,  output wire bg_schb,
    output wire        bg_st_a, output wire bg_stb_a,
    output wire        bg_st_b, output wire bg_stb_b,
    output wire        bg_ph1,  output wire bg_ph2,
    output wire        bg_ph3,
    output wire        bg_ckq1, output wire bg_ckq2,
    output wire        bg_ckqb1,output wire bg_ckqb2,
    output wire        bg_ckqh, output wire bg_ckqhb,
    output wire        bg_cks1, output wire bg_cks2,
    output wire        bg_cks3,
    output wire        bg_cksb1,output wire bg_cksb2,
    output wire        bg_cksb3,
    output wire        bg_cksh, output wire bg_ckshb,
    // modulator timing, TEST ONLY (see header note 2)
    output wire        adc_phi1,
    output wire        adc_phi2,
    output wire        adc_comp_clk1n,
    output wire        adc_comp_clk2,
    output wire        adc_latch_en,
    // dither, TEST ONLY / no analog port exists (header note 3)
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
    // ---- reset synchronisers (as chip_top 5ac) ----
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

    // ---- cfg bus from CPU (soc_full_iface decode) ----
    wire        cfg_req, cfg_we;
    wire [3:0]  cfg_addr;
    wire [31:0] cfg_wdata, cfg_rdata;

    // ---- analog interface slice (Mission172, unchanged) ----
    wire bit_valid;        // adc_timing -> analog_if capture
    wire bit_valid_out;    // analog_if -> CIC enable
    wire v_bit, i_bit, in_bit;  // captured COMP bits
    wire adc_timing_en;
    wire bias_valid, por_ok, trim_loaded;
    analog_if u_analog_if (
        .clk(clk), .mclk(mclk), .rst_n(rst_n),
        .cfg_req(cfg_req), .cfg_we(cfg_we), .cfg_addr(cfg_addr),
        .cfg_wdata(cfg_wdata), .cfg_rdata(cfg_rdata),
        .por_out(por_out), .bo_valid(bo_valid),
        .comp_v_outp(comp_v_outp), .comp_v_outb(comp_v_outb),
        .comp_i_outp(comp_i_outp), .comp_i_outb(comp_i_outb),
        .comp_n_outp(comp_n_outp), .comp_n_outb(comp_n_outb),
        .bit_valid_in(bit_valid),
        .clk_en(clk_en), .clk_m(clk_m),
        .bg_s_a(bg_s_a), .bg_sb_a(bg_sb_a),
        .bg_s_b(bg_s_b), .bg_sb_b(bg_sb_b),
        .bg_t_a(bg_t_a), .bg_tb_a(bg_tb_a),
        .bg_t_b(bg_t_b), .bg_tb_b(bg_tb_b),
        .bg_bch(bg_bch), .bg_bchb(bg_bchb),
        .bg_sch(bg_sch), .bg_schb(bg_schb),
        .bg_st_a(bg_st_a), .bg_stb_a(bg_stb_a),
        .bg_st_b(bg_st_b), .bg_stb_b(bg_stb_b),
        .bg_ph1(bg_ph1), .bg_ph2(bg_ph2), .bg_ph3(bg_ph3),
        .bg_ckq1(bg_ckq1), .bg_ckq2(bg_ckq2),
        .bg_ckqb1(bg_ckqb1), .bg_ckqb2(bg_ckqb2),
        .bg_ckqh(bg_ckqh), .bg_ckqhb(bg_ckqhb),
        .bg_cks1(bg_cks1), .bg_cks2(bg_cks2), .bg_cks3(bg_cks3),
        .bg_cksb1(bg_cksb1), .bg_cksb2(bg_cksb2),
        .bg_cksb3(bg_cksb3),
        .bg_cksh(bg_cksh), .bg_ckshb(bg_ckshb),
        .v_bit(v_bit), .i_bit(i_bit), .in_bit(in_bit),
        .bit_valid_out(bit_valid_out),
        .bias_valid(bias_valid), .por_ok(por_ok),
        .trim_loaded(trim_loaded),
        .adc_timing_en(adc_timing_en));
    // status-only sinks (header note 6); keep for debug/STA naming
    wire unused_status = &{1'b0, bias_valid, por_ok, trim_loaded};

    // ---- ADC timing (mclk domain, gated by CLK_EN) ----
    adc_timing u_adc_timing (
        .clk(mclk), .rst_n(rst_n_m), .enable(adc_timing_en),
        .phi1(adc_phi1), .phi2(adc_phi2),
        .comp_clk1n(adc_comp_clk1n), .comp_clk2(adc_comp_clk2),
        .latch_en(adc_latch_en), .bit_valid(bit_valid),
        .fs_tick());

    // ---- dither LFSRs (mclk domain; en follows captured bit) ----
    adc_dither #(.SEED(16'hACE1)) u_dit_v (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid_out), .dit(adc_dit_v), .ditb(adc_ditb_v));
    adc_dither #(.SEED(16'h1D3F)) u_dit_i (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid_out), .dit(adc_dit_i), .ditb(adc_ditb_i));
    adc_dither #(.SEED(16'h7A5C)) u_dit_n (.clk(mclk), .rst_n(rst_n_m),
        .en(bit_valid_out), .dit(adc_dit_n), .ditb(adc_ditb_n));

    // ---- CIC decimators (mclk domain, captured-bit enable) ----
    wire signed [17:0] v_dec, i_dec, in_dec;
    wire cic_valid;
    cic_decimator cic_v (.clk(mclk), .rst_n(rst_n_m),
                         .en(bit_valid_out),
                         .bit_in(v_bit), .sample_out(v_dec),
                         .sample_valid(cic_valid));
    cic_decimator cic_i (.clk(mclk), .rst_n(rst_n_m),
                         .en(bit_valid_out),
                         .bit_in(i_bit), .sample_out(i_dec),
                         .sample_valid());
    cic_decimator cic_n (.clk(mclk), .rst_n(rst_n_m),
                         .en(bit_valid_out),
                         .bit_in(in_bit), .sample_out(in_dec),
                         .sample_valid());

    // ---- droop compensation (mclk domain, unchanged) ----
    wire signed [17:0] v_comp, i_comp, in_comp;
    wire comp_valid, comp_sat;
    droop_comp u_droop (.clk(mclk), .rst_n(rst_n_m),
                        .in_valid(cic_valid),
                        .v_in(v_dec), .i_in(i_dec), .n_in(in_dec),
                        .out_valid(comp_valid),
                        .v_out(v_comp), .i_out(i_comp),
                        .n_out(in_comp), .sat(comp_sat));

    // ---- CDC: mclk -> clk, toggle synchroniser (unchanged) ----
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

    // ---- SoC (candidate copy with analog cfg decode) ----
    soc_full_iface #(.WINDOW(WINDOW), .USE_CIC(0),
                     .BOOT_ENABLE(1)) u_soc (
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
        .cpu_halted(), .cpu_fault(cpu_fault), .cpu_sleeping(),
        .cfg_req(cfg_req), .cfg_we(cfg_we), .cfg_addr(cfg_addr),
        .cfg_wdata(cfg_wdata), .cfg_rdata(cfg_rdata));
endmodule
`default_nettype wire
