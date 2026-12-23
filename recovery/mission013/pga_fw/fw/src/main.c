/* Smart meter SoC firmware (milestone 5g: gcc rv32imc bootable).
 * Metrology window ISR flow on cpu_rv32imc machine interrupts:
 * mip[16] = window-done. The first window after reset is discarded
 * (HPF settling, ~3 tau = 2 s) — flagged by M_STATUS_FIRST.
 * Between windows the main loop executes WFI (cpu_sleeping gates the
 * CPU clock domain in soc_full; PPA). Results are mirrored to an SRAM
 * mailbox @0x4000 so simulation (and a future debug UART) can read
 * the DLMS object state without a transport stack. */
#include <stdint.h>
#include <stdbool.h>
#include "meter_regs.h"
#include "rtc_regs.h"
#include "uart_regs.h"
#include "spi_regs.h"
#include "lcd_regs.h"
#include "relay_regs.h"
#include "dlms_model.h"
#include "dlms_hdlc.h"
#include "dlms_profile.h"
#include "profile_flash.h"
#include "spi_flash.h"
#include "sec_store.h"
#include "overlay.h"
#include "overlay_dlms.h"
#include "dlms_get.h"  /* MISSION013 GET ops */
#include "dlms_block.h"  /* CP002-06 block phase ops */

/* SRAM mailbox (dmem base 0x4000, word indexed). */
#define MAILBOX      ((volatile uint32_t *)0x4000u)
#define MB_MAGIC     0u
#define MB_SEQ       1u   /* accepted windows processed */
#define MB_AIMP_LO   2u
#define MB_AIMP_HI   3u
#define MB_RIMP_LO   4u
#define MB_RIMP_HI   5u
#define MB_AEXP_LO   6u
#define MB_AEXP_HI   7u
#define MB_REXP_LO   8u
#define MB_REXP_HI   9u
#define MB_PCAL_LO   10u
#define MB_PCAL_HI   11u
#define MB_QCOUNT    12u
#define MB_TAMPER    13u
#define MB_PACC_LO   14u  /* p_acc_imp remainder (CP003-03) */
#define MB_PACC_HI   15u
#define MB_RTC_ALARM 16u  /* RTC alarm interrupts handled (5q) */
#define MB_UART_COUNT 17u /* UART bytes received (5r) */
#define MB_UART_LAST  18u /* last UART byte received (5r) */
#define MB_RELAY_STAT 19u /* last relay STATUS pendings seen (5u) */
#define MB_RELAY_OPS  20u /* relay actuations (5u) */
#define MB_VRMS_MV    21u /* DLMS 1.0.12.7.0 value (5y) */
#define MB_IRMS_MA    22u /* DLMS 1.0.11.7.0 value (5y) */
#define MB_FREQ_CHZ   23u /* DLMS 1.0.14.7.0 value (5y) */
#define MB_PROFILE_N  24u /* load-profile entries in use (5ad) */
#define MB_PROFILE_CAP 25u /* load-profile total captures (5ad) */
#define MB_PF_COUNT   26u /* profile entries in flash (5ae) */
#define MB_PF_STAT    27u /* profile flash: 1 ready, 2 absent/small, 3 error */
#define MB_SEC_STAT   28u /* security: 0 no flash (legacy public),
                             1 provisioned+ready, 2 unprovisioned
                             (fail closed), 3 store error (fail closed) */
#define MB_SEC_TX_IC  29u /* next server invocation counter (5ak) */
#define MB_SEC_RX_IC  30u /* last accepted client IC, ~0 = none */
#define MB_TRNG_STAT  31u /* TRNG boot reseed: 1 done, 2 health/timeout
                             fail (DRBG on provisioned seed), 0 n/a */
#define MB_MS_STAT   32u /* CP004 meter-state status | cal_valid<<8;
                            0xFF = overlay/flash unavailable */
#define MB_MAGIC_VAL 0xC0FFEE01u

