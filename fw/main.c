/* Smart meter SoC firmware (milestone 5g: gcc rv32imc bootable).
 * Metrology window ISR flow on cpu_rv32imc machine interrupts:
 * mip[16] = window-done. The first window after reset is discarded
 * (HPF settling, ~3 tau = 2 s) — flagged by M_STATUS_FIRST.
 * Between windows the main loop executes WFI (cpu_sleeping gates the
 * CPU clock domain in soc_full; PPA). Results are mirrored to an SRAM
 * mailbox @0x1000 so simulation (and a future debug UART) can read
 * the DLMS object state without a transport stack. */
#include <stdint.h>
#include <stdbool.h>
#include "meter_regs.h"
#include "dlms_model.h"

/* SRAM mailbox (dmem base 0x1000, word indexed). */
#define MAILBOX      ((volatile uint32_t *)0x1000u)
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
#define MB_MAGIC_VAL 0xC0FFEE01u

static dlms_objects_t g_dlms;
static bool g_first_window_done;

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
}

void metrology_window_isr(void)
{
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
    uint32_t v2      = (uint32_t)meter_rd64(M_V2_SUM_LO);
    uint32_t i2      = (uint32_t)meter_rd64(M_I2_SUM_LO);
    uint32_t period  = REG32(M_PERIOD);
    uint32_t flags   = REG32(M_FLAGS);

    dlms_on_window(&g_dlms, p_cal, q_sum, q_count, v2, i2, period,
                   (flags & M_FLAG_CREEP) != 0u,
                   (flags & M_FLAG_TAMPER) != 0u);
    mailbox_sync(p_cal, q_count);
    /* TODO: relay/prepaid logic, tamper event timestamping via RTC. */
}

int main(void)
{
    dlms_init(&g_dlms);
    REG32(M_GAIN_Q14) = 16384u;          /* 1.0 until factory calibration */
    REG32(M_CREEP_TH_LO) = 0u;           /* creep threshold: disabled */
    REG32(M_CREEP_TH_HI) = 0u;
    REG32(M_TAMPER_TH_LO) = 0u;
    REG32(M_TAMPER_TH_HI) = 0u;
    REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;

    /* machine interrupts: mie.mip[16] (window-done), mstatus.MIE=1 */
    __asm__ volatile("csrs mie, %0" :: "r"(1u << 16));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    for (;;) {
        __asm__ volatile("wfi");         /* sleep until window IRQ */
    }
}
