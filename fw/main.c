/* Smart meter SoC firmware (milestone 5g: gcc rv32imc bootable).
 * Metrology window ISR flow on cpu_rv32imc machine interrupts:
 * mip[16] = window-done. The first window after reset is discarded
 * (HPF settling, ~3 tau = 2 s) — flagged by M_STATUS_FIRST.
 * Between windows the main loop executes WFI (cpu_sleeping gates the
 * CPU clock domain in soc_full; PPA). Results are mirrored to an SRAM
 * mailbox @0x2000 so simulation (and a future debug UART) can read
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

/* SRAM mailbox (dmem base 0x2000, word indexed). */
#define MAILBOX      ((volatile uint32_t *)0x2000u)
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
#define MB_PACC_LO   14u  /* dlms p_acc_imp (1e-2 kWh * 2^56) */
#define MB_PACC_HI   15u
#define MB_RTC_ALARM 16u  /* RTC alarm interrupts handled (5q) */
#define MB_UART_COUNT 17u /* UART bytes received (5r) */
#define MB_UART_LAST  18u /* last UART byte received (5r) */
#define MB_RELAY_STAT 19u /* last relay STATUS pendings seen (5u) */
#define MB_RELAY_OPS  20u /* relay actuations (5u) */
#define MB_VRMS_MV    21u /* DLMS 1.0.12.7.0 value (5y) */
#define MB_IRMS_MA    22u /* DLMS 1.0.11.7.0 value (5y) */
#define MB_FREQ_CHZ   23u /* DLMS 1.0.14.7.0 value (5y) */
#define MB_MAGIC_VAL 0xC0FFEE01u

static dlms_objects_t g_dlms;
static dlms_hdlc_t g_hdlc;
/* UART RX ring: ISR enqueues, main loop runs the HDLC parser and
 * transmits responses (blocking TX must not run in ISR context). */
#define RX_RING_SIZE 128u
static uint8_t g_rx_ring[RX_RING_SIZE];
static volatile uint8_t g_rx_head, g_rx_tail;
static bool g_first_window_done;
static uint32_t g_rtc_alarms;
static uint32_t g_uart_rx_count;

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

int main(void)
{
    dlms_init(&g_dlms);
    dlms_hdlc_init(&g_hdlc);
    g_hdlc.clock_fn = dlms_clock;
    REG32(M_GAIN_Q14) = 16384u;          /* 1.0 until factory calibration */
    REG32(M_CREEP_TH_LO) = 0u;           /* creep threshold: disabled */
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
    lcd_init();  /* 5t: 64 Hz segment display, no frame IRQ (PPA) */
    lcd_show_u32(0u, 0u, 8u);  /* 8-digit kWh readout, starts at 0 */
    relay_init(); /* 5u: latching relay, zero-cross, fb check, mip[23] */

    /* machine interrupts: mip[16] window, mip[18] RTC alarm,
     * mip[20] UART, mip[23] relay */
    __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) | (1u << 18)
                                           | (1u << 20) | (1u << 23)));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    for (;;) {
        /* Service DLMS HDLC bytes queued by the UART ISR. */
        while (g_rx_tail != g_rx_head) {
            uint8_t tx[DLMS_MAX_FRAME];
            uint8_t b = g_rx_ring[g_rx_tail];
            g_rx_tail = (uint8_t)((g_rx_tail + 1u) & (RX_RING_SIZE - 1u));
            uint16_t n = dlms_hdlc_feed(&g_hdlc, &g_dlms, b, tx);
            for (uint16_t k = 0; k < n; k++) uart_putc(tx[k]);
        }
        /* Sleep until the next IRQ. MIE off around the check+WFI so
         * a byte arriving in between cannot be slept through: WFI
         * wakes on the pending interrupt, re-enabling MIE traps. */
        __asm__ volatile("csrci mstatus, 8");
        if (g_rx_tail == g_rx_head)
            __asm__ volatile("wfi");
        __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
    }
}