static dlms_objects_t g_dlms;
/* CP004 diagnostic mailbox: ms_status | cal_valid<<8 */
__attribute__((noinline)) static void ms_mailbox(int st)
{
    MAILBOX[MB_MS_STAT] = (uint32_t)(st & 0xFF)
        | ((uint32_t)g_dlms.cal_valid << 8);
}
static dlms_hdlc_t g_hdlc;
static dlms_profile_t g_profile;  /* 5ad: 64x16 B SRAM ring */
static profile_flash_t g_pf;      /* 5ae: SPI flash profile log */
static pf_ops_t g_pf_ops;
static uint32_t g_pf_flushed;     /* captures already written to flash */
static uint64_t g_creep_thresh;   /* CP003-05 restored creep thresh */
static uint32_t g_ms_seq;         /* window_seq at last state save */
static sec_store_t g_sec;         /* 5ak: provisioning + IC store */
static dlms_assoc_cfg_t g_assoc;  /* filled from g_sec at boot */
/* UART RX ring: ISR enqueues, main loop runs the HDLC parser and
 * transmits responses (blocking TX must not run in ISR context). */
#define RX_RING_SIZE 128u
static uint8_t g_rx_ring[RX_RING_SIZE];
static volatile uint8_t g_rx_head, g_rx_tail;
static bool g_first_window_done;
static uint32_t g_rtc_alarms;
static uint32_t g_uart_rx_count;

static void dlms_clock(uint8_t out[12]);

static void mailbox_sync(int64_t p_cal, uint32_t q_count)
{
    MAILBOX[MB_MAGIC]   = MB_MAGIC_VAL;
    MAILBOX[MB_SEQ]     = g_dlms.window_seq;
    MAILBOX[MB_AIMP_LO] = (uint32_t)g_dlms.active_import;
    MAILBOX[MB_AIMP_HI] = (uint32_t)(g_dlms.active_import >> 32);
    MAILBOX[MB_RIMP_LO] = (uint32_t)g_dlms.reactive_import;
    MAILBOX[MB_RIMP_HI] = (uint32_t)(g_dlms.reactive_import >> 32);
    MAILBOX[MB_AEXP_LO] = (uint32_t)g_dlms.active_export;
    MAILBOX[MB_AEXP_HI] = (uint32_t)(g_dlms.active_export >> 32);
    MAILBOX[MB_REXP_LO] = (uint32_t)g_dlms.reactive_export;
    MAILBOX[MB_REXP_HI] = (uint32_t)(g_dlms.reactive_export >> 32);
    MAILBOX[MB_PCAL_LO] = (uint32_t)p_cal;
    MAILBOX[MB_PCAL_HI] = (uint32_t)(p_cal >> 32);
    MAILBOX[MB_QCOUNT]  = q_count;
    MAILBOX[MB_TAMPER]  = g_dlms.tamper_count;
    MAILBOX[MB_PACC_LO] = (uint32_t)g_dlms.p_acc_imp;
    MAILBOX[MB_PACC_HI] = (uint32_t)(g_dlms.p_acc_imp >> 32);
    MAILBOX[MB_VRMS_MV]  = g_dlms.vrms_mv;
    MAILBOX[MB_IRMS_MA]  = g_dlms.irms_ma;
    MAILBOX[MB_FREQ_CHZ] = g_dlms.freq_cHz;
}

