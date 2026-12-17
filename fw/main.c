/* Smart meter SoC firmware skeleton: metrology window ISR flow.
 * RV32IMC target. The first window after reset is discarded (HPF
 * settling, ~3 tau = 2 s) — flagged by M_STATUS_FIRST. */
#include <stdint.h>
#include <stdbool.h>
#include "meter_regs.h"
#include "dlms_model.h"

static dlms_objects_t g_dlms;
static bool g_first_window_done;

void metrology_window_isr(void)
{
    uint32_t status = REG32(M_STATUS);
    REG32(M_STATUS) = 0; /* clear done */

    if (!g_first_window_done) {          /* drop window #1: HPF settling */
        g_first_window_done = true;
        (void)status;
        return;
    }

    /* wait for meter_post_serial result (17 cycles after window_done);
     * in the real SoC this is the M_FLAG_VALID bit / a second IRQ. */
    while ((REG32(M_FLAGS) & M_FLAG_VALID) == 0u) { /* spin: skeleton */ }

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
    /* TODO: relay/prepaid logic, tamper event timestamping via RTC. */
}

int main(void)
{
    dlms_init(&g_dlms);
    REG32(M_GAIN_Q14) = 16384u;          /* 1.0 until factory calibration */
    REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;
    /* TODO: enable metrology IRQ, RTC, UART/DLMS transport, LCD, WDG. */
    for (;;) {
        /* sleep until IRQ: WFI here on RV32 */
    }
}
