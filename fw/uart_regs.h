/* UART MMIO register map (rtl/uart.v, milestone 5r).
 * Base 0x4000_0200, IRQ on cpu mip[20].
 * One UART, two meter roles by configuration:
 *  - optical port (IEC 62056-21 mode C): 300 baud 7E1 wake-up, then
 *    baud negotiated up (2400/4800/9600) still 7E1;
 *  - comms module (RF/PLC/cellular): 8N1, 9600..115200, DLMS HDLC. */
#ifndef UART_REGS_H
#define UART_REGS_H
#include <stdint.h>

#define UART_BASE         0x40000200u
#define UART32(off)       (*(volatile uint32_t *)(uintptr_t)(UART_BASE + (off)))

#define U_CTRL            0x00u  /* see U_CTRL_* below */
#define U_BAUD_INC        0x04u  /* fractional-N: round(16*baud*65536/fclk) */
#define U_STATUS          0x08u  /* RO levels + sticky errors (W1C bits 3..6) */
#define U_DATA            0x0Cu  /* write: TX FIFO push; read: RX FIFO pop */

#define U_CTRL_EN         (1u << 0)
#define U_CTRL_RX_IRQ     (1u << 1)
#define U_CTRL_TX_IRQ     (1u << 2)
#define U_CTRL_ERR_IRQ    (1u << 3)
#define U_CTRL_LOOPBACK   (1u << 4)
#define U_CTRL_PAR_NONE   (0u << 5)
#define U_CTRL_PAR_EVEN   (1u << 5)
#define U_CTRL_PAR_ODD    (2u << 5)
#define U_CTRL_DATA7      (1u << 7)
#define U_CTRL_STOP2      (1u << 8)

#define U_STAT_RX_READY   (1u << 0)   /* RX FIFO not empty */
#define U_STAT_TX_SPACE   (1u << 1)   /* TX FIFO not full */
#define U_STAT_TX_IDLE    (1u << 2)   /* TX FIFO empty and shifter idle */
#define U_STAT_OVERRUN    (1u << 3)   /* sticky, W1C */
#define U_STAT_PARITY     (1u << 4)   /* sticky, W1C */
#define U_STAT_FRAMING    (1u << 5)   /* sticky, W1C */
#define U_STAT_BREAK      (1u << 6)   /* sticky, W1C */
#define U_STAT_RX_LEVEL(s) (((s) >> 8) & 0xFu)
#define U_STAT_TX_LEVEL(s) (((s) >> 12) & 0xFu)

#ifndef UART_SYSCLK_HZ
#define UART_SYSCLK_HZ 10000000u      /* simulation clock; board override */
#endif

/* Exact-average baud at any sysclk (64-bit math, runs once at init). */
static inline uint32_t uart_baud_inc(uint32_t baud)
{
    return (uint32_t)(((uint64_t)baud * 16u * 65536u
                       + UART_SYSCLK_HZ / 2u) / UART_SYSCLK_HZ);
}

static inline void uart_config(uint32_t baud, uint32_t ctrl_fmt)
{
    UART32(U_CTRL) = 0;                       /* stop while reconfiguring */
    UART32(U_BAUD_INC) = uart_baud_inc(baud);
    UART32(U_STATUS) = U_STAT_OVERRUN | U_STAT_PARITY
                     | U_STAT_FRAMING | U_STAT_BREAK;   /* clear stickies */
    UART32(U_CTRL) = U_CTRL_EN | U_CTRL_RX_IRQ | U_CTRL_ERR_IRQ | ctrl_fmt;
}

/* Optical port default: IEC 62056-21 wake-up format 300 baud 7E1. */
static inline void uart_init(void)
{
    uart_config(300u, U_CTRL_DATA7 | U_CTRL_PAR_EVEN);
}

static inline void uart_putc(uint8_t c)
{
    while ((UART32(U_STATUS) & U_STAT_TX_SPACE) == 0u) { }
    UART32(U_DATA) = c;
}

#endif /* UART_REGS_H */