void metrology_window_isr(void)
{
    /* RTC alarm (mip[18], 5q) shares this entry: clear + count it;
     * fall through only if a metrology window also pends. */
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    /* UART (mip[20], 5r): drain RX FIFO into the ring for the DLMS
     * HDLC parser in the main loop (5y); clear sticky errors. */
    if (mip & (1u << 20)) {
        uint32_t st = UART32(U_STATUS);
        while (st & U_STAT_RX_READY) {
            uint8_t b = (uint8_t)UART32(U_DATA);
            uint8_t next = (uint8_t)((g_rx_head + 1u) & (RX_RING_SIZE - 1u));
            if (next != g_rx_tail) {          /* drop on overrun */
                g_rx_ring[g_rx_head] = b;
                g_rx_head = next;
            }
            MAILBOX[MB_UART_LAST] = b;
            g_uart_rx_count++;
            st = UART32(U_STATUS);
        }
        if (st & (U_STAT_OVERRUN | U_STAT_PARITY
                  | U_STAT_FRAMING | U_STAT_BREAK))
            UART32(U_STATUS) = st;    /* W1C the sticky bits */
        MAILBOX[MB_UART_COUNT] = g_uart_rx_count;
        if ((mip & ((1u << 16) | (1u << 18) | (1u << 23))) == 0u) return;
    }
    /* Relay (mip[23], 5u): record pendings (done/fault/reject),
     * W1C them; disconnect policy itself is DLMS/prepaid logic. */
    if (mip & (1u << 23)) {
        uint32_t st = RELAY32(Y_STATUS);
        MAILBOX[MB_RELAY_STAT] = st & Y_STAT_PEND_MASK;
        MAILBOX[MB_RELAY_OPS] = RELAY32(Y_OP_COUNT);
        RELAY32(Y_STATUS) = st & Y_STAT_PEND_MASK;
        if ((mip & ((1u << 16) | (1u << 18) | (1u << 20))) == 0u) return;
    }
    if (mip & (1u << 18)) {
        RTC32(R_STATUS) = RTC_STAT_ALARM;   /* W1C */
        g_rtc_alarms++;
        MAILBOX[MB_RTC_ALARM] = g_rtc_alarms;
        if ((mip & (1u << 16)) == 0u) return;
    }

    uint32_t status = REG32(M_STATUS);
    REG32(M_STATUS) = 0; /* clear done (soc_top keeps FLAGS.valid) */

    if (!g_first_window_done) {          /* drop window #1: HPF settling */
        g_first_window_done = true;
        (void)status;
        return;
    }

    /* wait for meter_post_serial result (17 cycles after window_done) */
    while ((REG32(M_FLAGS) & M_FLAG_VALID) == 0u) { /* spin ~17 cycles */ }

    int64_t  p_cal   = (int64_t)meter_rd64(M_P_CAL_LO);
    int64_t  q_sum   = (int64_t)meter_rd64(M_Q_SUM_LO);
    uint32_t q_count = REG32(M_Q_COUNT);
    uint64_t v2      = meter_rd64(M_V2_SUM_LO);  /* 5y: was truncated */
    uint64_t i2      = meter_rd64(M_I2_SUM_LO);  /*     to 32 bits     */
    uint32_t period  = REG32(M_PERIOD);
    uint32_t flags   = REG32(M_FLAGS);

    dlms_on_window(&g_dlms, p_cal, q_sum, q_count, v2, i2, period,
                   (flags & M_FLAG_CREEP) != 0u,
                   (flags & M_FLAG_TAMPER) != 0u);
    /* 5ad: load-profile capture on the aligned 30-min slot. */
    {
        uint8_t dt[12];
        dlms_clock(dt);
        if (dlms_profile_maybe_capture(&g_profile, &g_dlms, dt)) {
            MAILBOX[MB_PROFILE_N] = g_profile.in_use;
            MAILBOX[MB_PROFILE_CAP] = g_profile.captures;
            /* flash append runs in the main loop (erase blocks
             * up to 400 ms; never in this ISR) -- it notices
             * captures > g_pf_flushed after WFI wake. */
        }
    }
    mailbox_sync(p_cal, q_count);
    /* TODO: prepaid disconnect policy via relay_command(),
     * tamper event timestamping via RTC. */
}

/* COSEM date-time (12 B) from the RTC for DLMS clock object
 * 0.0.1.0.0.255. Weekday/deviation/status unspecified (0xFF/0). */
static void dlms_clock(uint8_t out[12])
{
    uint32_t year = 2024u + RTC32(R_YEAR);
    out[0] = (uint8_t)(year >> 8);
    out[1] = (uint8_t)year;
    out[2] = (uint8_t)RTC32(R_MONTH);
    out[3] = (uint8_t)RTC32(R_DAYS);
    out[4] = 0xFFu;                          /* weekday unspecified */
    out[5] = (uint8_t)RTC32(R_HOURS);
    out[6] = (uint8_t)RTC32(R_MINUTES);
    out[7] = (uint8_t)RTC32(R_SECONDS);
    out[8] = (uint8_t)(RTC32(R_SUBSEC) * 100u / 32768u);
    out[9] = 0x80u; out[10] = 0x00u;         /* deviation unspecified */
    out[11] = 0u;                            /* clock status */
}

/* DLMS clock SET target (5be, called from overlay payload with a
 * validated date-time). Fields written largest-first, seconds
 * last, so a tick mid-write can only shift the result by the
 * sub-second phase, never tear the date. Hundredths are not
 * settable in the RTC (subsec is RO); deviation/status ignored. */
