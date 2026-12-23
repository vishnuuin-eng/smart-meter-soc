/* SPI master MMIO register map (rtl/spi.v, milestone 5s).
 * Base 0x4000_0300, IRQ on cpu mip[21].
 * Role: external NOR flash / FRAM holding the 15-min load profile,
 * event/tamper log and DLMS billing data (35-90 days, IS 15959).
 * CS0 = flash/FRAM (default), CS1..3 spare (comms module, tamper
 * sensor). CS is firmware-asserted so a flash transaction
 * (cmd + 24-bit addr + up to 256 B page) holds CS across the burst. */
#ifndef SPI_REGS_H
#define SPI_REGS_H
#include <stdint.h>

#define SPI_BASE          0x40000300u
#define SPI32(off)        (*(volatile uint32_t *)(uintptr_t)(SPI_BASE + (off)))

#define S_CTRL            0x00u  /* see S_CTRL_* below */
#define S_DIV             0x04u  /* SCK = fclk / (2*(DIV+1)), 8-bit */
#define S_STATUS          0x08u  /* RO levels + sticky overruns (W1C 4..5) */
#define S_DATA            0x0Cu  /* write: TX FIFO push; read: RX FIFO pop */

#define S_CTRL_EN         (1u << 0)
#define S_CTRL_CPOL       (1u << 1)
#define S_CTRL_CPHA       (1u << 2)
#define S_CTRL_LSB_FIRST  (1u << 3)
#define S_CTRL_LOOPBACK   (1u << 4)
#define S_CTRL_RX_IRQ     (1u << 5)
#define S_CTRL_TX_IRQ     (1u << 6)
#define S_CTRL_ERR_IRQ    (1u << 7)
#define S_CTRL_CS_SEL(n)  (((uint32_t)(n) & 3u) << 8)
#define S_CTRL_CS_ASSERT  (1u << 10)
#define S_CTRL_MODE(m)    (((uint32_t)(m) & 3u) << 1) /* mode = CPOL:CPHA */

#define S_STAT_RX_READY   (1u << 0)   /* RX FIFO not empty */
#define S_STAT_TX_FULL    (1u << 1)
#define S_STAT_BUSY       (1u << 2)   /* byte in flight */
#define S_STAT_TX_EMPTY   (1u << 3)
#define S_STAT_RX_OVERRUN (1u << 4)   /* sticky, W1C */
#define S_STAT_TX_OVERRUN (1u << 5)   /* sticky, W1C */
#define S_STAT_RX_LEVEL(s) (((s) >> 8) & 0xFu)
#define S_STAT_TX_LEVEL(s) (((s) >> 12) & 0xFu)

#ifndef SPI_SYSCLK_HZ
#define SPI_SYSCLK_HZ 10000000u       /* simulation clock; board override */
#endif

/* DIV for a target SCK at or below sck_hz (DIV=0 -> fclk/2 max). */
static inline uint32_t spi_div_for(uint32_t sck_hz)
{
    uint32_t d = (SPI_SYSCLK_HZ + 2u * sck_hz - 1u) / (2u * sck_hz);
    if (d == 0u) d = 1u;
    if (d > 256u) d = 256u;
    return d - 1u;
}

/* Configure mode/divider with the engine stopped, CS deasserted.
 * Flash/FRAM default: mode 0, MSB first. Transfers are polled
 * (spi_xfer); enable S_CTRL_RX_IRQ + mie[21] for interrupt bursts. */
static inline void spi_config(uint32_t sck_hz, uint32_t ctrl_fmt)
{
    SPI32(S_CTRL) = 0;                        /* stop while reconfiguring */
    SPI32(S_DIV) = spi_div_for(sck_hz);
    SPI32(S_STATUS) = S_STAT_RX_OVERRUN | S_STAT_TX_OVERRUN;
    SPI32(S_CTRL) = S_CTRL_EN | S_CTRL_ERR_IRQ | ctrl_fmt;
}

/* Load-profile flash default: mode 0 at 1 MHz (conservative for FRAM
 * and long board traces; raise once the board is characterised). */
static inline void spi_init(void)
{
    spi_config(1000000u, S_CTRL_MODE(0));
}

/* Assert/deassert a chip select, preserving the rest of CTRL. */
static inline void spi_cs(uint32_t sel, int assert_cs)
{
    uint32_t c = SPI32(S_CTRL) & ~(S_CTRL_CS_SEL(3u) | S_CTRL_CS_ASSERT);
    if (assert_cs) c |= S_CTRL_CS_SEL(sel) | S_CTRL_CS_ASSERT;
    SPI32(S_CTRL) = c;
}

/* Full-duplex single byte (polled). Caller holds CS via spi_cs(). */
static inline uint8_t spi_xfer(uint8_t tx)
{
    while (SPI32(S_STATUS) & S_STAT_TX_FULL) { }
    SPI32(S_DATA) = tx;
    while ((SPI32(S_STATUS) & S_STAT_RX_READY) == 0u) { }
    return (uint8_t)SPI32(S_DATA);
}

/* Burst write (TX FIFO pipelined, RX bytes discarded). For flash page
 * program: spi_cs(0,1); spi_write(cmd_addr,4); spi_write(page,256);
 * spi_cs(0,0). RX FIFO is drained as we go so it cannot overrun. */
static inline void spi_write(const uint8_t *buf, uint32_t len)
{
    uint32_t sent = 0, drained = 0;
    while (drained < len) {
        uint32_t st = SPI32(S_STATUS);
        if (sent < len && (st & S_STAT_TX_FULL) == 0u)
            SPI32(S_DATA) = buf[sent++];
        if (st & S_STAT_RX_READY) {
            (void)SPI32(S_DATA);
            drained++;
        }
    }
}

/* Burst read: clocks out 0xFF dummies, stores received bytes. */
static inline void spi_read(uint8_t *buf, uint32_t len)
{
    uint32_t sent = 0, got = 0;
    while (got < len) {
        uint32_t st = SPI32(S_STATUS);
        if (sent < len && (st & S_STAT_TX_FULL) == 0u) {
            SPI32(S_DATA) = 0xFFu;
            sent++;
        }
        if (st & S_STAT_RX_READY)
            buf[got++] = (uint8_t)SPI32(S_DATA);
    }
}

/* NOR flash JEDEC ID (cmd 0x9F): returns mfr<<16 | type<<8 | capacity.
 * Boot-time presence check for the load-profile store. */
static inline uint32_t spi_flash_jedec_id(uint32_t cs)
{
    uint8_t id[3];
    spi_cs(cs, 1);
    (void)spi_xfer(0x9Fu);
    spi_read(id, 3u);
    spi_cs(cs, 0);
    return ((uint32_t)id[0] << 16) | ((uint32_t)id[1] << 8) | id[2];
}

#endif /* SPI_REGS_H */
