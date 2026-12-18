/* LCD SoC test firmware (milestone 5t, tb/tb_soc_lcd.v).
 * 1. lcd_init() then DIV overridden fast (99 -> 800 clk/frame; must exceed
 *    ISR latency or the next frame re-pends before mret and main
 *    starves -- measured at DIV=9, 80 clk/frame) with the
 *    frame IRQ (mip[22]) enabled; main WFI-sleeps for 2 frame IRQs.
 * 2. lcd_show_u32(0, 123456, 6) + decimal point on the last digit,
 *    frame IRQ disabled again (display runs CPU-free, PPA).
 * mailbox[0]=magic, [1]=frame IRQ count, [2..5]=FB0..FB3 readback. */
#include <stdint.h>
#include "lcd_regs.h"

#define MAILBOX      ((volatile uint32_t *)0x2000u)
#define MB_MAGIC     0u
#define MB_IRQ_COUNT 1u
#define MB_FB0       2u
#define MB_MAGIC_VAL 0xC0FFEE05u

static uint32_t g_irq_count;

void metrology_window_isr(void)
{
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    if (mip & (1u << 22)) {
        LCD32(L_STATUS) = L_STAT_FRAME_PEND;   /* W1C */
        g_irq_count++;
        MAILBOX[MB_IRQ_COUNT] = g_irq_count;
    }
}

int main(void)
{
    uint32_t i;

    lcd_init();
    LCD32(L_DIV) = 99u;                        /* fast frame for sim */
    LCD32(L_CTRL) = L_CTRL_EN | L_CTRL_IRQ | L_CTRL_BLINK_SHIFT(5u);
    __asm__ volatile("csrs mie, %0" :: "r"(1u << 22));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    while (g_irq_count < 2u) {
        __asm__ volatile("wfi");
    }

    LCD32(L_CTRL) = L_CTRL_EN | L_CTRL_BLINK_SHIFT(5u);  /* IRQ off
        before drawing, else frames during the draw inflate the count */
    lcd_show_u32(0u, 123456u, 6u);
    lcd_set_segment(2u, 2u * 5u + 1u, 1);      /* dp after last digit */
    for (i = 0; i < 4u; i++)
        MAILBOX[MB_FB0 + i] = LCD32(L_FB(i));
    MAILBOX[MB_MAGIC] = MB_MAGIC_VAL;

    for (;;) {
        __asm__ volatile("wfi");
    }
}
