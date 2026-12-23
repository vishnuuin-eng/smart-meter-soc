/* RTC MMIO register map (rtl/rtc.v, milestone 5q).
 * Base 0x4000_0100. YEAR is years since 2024 (2 = 2026). */
#ifndef RTC_REGS_H
#define RTC_REGS_H
#include <stdint.h>

#define RTC_BASE          0x40000100u
#define RTC32(off)        (*(volatile uint32_t *)(uintptr_t)(RTC_BASE + (off)))

#define R_CTRL            0x00u   /* bit0 en, bit1 ext_clk, bit2 alarm_en, bit3 sec_irq_en */
#define R_PRESCALE        0x04u   /* sysclk cycles per 32.768k tick - 1 (internal mode) */
#define R_SECONDS         0x08u
#define R_MINUTES         0x0Cu
#define R_HOURS           0x10u
#define R_DAYS            0x14u
#define R_MONTH           0x18u
#define R_YEAR            0x1Cu   /* years since 2024 */
#define R_SUBSEC          0x20u   /* RO: 0..32767 ticks within the second */
#define R_ALARM_SEC       0x24u
#define R_ALARM_MIN       0x28u
#define R_ALARM_HOUR      0x2Cu
#define R_STATUS          0x30u   /* bit0 alarm_pend, bit1 sec_pend (write-1-to-clear) */
#define R_TRIM            0x34u   /* signed: extra ticks/s, 1 step = 30.5 ppm */

#define RTC_CTRL_EN        (1u << 0)
#define RTC_CTRL_EXT       (1u << 1)
#define RTC_CTRL_ALARM_EN  (1u << 2)
#define RTC_CTRL_SEC_IRQ   (1u << 3)
#define RTC_STAT_ALARM     (1u << 0)
#define RTC_STAT_SEC       (1u << 1)

/* Sysclk assumed by rtc_init's prescaler. The 5g/5q simulation clock is
 * 10 MHz (#5 toggle); override for the real board clock. */
#ifndef RTC_SYSCLK_HZ
#define RTC_SYSCLK_HZ 10000000u
#endif

static inline void rtc_init(void)
{
    /* internal prescaler mode: tick = sysclk / 32768 */
    RTC32(R_PRESCALE) = (RTC_SYSCLK_HZ / 32768u) - 1u;
    /* default epoch 2026-01-01 00:00:00 (DLMS clock object default) */
    RTC32(R_YEAR)    = 2u;
    RTC32(R_MONTH)   = 1u;
    RTC32(R_DAYS)    = 1u;
    RTC32(R_HOURS)   = 0u;
    RTC32(R_MINUTES) = 0u;
    RTC32(R_SECONDS) = 0u;
    /* alarm 60 s after epoch as a self-test wake source */
    RTC32(R_ALARM_HOUR) = 0u;
    RTC32(R_ALARM_MIN)  = 1u;
    RTC32(R_ALARM_SEC)  = 0u;
    RTC32(R_STATUS) = RTC_STAT_ALARM | RTC_STAT_SEC;  /* clear pendings */
    RTC32(R_CTRL)   = RTC_CTRL_EN | RTC_CTRL_ALARM_EN;
}

#endif /* RTC_REGS_H */
