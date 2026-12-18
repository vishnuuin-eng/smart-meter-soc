/* UART SoC test firmware (milestone 5r, tb/tb_soc_uart.v).
 * Configures the UART 8N1 at simulation baud (BAUD_INC=16384 ->
 * 64 sysclk cycles/bit at 10 MHz), RX IRQ on mip[20], WFI sleeps.
 * ISR echoes each received byte back XOR 0x20 (case-flip) and mirrors
 * count/last byte to the SRAM mailbox @0x2000. */
#include <stdint.h>
#include "uart_regs.h"

#define MAILBOX      ((volatile uint32_t *)0x2000u)
#define MB_MAGIC     0u
#define MB_COUNT     1u
#define MB_LAST      2u
#define MB_MAGIC_VAL 0xC0FFEE03u

static uint32_t g_count;

void metrology_window_isr(void)
{
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    if (mip & (1u << 20)) {
        while (UART32(U_STATUS) & U_STAT_RX_READY) {
            uint32_t b = UART32(U_DATA);
            g_count++;
            MAILBOX[MB_MAGIC] = MB_MAGIC_VAL;
            MAILBOX[MB_COUNT] = g_count;
            MAILBOX[MB_LAST]  = b;
            uart_putc((uint8_t)(b ^ 0x20u));   /* echo case-flipped */
        }
    }
}

int main(void)
{
    UART32(U_CTRL) = 0;
    UART32(U_BAUD_INC) = 16384u;      /* sim baud: 64 cycles/bit */
    UART32(U_STATUS) = U_STAT_OVERRUN | U_STAT_PARITY
                     | U_STAT_FRAMING | U_STAT_BREAK;
    UART32(U_CTRL) = U_CTRL_EN | U_CTRL_RX_IRQ | U_CTRL_ERR_IRQ;  /* 8N1 */

    __asm__ volatile("csrs mie, %0" :: "r"(1u << 20));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));

    for (;;) {
        __asm__ volatile("wfi");
    }
}