static void dlms_clock_set(const uint8_t dt[12])
{
    RTC32(R_YEAR)    = (((uint32_t)dt[0] << 8) | dt[1]) - 2024u;
    RTC32(R_MONTH)   = dt[2];
    RTC32(R_DAYS)    = dt[3];
    RTC32(R_HOURS)   = dt[5];
    RTC32(R_MINUTES) = dt[6];
    RTC32(R_SECONDS) = dt[7];
}

/* Overlay dispatch (5be): load the flash overlay image and run
 * one kind from it. Gated on g_pf_ops.read: the ops vtable is
 * only initialised after main's JEDEC check passes, so without
 * a plausible flash part every kind degrades to its failure
 * path (and no SPI traffic is generated). */
/* Static context: designated-initialiser zeroing of the 36 B
 * struct at three call sites cost more imem than the loader
 * (measured 5be). Callers set only the fields their kind reads;
 * stale fields from a previous kind are never read. */
static overlay_ctx_t g_ovl_ctx;
static int overlay_run(uint32_t slot)
{
    if (!g_pf_ops.read) return -1;
    overlay_entry_t e = overlay_load(&g_pf_ops, slot);
    return e ? e(&g_ovl_ctx) : -1;
}


/* SET-normal hook for dlms_hdlc (association gating already done
 * there). Overlay missing/corrupt answers temporary-failure (2)
 * instead of dropping, so the client knows SET exists but the
 * payload is unavailable -- a provisioning fault, not a protocol
 * error. */
static uint16_t set_hook(void *unused, const uint8_t *apdu, uint16_t alen,
                         uint8_t *resp, uint16_t cap)
{
    (void)unused;
    g_ovl_ctx.kind = OVERLAY_KIND_SET;
    g_ovl_ctx.apdu = apdu; g_ovl_ctx.alen = alen;
    g_ovl_ctx.resp = resp; g_ovl_ctx.cap = cap;
    g_ovl_ctx.clock_set = dlms_clock_set;
    g_ovl_ctx.profile = &g_profile;
    int n = overlay_run(OVERLAY_SLOT_DLMS);
    if (n > 0) return (uint16_t)n;
    if (n == 0) return 0;                 /* payload chose to drop */
    if (cap < 4u || alen < 3u) return 0;
    resp[0] = 0xC5u; resp[1] = 0x01u; resp[2] = apdu[2]; resp[3] = 2u;
    return 4u;
}

/* AARE builder hook for dlms_hdlc (5bf): build_aare runs in
 * the AARE overlay slot; overlay absent returns 0 and the
 * AARQ is dropped (association unavailable, fail-closed). */
static uint16_t aare_hook(void *unused, dlms_hdlc_t *h, uint8_t *resp,
                          int accepted, uint8_t diag,
                          uint8_t context_id, int include_stoc)
{
    (void)unused;
    g_ovl_ctx.kind = OVERLAY_KIND_AARE;
    g_ovl_ctx.hdlc = h; g_ovl_ctx.resp = resp;
    g_ovl_ctx.aare_accepted = accepted;
    g_ovl_ctx.aare_diag = diag;
    g_ovl_ctx.aare_context = context_id;
    g_ovl_ctx.aare_include_stoc = include_stoc;
    int n = overlay_run(OVERLAY_SLOT_AARE);
    return n > 0 ? (uint16_t)n : 0u;
}

/* Block-transfer phase hook for dlms_hdlc (CP002-06): load
 * the phase slot and run it. -1 = overlay unavailable
 * (no flash / image missing or CRC-bad); dlms_hdlc maps that
 * to temporary-failure / transfer abort. Payload results are
 * never -1 (fw/dlms_block.h), so the cases cannot alias. */
