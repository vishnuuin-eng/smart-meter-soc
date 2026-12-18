/* SPI SoC test firmware (milestone 5s, tb/tb_soc_spi.v).
 * Against the TB flash-slave model on CS0 (mode 0, DIV=0 -> 5 MHz SCK
 * at the 10 MHz sim clock):
 *  1. JEDEC ID read (cmd 0x9F)            -> mailbox[1]
 *  2. page-program style burst write: cmd 0x02 + addr 0x001000 +
 *     16 pattern bytes 0xA0..0xAF (spi_write, CS held throughout)
 *  3. burst read: cmd 0x03 + addr, 16 bytes via spi_read
 *     -> mailbox[2] = first byte, mailbox[3] = sum, mailbox[4] = last
 *  4. loopback byte 0x5A with RX IRQ on mip[21]: main WFI-sleeps,
 *     ISR drains it -> mailbox[5] = byte, mailbox[6] = IRQ count.
 * mailbox[0] = magic when done, mailbox[7] = sticky overrun bits. */
#include <stdint.h>
#include "spi_regs.h"

#define MAILBOX      ((volatile uint32_t *)0x1000u)
#define MB_MAGIC     0u
#define MB_JEDEC     1u
#define MB_RD_FIRST  2u
#define MB_RD_SUM    3u
#define MB_RD_LAST   4u
#define MB_IRQ_BYTE  5u
#define MB_IRQ_COUNT 6u
#define MB_OVERRUN   7u
#define MB_MAGIC_VAL 0xC0FFEE04u

static uint32_t g_irq_count;

void metrology_window_isr(void)
{
    uint32_t mip;
    __asm__ volatile("csrr %0, mip" : "=r"(mip));
    if (mip & (1u << 21)) {
        while (SPI32(S_STATUS) & S_STAT_RX_READY) {
            MAILBOX[MB_IRQ_BYTE] = SPI32(S_DATA);
            g_irq_count++;
            MAILBOX[MB_IRQ_COUNT] = g_irq_count;
        }
    }
}

int main(void)
{
    uint8_t page[16];
    uint8_t back[16];
    uint32_t i, sum = 0;

    spi_config(5000000u, S_CTRL_MODE(0));     /* DIV=0 at 10 MHz */

    /* 1. JEDEC ID */
    MAILBOX[MB_JEDEC] = spi_flash_jedec_id(0u);

    /* 2. burst write (page program shape) */
    for (i = 0; i < 16u; i++) page[i] = (uint8_t)(0xA0u + i);
    {
        const uint8_t cmd[4] = { 0x02u, 0x00u, 0x10u, 0x00u };
        spi_cs(0u, 1);
        spi_write(cmd, 4u);
        spi_write(page, 16u);
        spi_cs(0u, 0);
    }

    /* 3. burst read */
    {
        const uint8_t cmd[4] = { 0x03u, 0x00u, 0x10u, 0x00u };
        spi_cs(0u, 1);
        spi_write(cmd, 4u);
        spi_read(back, 16u);
        spi_cs(0u, 0);
    }
    for (i = 0; i < 16u; i++) sum += back[i];
    MAILBOX[MB_RD_FIRST] = back[0];
    MAILBOX[MB_RD_SUM]   = sum;
    MAILBOX[MB_RD_LAST]  = back[15];
    MAILBOX[MB_OVERRUN]  = SPI32(S_STATUS)
                         & (S_STAT_RX_OVERRUN | S_STAT_TX_OVERRUN);

    /* 4. loopback + RX IRQ (mip[21]) + WFI */
    SPI32(S_CTRL) = S_CTRL_EN | S_CTRL_LOOPBACK | S_CTRL_RX_IRQ
                  | S_CTRL_CS_SEL(0u) | S_CTRL_CS_ASSERT;
    __asm__ volatile("csrs mie, %0" :: "r"(1u << 21));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
    SPI32(S_DATA) = 0x5Au;
    while (g_irq_count == 0u) {
        __asm__ volatile("wfi");
    }
    SPI32(S_CTRL) = 0;
    MAILBOX[MB_MAGIC] = MB_MAGIC_VAL;

    for (;;) {
        __asm__ volatile("wfi");
    }
}
