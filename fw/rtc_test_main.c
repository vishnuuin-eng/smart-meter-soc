/* RTC SoC test firmware (milestone 5q, tb/tb_soc_rtc.v).
 * Sets the calendar to 2026-02-28 23:59:58 (2026 non-leap), prescaler=0
 * (one tick per sysclk in sim), alarm at 00:00:01. On the mip[18] alarm
 * interrupt the ISR snapshots the RTC registers into the SRAM mailbox
 * @0x1000; the TB then checks the date rolled to Mar 1 and the alarm
 * fired exactly at 00:00:01. */
#include <stdint.h>
#include "rtc_regs.h"

#define MAILBOX      ((volatile uint32_t *)0x1000u)
#define MB_MAGIC     0u
#define MB_COUNT     1u
#define MB_SEC       2u
#define MB_MIN       3u
#define MB_HOUR      4u
#define MB_DAY       5u
#define MB_MONTH     6u
#define MB_YEAR      7u
#define MB_SUBSEC    8u
#define MB_MAGIC_VAL 0xC0FFEE02u

static uint32_t g_count;

void metrology_window_isr(void)
{
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    if (mip & (1u << 18)) {
        RTC32(R_STATUS) = RTC_STAT_ALARM;
        g_count++;
        MAILBOX[MB_MAGIC]  = MB_MAGIC_VAL;
        MAILBOX[MB_COUNT]  = g_count;
        MAILBOX[MB_SEC]    = RTC32(R_SECONDS);
        MAILBOX[MB_MIN]    = RTC32(R_MINUTES);
        MAILBOX[MB_HOUR]   = RTC32(R_HOURS);
        MAILBOX[MB_DAY]    = RTC32(R_DAYS);
        MAILBOX[MB_MONTH]  = RTC32(R_MONTH);
        MAILBOX[MB_YEAR]   = RTC32(R_YEAR);
        MAILBOX[MB_SUBSEC] = RTC32(R_SUBSEC);
    }
}

int main(void)
{
    RTC32(R_PRESCALE)  = 0u;          /* sim speed: tick every clk */
    RTC32(R_YEAR)      = 2u;          /* 2026 */
    RTC32(R_MONTH)     = 2u;
    RTC32(R_DAYS)      = 28u;
    RTC32(R_HOURS)     = 23u;
    RTC32(R_MINUTES)   = 59u;
    RTC32(R_SECONDS)   = 58u;
    RTC32(R_ALARM_HOUR) = 0u;
    RTC32(R_ALARM_MIN)  = 0u;
    RTC32(R_ALARM_SEC)  = 1u;
    RTC32(R_STATUS) = RTC_STAT_ALARM | RTC_STAT_SEC;
    RTC32(R_CTRL)   = RTC_CTRL_EN | RTC_CTRL_ALARM_EN;

    __asm__ volatile("csrs mie, %0" :: "r"(1u << 18));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    for (;;) {
        __asm__ volatile("wfi");
    }
}