static int32_t blk_hook(void *unused, dlms_hdlc_t *h, uint8_t op,
                        const uint8_t *d, uint16_t avail,
                        uint8_t invoke, int32_t arg, int32_t arg2,
                        uint8_t *resp, uint16_t cap,
                        dlms_profile_entry_t *staging)
{
    (void)unused;
    /* CP003-06 size: arithmetic op->kind/slot mapping replaces the
     * switch (verified against dlms_block.h/overlay_dlms.h):
     * op 0..6, kind = op+6 except SCAN_INIT(2)->12, FETCH(3)->8;
     * slot = BLK_PARSE + min(op,4)*0x800 (DATABLOCK/ENCODE share
     * the ENCODE slot, SCAN_INIT/FETCH share the FETCH slot --
     * note op order in dlms_block.h is PARSE,COUNT,SCAN,FETCH,
     * LAST4,DATABLOCK,ENCODE, so slot index is not op for
     * SCAN/FETCH: both map to FETCH slot index 2). */
    if (op > DLMS_BLK_OP_ENCODE) return -1;
    /* Packed nibbles, not tables: imem ROM is not data-readable
     * on this SoC, so const arrays would read back garbage.
     * kind nibbles (op0 first): 6,7,12,8,9,10,11 = 0xBA98C76;
     * slot-index nibbles: 0,1,2,2,3,4,4 = 0x04432210. */
    g_ovl_ctx.kind = (uint8_t)((0x0BA98C76u >> (op * 4u)) & 0xFu);
    uint32_t slot = OVERLAY_SLOT_BLK_PARSE
                  + ((0x04432210u >> (op * 4u)) & 0xFu) * 0x800u;
    g_ovl_ctx.hdlc = h;
    g_ovl_ctx.apdu = d; g_ovl_ctx.alen = avail;
    g_ovl_ctx.resp = resp; g_ovl_ctx.cap = cap;
    g_ovl_ctx.blk_invoke = invoke;
    g_ovl_ctx.blk_arg = arg; g_ovl_ctx.blk_arg2 = arg2;
    g_ovl_ctx.blk_staging = staging;
    return overlay_run(slot);
}


/* GET phase hook for dlms_hdlc (MISSION013): load the GET slot
 * and run it. -1 = overlay unavailable (no flash / image missing
 * or CRC-bad); dlms_hdlc maps that to temporary-failure.
 * Payload results are never -1 (fw/dlms_get.h). */
static int32_t get_hook(void *unused, dlms_hdlc_t *h,
                        const dlms_objects_t *o, uint8_t op,
                        const uint8_t *apdu, uint16_t alen,
                        uint8_t *resp, uint16_t cap, void *state)
{
    (void)unused;
    if (op > DLMS_GET_OP_TRUNC) return -1;
    g_ovl_ctx.kind = (uint8_t)(OVERLAY_KIND_GET_MAIN + op);
    g_ovl_ctx.hdlc = h;
    g_ovl_ctx.objects = o;
    g_ovl_ctx.apdu = apdu; g_ovl_ctx.alen = alen;
    g_ovl_ctx.resp = resp; g_ovl_ctx.cap = cap;
    g_ovl_ctx.get_state = state;
    return overlay_run(op == DLMS_GET_OP_MAIN ? OVERLAY_SLOT_GET_MAIN
                       : op == DLMS_GET_OP_ONE ? OVERLAY_SLOT_GET_ONE
                       : op == DLMS_GET_OP_PROFILE
                           ? OVERLAY_SLOT_GET_PROFILE
                           : OVERLAY_SLOT_GET_TRUNC);
}

/* Service DLMS HDLC bytes queued by the UART ISR. Outlined from
 * main (CP003-06): the 176 B tx buffer then lives in this frame,
 * not main's, so overlay save/load call chains from the main loop
 * do not stack on top of it. */
__attribute__((noinline)) static void service_dlms(void)
{
    while (g_rx_tail != g_rx_head) {
        uint8_t tx[DLMS_MAX_FRAME];
        uint8_t b = g_rx_ring[g_rx_tail];
        g_rx_tail = (uint8_t)((g_rx_tail + 1u) & (RX_RING_SIZE - 1u));
        uint16_t n = dlms_hdlc_feed(&g_hdlc, &g_dlms, b, tx);
        /* 5ak persist-before-reply: an accepted client IC (or
         * a TX ceiling extension) must reach flash before the
         * response leaves, so a power cut cannot resurrect a
         * replayed counter. On failure drop the response. */
        if (n && sec_needs_persist(&g_sec)) {
            /* CP004: sec_persist runs from SEC overlay slot;
             * absent image = persist failure (drop response),
             * same fail-closed semantics as a flash error. */
            g_ovl_ctx.kind = OVERLAY_KIND_SEC_PERSIST;
            if (overlay_run(OVERLAY_SLOT_SEC) != 1) {
                n = 0;
                MAILBOX[MB_SEC_STAT] = 3u;
            }
            MAILBOX[MB_SEC_TX_IC] = g_sec.tx_ic;
            MAILBOX[MB_SEC_RX_IC] = g_sec.rx_ic_last;
        }
        for (uint16_t k = 0; k < n; k++) uart_putc(tx[k]);
    }
}

