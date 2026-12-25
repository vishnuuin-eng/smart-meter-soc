// Mission069 candidate soc_full8: 8KB imem (5K resident+3K
// overlay), boot_verify HW MAC assist, overlay fetch gate,
// dmem pure data. Derived from production soc_full.v; see
// ../SUMMARY.md. Production file untouched.
// Full smart-meter SoC top (5d, CPU 5e RV32IM, 5f RV32IMC): RV32IMC CPU
// (cpu_rv32imc: iterative M + machine IRQ/WFI + C expansion front-end) +
// bus bridge + soc_top metrology MMIO + imem ROM + dmem SRAM.
// soc_top irq_window/irq_result feed cpu mip[16]/mip[17]; RTC alarm/sec
// feed mip[18]/mip[19] (5q); UART irq feeds mip[20] (5r); SPI irq
// feeds mip[21] (5s); LCD frame irq feeds mip[22] (5t); relay irq
// feeds mip[23] (5u); AES done feeds mip[24] (5ai); TRNG
// data/fail feeds mip[25] (5al); cpu_sleeping
// (WFI) is exported for SoC-level clock gating (PPA).
//
// Memory map (data):
//   0x0000_4000 .. 0x0000_4FFF  dmem SRAM 4 KB (word addr [11:2];
//     moved 5an: 16 KB imem occupies 0x0000-0x3FFF, no alias)
//   0x4000_0000 .. 0x4000_00FF  metrology MMIO (soc_top, fw/meter_regs.h)
//   0x4000_0100 .. 0x4000_013F  RTC MMIO (rtc, fw/rtc_regs.h, 5q)
//   0x4000_0200 .. 0x4000_023F  UART MMIO (uart, fw/uart_regs.h, 5r)
//   0x4000_0300 .. 0x4000_033F  SPI MMIO (spi, fw/spi_regs.h, 5s)
//   0x4000_0400 .. 0x4000_043F  LCD MMIO (lcd, fw/lcd_regs.h, 5t)
//   0x4000_0500 .. 0x4000_053F  relay MMIO (relay, fw/relay_regs.h, 5u)
//   0x4000_0600 .. 0x4000_063F  AES-128 MMIO (aes128, fw/aes_regs.h, 5ai)
//   0x4000_0700 .. 0x4000_073F  TRNG MMIO (trng, fw/trng_regs.h, 5al)
// Instruction fetch: separate ROM port at pc[13:2] (16 KB, 5an), pc
// starts at 0. Link ROM base accordingly (test program is position
// independent except for the absolute MMIO/SRAM bases it loads).
// Overlay fetch (5bd): pc in 0x4000-0x4FFF fetches from dmem SRAM
// instead of imem, so rarely-used code (DLMS SET/block/event) can
// live in SPI flash and execute from the top 1 KB of dmem
// (0x4C00-0x4FFF, fw/overlay.h) instead of the 16 KB imem, which
// has 11 B spare (5bc). dmem is single-port: the bus owns it during
// S_MEM (bus_req), fetch owns it otherwise; the CPU samples fetch
// data only in S_FETCH/S_FETCH2, where bus_req=0, and fetch_wait
// gives the sync SRAM its address cycle. The imem/dmem select is
// registered one cycle to match sync-SRAM Q timing (harmless with
// the async behavioural models: pc is stable across fetch_wait).
//
// Bridge notes:
// - cpu_rv32i is zero-wait-state here: bus_ready tied 1, dmem async
//   read, soc_top MMIO read is combinational, writes land on the
//   S_MEM posedge. MMIO req is gated by an actual load/store address
//   (bus_be != 0) so fetch/EXEC cycles do not disturb soc_top.
// - MMIO writes are full-word (soc_top ignores byte enables); firmware
//   uses 32-bit accesses only. Sub-word MMIO accesses are a TODO.
// - Interrupts (5e): firmware may poll STATUS.done (legacy path, still
//   works with mie=0) or enable mip[16]/mip[17] + mstatus.MIE and WFI
//   between windows. Handler clears STATUS via MMIO write to 0x04.
//
// Clock gating (PPA): soc_top gates the DSP chain with ctrl_enable.
// cpu_sleeping marks WFI stall; the SoC top can gate the CPU clock
// domain with it (the core keeps a wake path on irq_ext).
`default_nettype none
module soc_full8 #(
    parameter WINDOW  = 12800,
    parameter USE_CIC = 0,
    // 5aa: 1 = hardware SPI boot loader loads imem SRAM before the
    // CPU is released (chip_top / silicon). 0 = imem preloaded
    // (simulation testbenches via $readmemh), CPU runs at reset.
    parameter BOOT_ENABLE = 0
) (
    // Mission069: OTP key placeholder (no OTP block yet)
    input  wire [127:0] otp_key,
    input  wire        otp_key_valid,
    input  wire        clk,
    input  wire        rst_n,
    // decimated-sample inputs (USE_CIC=0)
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    input  wire signed [17:0] in_sample,
    // sigma-delta bitstream inputs (USE_CIC=1)
    input  wire        v_bit,
    input  wire        i_bit,
    input  wire        in_bit,
    // RTC (5q): 32.768 kHz crystal input (tie 0 if internal prescaler used)
    input  wire        rtc_clk,
    // UART (5r): optical-port / comms-module serial pins (idle high)
    input  wire        uart_rxd,
    output wire        uart_txd,
    // SPI (5s): external flash/FRAM for load-profile storage
    output wire        spi_sck,
    output wire        spi_mosi,
    input  wire        spi_miso,
    output wire [3:0]  spi_cs_n,
    // LCD (5t): 4 COM x 32 SEG segment display (bias levels in pad ring)
    output wire [3:0]  lcd_com,
    output wire [31:0] lcd_seg,
    output wire        lcd_pol,
    // Relay (5u): latching load-disconnect relay, zero-cross switched
    input  wire        relay_zc,
    input  wire        relay_fb,
    output wire        relay_coil_set,
    output wire        relay_coil_reset,
    // status
    output wire        irq_window,
    output wire        irq_result,
    output wire        irq_rtc_alarm,
    output wire        irq_rtc_sec,
    output wire        irq_uart,
    output wire        irq_spi,
    output wire        irq_lcd,
    output wire        irq_relay,
    output wire        irq_aes,
    output wire        irq_trng,
    output wire        cpu_halted,
    output wire        cpu_fault,
    output wire        cpu_sleeping
);
    // ---- reset synchroniser (5ac) ----
    // clk-domain flops use synchronous reset (dfsrtp async-reset
    // flops cost +22 um2 each, an SN tie net and Metal2 OBS bars;
    // 5,064 of them were a measured DRT congestion source, 5ab).
    // rst_n asserts asynchronously into this 2-flop synchroniser
    // and deasserts synchronously to clk; every clk-domain block
    // below takes rst_n_s. Exceptions keep async reset: relay
    // (coil outputs must be safe before clk runs) and, in
    // chip_top, the mclk-domain ADC timing/CIC (phi outputs to
    // the analogue modulator). Requirement: rst_n held low until
    // clk is stable and for >= 2 clk cycles.
    reg [1:0] rst_sync;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) rst_sync <= 2'b00;
        else rst_sync <= {rst_sync[0], 1'b1};
    end
    wire rst_n_s = rst_sync[1];

    // ---- CPU ----
    wire [31:0] imem_addr, bus_addr, bus_wdata, bus_rdata;
    wire        bus_we, bus_req;
    wire [3:0]  bus_be;

    wire [31:0] imem_q;
    wire is_assist; wire [31:0] aes_rdata; // fwd decl (M069)
    // Mission069: fetch in overlay window 0x1400-0x1FFF is gated
    // by overlay_valid (registered to match sync SRAM timing);
    // invalid -> illegal instruction 0x00000000 (fail-closed).
    // Fetch >=0x2000 also illegal (no imem aliasing).
    // Mission079: fetch only inside exact verified byte
    // ranges (stale tail beyond resident_len/overlay_len is
    // illegal); guard also closes bank1+cold resident during
    // loads while keeping hot bank0 running.
    wire        fetch_ok_w;
    wire [12:0] resident_len_w, overlay_len_w;
    exec_window_guard u_exec_guard (
        .fetch_addr(imem_addr), .boot_done(boot_done),
        .resident_len(resident_len_w),
        .overlay_valid(overlay_valid),
        .overlay_len(overlay_len_w),
        .load_busy(assist_busy), .fetch_ok(fetch_ok_w));
    reg         fetch_bad_d;
    always @(posedge clk) begin
        if (!rst_n_s) fetch_bad_d <= 1'b0;
        else fetch_bad_d <= !fetch_ok_w;
    end
    wire        boot_wr_en;
    wire [12:2] boot_wr_addr;
    wire [31:0] boot_wr_data;
    wire        boot_done, boot_fail, boot_slot;
    wire        boot_sck, boot_mosi, boot_cs_n;
    wire        overlay_valid, assist_busy;
    wire [12:0] overlay_entry;
    wire        as_aes_req, as_aes_we;
    wire [5:2]  as_aes_addr;
    wire [31:0] as_aes_wdata, assist_rdata;
    // imem bus read (rodata tables in resident/overlay): port
    // muxed to bus during S_MEM load; fetch not sampling then.
    wire is_imem = (bus_addr[31:13] == 19'd0);
    wire [12:2] imem_port_addr = (bus_req && is_imem && !bus_we) ?
                                 bus_addr[12:2] : imem_addr[12:2];
    imem8 u_imem (.clk(clk), .addr(imem_port_addr), .rdata(imem_q),
                     .wr_en(boot_wr_en), .wr_addr(boot_wr_addr),
                     .wr_data(boot_wr_data));
    generate
        if (BOOT_ENABLE) begin : g_boot
            boot_verify u_boot (
                .clk(clk), .rst_n(rst_n_s),
                .spi_sck(boot_sck), .spi_mosi(boot_mosi),
                .spi_miso(spi_miso), .spi_cs_n(boot_cs_n),
                .imem_wr_en(boot_wr_en), .imem_wr_addr(boot_wr_addr),
                .imem_wr_data(boot_wr_data),
                .aes_req(as_aes_req), .aes_we(as_aes_we),
                .aes_addr(as_aes_addr), .aes_wdata(as_aes_wdata),
                .aes_rdata(aes_rdata),
                .otp_key(otp_key), .otp_key_valid(otp_key_valid),
                .bus_req(bus_req && is_assist),
                .bus_we(bus_we && is_assist),
                .bus_addr(bus_addr[5:2]), .bus_wdata(bus_wdata),
                .bus_rdata(assist_rdata),
                .boot_done(boot_done), .boot_fail(boot_fail),
                .boot_slot(boot_slot),
                .overlay_valid(overlay_valid),
                .overlay_entry(overlay_entry),
                .resident_len(resident_len_w),
                .overlay_len(overlay_len_w), .busy(assist_busy),
                // Mission080/081: manifest gate NOT wired
                // into SoC (manifest fetch + readback port
                // arbitration open); REQUIRE_MANIFEST stays
                // 0 = interim MAC only, per owner. When
                // wired, manifest_load_ok/fail MUST come
                // from manifest_loader_glue (ld_done pulse),
                // never ld_valid level (stale verdict).
                .manifest_load_ok(1'b0),
                .manifest_load_fail(1'b0),
                .load_check_req(), .load_kind(),
                .load_slot(), .load_len(),
                .load_entry_off());
        end else begin : g_noboot
            assign boot_wr_en = 1'b0;
            assign boot_wr_addr = 11'd0;
            assign boot_wr_data = 32'd0;
            assign boot_done = 1'b1;
            assign boot_fail = 1'b0;
            assign boot_slot = 1'b0;
            assign boot_sck = 1'b0;
            assign boot_mosi = 1'b0;
            assign boot_cs_n = 1'b1;
            assign overlay_valid = 1'b1;
            assign overlay_entry = 13'h1400;
            assign resident_len_w = 13'h1400; // no-boot TB only
            assign overlay_len_w = 13'h0C00;
            assign assist_busy = 1'b0;
            assign as_aes_req = 1'b0; assign as_aes_we = 1'b0;
            assign as_aes_addr = 4'd0; assign as_aes_wdata = 32'd0;
            assign assist_rdata = 32'd0;
        end
    endgenerate
    // CPU held in reset until a CRC-verified image is in imem (5aa).
    wire cpu_rst_n = rst_n_s & boot_done;

    // ---- address decode ----
    wire is_mmio = (bus_addr[31:28] == 4'h4);
    wire is_rtc  = is_mmio && (bus_addr[10:8] == 3'b001); // 0x4000_0100 (5q)
    wire is_uart = is_mmio && (bus_addr[10:8] == 3'b010); // 0x4000_0200 (5r)
    wire is_spi  = is_mmio && (bus_addr[10:8] == 3'b011); // 0x4000_0300 (5s)
    wire is_lcd  = is_mmio && (bus_addr[10:8] == 3'b100); // 0x4000_0400 (5t)
    wire is_relay = is_mmio && (bus_addr[10:8] == 3'b101); // 0x4000_0500 (5u)
    wire is_aes = is_mmio && (bus_addr[10:8] == 3'b110);   // 0x4000_0600 (5ai)
    wire is_trng = is_mmio && (bus_addr[10:8] == 3'b111);  // 0x4000_0700 (5al)
    wire is_meter = is_mmio && (bus_addr[10:8] == 3'b000) && !bus_addr[11];
    assign is_assist = is_mmio && bus_addr[11]; // 0x4000_0800 (M069)
    wire is_dmem = (bus_addr[31:15] == 17'd0) && bus_addr[14]; // 0x4000-0x4FFF (5an)

    // ---- dmem ----
    wire [31:0] dmem_rdata;
    // Mission069: dmem is pure data (overlay executes from imem
    // window); no fetch arbitration, stack regains 1152 B.
    dmem_ram u_dmem (
        .clk(clk), .addr(bus_addr[11:2]),
        .be(bus_be), .wdata(bus_wdata),
        .we(bus_we && is_dmem), .rdata(dmem_rdata));

    // ---- metrology MMIO (soc_top) ----
    wire [31:0] mmio_rdata;
    soc_top #(.WINDOW(WINDOW), .USE_CIC(USE_CIC)) u_meter (
        .clk(clk), .rst_n(rst_n_s),
        .sample_valid(sample_valid), .v_sample(v_sample),
        .i_sample(i_sample), .in_sample(in_sample),
        .v_bit(v_bit), .i_bit(i_bit), .in_bit(in_bit),
        .bus_req(bus_req && is_meter),
        .bus_we(bus_we && is_meter),
        .bus_addr(bus_addr[7:0]),
        .bus_wdata(bus_wdata),
        .bus_rdata(mmio_rdata),
        .irq_window(irq_window), .irq_result(irq_result),
        .dbg_sample_valid());

    // ---- RTC MMIO (5q, 0x4000_0100) ----
    wire [31:0] rtc_rdata;
    rtc u_rtc (
        .clk(clk), .rst_n(rst_n_s), .rtc_clk(rtc_clk),
        .bus_req(bus_req && is_rtc),
        .bus_we(bus_we && is_rtc),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(rtc_rdata),
        .irq_alarm(irq_rtc_alarm), .irq_sec(irq_rtc_sec));

    // ---- UART MMIO (5r, 0x4000_0200) ----
    wire [31:0] uart_rdata;
    uart u_uart (
        .clk(clk), .rst_n(rst_n_s), .rxd(uart_rxd), .txd(uart_txd),
        .bus_req(bus_req && is_uart),
        .bus_we(bus_we && is_uart),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(uart_rdata),
        .irq(irq_uart));

    // ---- SPI MMIO (5s, 0x4000_0300) ----
    wire [31:0] spi_rdata;
    wire spi_sck_p, spi_mosi_p;
    wire [3:0] spi_cs_n_p;
    spi u_spi (
        .clk(clk), .rst_n(rst_n_s),
        .sck(spi_sck_p), .mosi(spi_mosi_p), .miso(spi_miso),
        .cs_n(spi_cs_n_p),
        .bus_req(bus_req && is_spi && !assist_busy),
        .bus_we(bus_we && is_spi),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(spi_rdata),
        .irq(irq_spi));

    // ---- LCD MMIO (5t, 0x4000_0400) ----
    wire [31:0] lcd_rdata;
    lcd u_lcd (
        .clk(clk), .rst_n(rst_n_s),
        .com_out(lcd_com), .seg_out(lcd_seg), .pol_out(lcd_pol),
        .bus_req(bus_req && is_lcd),
        .bus_we(bus_we && is_lcd),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(lcd_rdata),
        .irq(irq_lcd));

    // ---- relay MMIO (5u, 0x4000_0500) ----
    wire [31:0] relay_rdata;
    relay u_relay (
        .clk(clk), .rst_n(rst_n),   // async reset: coil safety (5ac)
        .zc_in(relay_zc), .relay_fb(relay_fb),
        .coil_set(relay_coil_set), .coil_reset(relay_coil_reset),
        .bus_req(bus_req && is_relay),
        .bus_we(bus_we && is_relay),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(relay_rdata),
        .irq(irq_relay));

    // ---- AES-128 MMIO (5ai, 0x4000_0600) ----
    aes128 u_aes (
        .clk(clk), .rst_n(rst_n_s),
        .bus_req(assist_busy ? as_aes_req : (bus_req && is_aes)),
        .bus_we(assist_busy ? as_aes_we : (bus_we && is_aes)),
        .bus_addr(assist_busy ? as_aes_addr : bus_addr[5:2]),
        .bus_wdata(assist_busy ? as_aes_wdata : bus_wdata),
        .bus_rdata(aes_rdata),
        .irq(irq_aes));

    // ---- TRNG MMIO (5al, 0x4000_0700) ----
    wire [31:0] trng_rdata;
    wire trng_raw, trng_ro_en;
    ro_entropy u_ro (.enable(trng_ro_en), .raw_bit(trng_raw));
    trng u_trng (
        .clk(clk), .rst_n(rst_n_s),
        .raw_bit(trng_raw), .ro_enable(trng_ro_en),
        .bus_req(bus_req && is_trng),
        .bus_we(bus_we && is_trng),
        .bus_addr(bus_addr[5:2]),
        .bus_wdata(bus_wdata),
        .bus_rdata(trng_rdata),
        .irq(irq_trng));

    // Boot loader owns the SPI pins (CS0) until boot_done (5aa).
    assign spi_sck  = assist_busy ? boot_sck  : spi_sck_p;
    assign spi_mosi = assist_busy ? boot_mosi : spi_mosi_p;
    assign spi_cs_n = assist_busy ? {3'b111, boot_cs_n} : spi_cs_n_p;

    assign bus_rdata = is_assist ? assist_rdata :
                       (is_imem && (bus_addr[12:0] < 13'h1400 ||
                                    overlay_valid)) ? imem_q :
                       is_trng ? trng_rdata :
                       is_aes  ? aes_rdata :
                       is_relay ? relay_rdata :
                       is_lcd  ? lcd_rdata :
                       is_spi  ? spi_rdata :
                       is_uart ? uart_rdata :
                       is_rtc  ? rtc_rdata :
                       is_mmio ? mmio_rdata :
                       is_dmem ? dmem_rdata : 32'hDEADBEEF;

    // 5z: synchronous SRAM dmem read takes one wait cycle; MMIO and
    // stores are zero-wait. bus_req stays asserted during the wait --
    // only the dmem read repeats, which has no side effect (peripheral
    // FIFO pops are on MMIO addresses, ready immediately).
    reg dmem_wait;
    // sync-SRAM wait for dmem and imem reads; imem read also
    // stalls while assist writes same bank (port collision).
    // Mission073 (owner): stalling only the clash cycle is NOT
    // enough -- if the clash steals the address-presentation
    // cycle, the macro port took the write address and Q in the
    // following cycle is stale (sync SRAM). imem_reread forces
    // one full re-presentation cycle after the clash ends
    // before bus_ready, so Q is the requested word.
    wire mem_rd = bus_req && !bus_we && (is_dmem || is_imem);
    wire imem_wr_clash = boot_wr_en && (boot_wr_addr[12] == bus_addr[12]);
    wire clash_rd = mem_rd && is_imem && imem_wr_clash;
    reg imem_reread;
    wire bus_ready = !(mem_rd && (!dmem_wait || imem_wr_clash ||
                                   imem_reread));
    always @(posedge clk) begin
        if (!rst_n_s) begin
            dmem_wait <= 1'b0;
            imem_reread <= 1'b0;
        end else begin
            dmem_wait <= mem_rd && !bus_ready;
            // set while clashing, clear after the re-presentation
            // cycle (clash over, reread asserted, ready held 0)
            imem_reread <= clash_rd;
        end
    end

    wire [31:0] imem_rdata = fetch_bad_d ? 32'h00000000 : imem_q;
    wire cpu_fault_i;
    assign cpu_fault = cpu_fault_i | boot_fail;
    cpu_rv32imc u_cpu (
        .clk(clk), .rst_n(cpu_rst_n),
        .imem_addr(imem_addr), .imem_rdata(imem_rdata),
        .bus_addr(bus_addr), .bus_we(bus_we), .bus_req(bus_req),
        .bus_be(bus_be),
        .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .bus_ready(bus_ready),
        .irq_ext({irq_trng, irq_aes, irq_relay, irq_lcd, irq_spi, irq_uart, irq_rtc_sec, irq_rtc_alarm, irq_result, irq_window}),
        .halted(cpu_halted), .fault(cpu_fault_i),
        .sleeping(cpu_sleeping));
endmodule
`default_nettype wire