/* CP004 stack: boot init outlined so its frame (sec_init etc,
 * ~352 B) does not sit under every main-loop call chain.
 * Interrupts are off throughout boot_init, so its deeper
 * chains cannot nest with the IRQ frame. */
__attribute__((noinline)) static void boot_init(void)
{
    dlms_init(&g_dlms);
    g_ovl_ctx.dlms = &g_dlms;   /* CP004: set once, like ops/creep */
    g_ovl_ctx.sec = &g_sec;
    dlms_hdlc_init(&g_hdlc);
    g_hdlc.clock_fn = dlms_clock;
    g_hdlc.set_hook = set_hook;  /* 5be: SET via overlay payload */
    g_hdlc.aare_hook = aare_hook; /* 5bf: AARE via overlay payload */
    g_hdlc.blk_hook = blk_hook;   /* CP002-06: block via overlay */
    g_hdlc.get_hook = get_hook;   /* MISSION013: GET via overlay */
    dlms_profile_init(&g_profile, DLMS_PROFILE_DEFAULT_PERIOD_S);
    g_hdlc.profile = &g_profile;
    g_hdlc.profile_flash = &g_pf;  /* 5af: selective access scans
                                    * flash once pf_init sets ready */
    REG32(M_GAIN_Q14) = 16384u;          /* 1.0 until cal record loads */
    REG32(M_CREEP_TH_LO) = 0u;           /* creep disabled until load */
    REG32(M_CREEP_TH_HI) = 0u;
    REG32(M_TAMPER_TH_LO) = 0u;
    REG32(M_TAMPER_TH_HI) = 0u;
    REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;

    rtc_init();  /* 5q: calendar RTC + alarm (mip[18]) */
    /* 5y: comms-module port 9600 8N1 for DLMS HDLC. The optical
     * port role (uart_init(), 300 baud 7E1, IEC 62056-21) needs the
     * mode-E negotiation to switch this one UART over -- board
     * strap / negotiation is a product decision, see SUCCESS_PLAN. */
    uart_config(9600u, U_CTRL_PAR_NONE);
    spi_init();  /* 5s: load-profile flash CS0, mode 0, 1 MHz, polled */
    /* 5ae: profile flash log @0x040000 (boot slots below it).
     * Gate on a plausible JEDEC ID + >=1 MB capacity before
     * pf_init can format anything; absent flash (simulation)
     * leaves the SRAM ring as the only profile store. */
    {
        uint32_t id = spi_flash_jedec_id(0);
        uint32_t mfr = id >> 16, cap = id & 0xFFu;
        if (mfr != 0u && mfr != 0xFFu && cap >= 0x14u && cap <= 0x20u) {
            spi_flash_ops_init(&g_pf_ops);
            /* 5be: pf_init runs from the BOOT overlay slot (funds
             * the loader in imem). Overlay unavailable degrades
             * exactly like a pf_init transport failure below:
             * MB_PF_STAT=3, SRAM ring only. */
            g_ovl_ctx.kind = OVERLAY_KIND_PF_INIT;
            g_ovl_ctx.pf = &g_pf; g_ovl_ctx.ops = &g_pf_ops;
            if (overlay_run(OVERLAY_SLOT_BOOT) == 1) {
                MAILBOX[MB_PF_STAT] = 1u;
                MAILBOX[MB_PF_COUNT] = pf_count(&g_pf);
            } else {
                MAILBOX[MB_PF_STAT] = 3u;
            }
            /* CP003-05: restore calibration + energy from the
             * meter-state record (STATE_LOAD overlay slot). No valid
             * record / no overlay image = defined uncalibrated
             * defaults already in g_dlms (cal_valid=false, gain
             * 1.0, phase 3100 urad, creep disabled, energy zero),
             * exactly the pre-CP003 behaviour. Interrupts are
             * still off here, so the load cannot tear.
             * g_ovl_ctx.ops (pf_init hook above) and creep_thresh
             * (here) are set once and no other hook overwrites
             * them; the save path relies on that -- keep it true
             * when adding hooks. */
            g_ovl_ctx.kind = OVERLAY_KIND_STATE_LOAD;
            g_ovl_ctx.creep_thresh = &g_creep_thresh;
            {
                int st = overlay_run(OVERLAY_SLOT_STATE_LOAD);
                /* CP004 diagnostic: status + cal_valid, never
                 * a silent rollback (FW-02). */
                ms_mailbox(st);
            }
            REG32(M_GAIN_Q14) = g_dlms.gain_q14;
            REG32(M_CREEP_TH_LO) = (uint32_t)g_creep_thresh;
            REG32(M_CREEP_TH_HI) = (uint32_t)(g_creep_thresh >> 32);
            /* 5ak: DLMS security store @0x0C0000. Provisioned +
             * IC reservation persisted -> association with the
             * provisioned mechanisms. Flash present but no valid
             * provisioning (or store error) -> fail CLOSED: assoc
             * config present with no mechanism offered, so plain
             * GET is gated and AARQ is rejected, instead of the
             * legacy public client. Factory provisioning is
             * fw/pack_sec_image.py; no dummy keys. */
            if (sec_init(&g_sec, &g_pf_ops, SEC_BASE_ADDR)) {
                g_assoc.lls_password =
                    (g_sec.flags & SEC_FLAG_LLS) ? g_sec.lls_password
                                                 : (const uint8_t *)0;
                g_assoc.lls_len = g_sec.lls_len;
                g_assoc.allow_no_auth =
                    (g_sec.flags & SEC_FLAG_NO_AUTH) ? 1u : 0u;
                g_assoc.allow_hls_gmac =
                    (g_sec.flags & SEC_FLAG_HLS) ? 1u : 0u;
                g_assoc.enc_key = g_sec.enc_key;
                g_assoc.auth_key = g_sec.auth_key;
                g_assoc.server_sys_title = g_sec.server_title;
                g_assoc.client_sys_title = g_sec.client_title;
                g_assoc.rng = sec_rng;
                g_assoc.tx_ic = &g_sec.tx_ic;
                g_assoc.rx_ic_last = &g_sec.rx_ic_last;
                g_hdlc.assoc = &g_assoc;
                MAILBOX[MB_SEC_STAT] = 1u;
                /* 5al: reseed the StoC DRBG from the RO TRNG.
                 * Health failure/timeout leaves the provisioned-
                 * seed DRBG running (never block metering on
                 * entropy); MB_TRNG_STAT records which happened. */
                {
                    /* 5be: collect+reseed runs in the overlay
                     * payload (funds the loader in imem). Overlay
                     * unavailable = same fallback as health
                     * failure: DRBG stays on the provisioned
                     * seed, MB_TRNG_STAT=2. */
                    /* CP004: collect+reseed in SEC slot payload */
                    g_ovl_ctx.kind = OVERLAY_KIND_SEC_RESEED;
                    MAILBOX[MB_TRNG_STAT] =
                        overlay_run(OVERLAY_SLOT_SEC) == 1 ? 1u : 2u;
                }
            } else {
                g_hdlc.assoc = &g_assoc;   /* zeroed: fail closed */
                MAILBOX[MB_SEC_STAT] = g_sec.provisioned ? 3u : 2u;
            }
            MAILBOX[MB_SEC_TX_IC] = g_sec.tx_ic;
            MAILBOX[MB_SEC_RX_IC] = g_sec.rx_ic_last;
        } else {
            MAILBOX[MB_PF_STAT] = 2u;
            ms_mailbox(-1);  /* CP004: no flash, state unavailable */
            MAILBOX[MB_SEC_STAT] = 0u;  /* no flash: legacy public
                                           (simulation only) */
        }
        g_pf_flushed = g_profile.captures;
    }
    /* CP004: lcd_init runs in the LCD overlay kind below */
    /* 5be: readout draw runs in the overlay payload (funds the
     * loader in imem); without the overlay image the display
     * stays blank -- metering/DLMS unaffected. Future readout
     * updates reuse this kind. */
    g_ovl_ctx.kind = OVERLAY_KIND_LCD;
    /* lcd_value is 0 from .bss: this is its first use */
    (void)overlay_run(OVERLAY_SLOT_DLMS);
    relay_init(); /* 5u: latching relay, zero-cross, fb check, mip[23] */

    /* machine interrupts: mip[16] window, mip[18] RTC alarm,
     * mip[20] UART, mip[23] relay */
    __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) | (1u << 18)
                                           | (1u << 20) | (1u << 23)));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
}

int main(void)
{
    boot_init();
    for (;;) {
        service_dlms();
        /* 5ae: flush captured profile entries to flash. The
         * SRAM ring holds the newest 64, so entries flushed
         * late are read back from its tail; a flush failure
         * is counted in the mailbox and not retried (the ring
         * still has the entry for DLMS GET). */
        while (g_pf.ready && g_pf_flushed < g_profile.captures) {
            uint32_t lag = g_profile.captures - g_pf_flushed;
            const dlms_profile_entry_t *e =
                dlms_profile_get(&g_profile,
                                 (uint16_t)(g_profile.in_use - lag));
            /* 5bf: pf_append runs from the FLUSH overlay slot
             * (funds block transfer in imem); overlay absent
             * degrades like an append failure (MB_PF_STAT=3,
             * entry stays in the SRAM ring, not retried). */
            g_ovl_ctx.kind = OVERLAY_KIND_PF_APPEND;
            g_ovl_ctx.pf = &g_pf; g_ovl_ctx.entry = e;
            if (e && overlay_run(OVERLAY_SLOT_FLUSH) == 1)
                MAILBOX[MB_PF_COUNT] = pf_count(&g_pf);
            else
                MAILBOX[MB_PF_STAT] = 3u;
            g_pf_flushed++;
        }
        /* CP003-05: persist calibration+energy at most every 60
         * windows (120 s) and only when a whole-unit increment
         * landed since the last save (state_dirty). Wear: 42
         * records/sector, sectors alternate, so an erase at most
         * every 84 min of continuous dirty saves; power-fail
         * energy loss is bounded by 120 s + one torn record
         * (fallback). A hardware power-fail save trigger would
         * cut both -- flagged in CP003 report, not present here.
         * The payload masks interrupts only for the persisted-
         * block copy, so the record cannot tear across a window;
         * scan/program/erase run with interrupts on. */
        /* overlay_run gates on flash presence; absent flash just
         * retries (and re-dirties) each cadence, no SPI traffic */
        if (g_dlms.state_dirty
            && g_dlms.window_seq - g_ms_seq >= 60u) {
            /* CP004 two-phase save: PREPARE (scan/decide, LOAD
             * slot family) then SAVE (write). Either phase
             * refusing leaves state_dirty set for retry and the
             * status visible in the mailbox -- no silent
             * rollback or cal activation (FW-01/FW-02).
             * ctx.ops + ctx.creep_thresh set once at boot;
             * overlay_run gates on ops, so no flash = no deref. */
            g_ovl_ctx.kind = OVERLAY_KIND_STATE_PREPARE;
            int st = overlay_run(OVERLAY_SLOT_STATE_PREPARE);
            if ((st & 7) == 0) {
                g_ovl_ctx.kind = OVERLAY_KIND_STATE_SAVE;
                st = overlay_run(OVERLAY_SLOT_STATE_SAVE);
            }
            if ((st & 7) != 0)
                g_dlms.state_dirty = true;   /* retry next cadence */
            ms_mailbox(st);
            g_ms_seq = g_dlms.window_seq;
        }
        /* Sleep until the next IRQ. MIE off around the check+WFI so
         * a byte arriving in between cannot be slept through: WFI
         * wakes on the pending interrupt, re-enabling MIE traps. */
        __asm__ volatile("csrci mstatus, 8");
        if (g_rx_tail == g_rx_head
            && (!g_pf.ready || g_pf_flushed >= g_profile.captures))
            __asm__ volatile("wfi");
        __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
    }
}
