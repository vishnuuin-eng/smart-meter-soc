/* SPI NOR driver (5ae): see spi_flash.h. */
#include "spi_flash.h"
#include "spi_regs.h"

#define CMD_WREN 0x06u
#define CMD_PP   0x02u
#define CMD_READ 0x03u
#define CMD_SE   0x20u
#define CMD_RDSR 0x05u
/* WIP poll budget: each poll is 2 bytes at 1 MHz = 16 us, so
 * 100k polls ~ 1.6 s, above the 400 ms max sector erase. */
#define WIP_POLLS 100000u

static void cmd_addr(uint8_t cmd, uint32_t addr)
{
    (void)spi_xfer(cmd);
    (void)spi_xfer((uint8_t)(addr >> 16));
    (void)spi_xfer((uint8_t)(addr >> 8));
    (void)spi_xfer((uint8_t)addr);
}
static bool wait_ready(void)
{
    for (uint32_t i = 0; i < WIP_POLLS; i++) {
        spi_cs(0, 1);
        (void)spi_xfer(CMD_RDSR);
        uint8_t sr = spi_xfer(0xFFu);
        spi_cs(0, 0);
        if ((sr & 1u) == 0u) return true;
    }
    return false;
}
static void write_enable(void)
{
    spi_cs(0, 1); (void)spi_xfer(CMD_WREN); spi_cs(0, 0);
}

static bool flash_read(void *ctx, uint32_t addr, uint8_t *buf, uint32_t len)
{
    (void)ctx;
    spi_cs(0, 1);
    cmd_addr(CMD_READ, addr);
    spi_read(buf, len);
    spi_cs(0, 0);
    return true;
}
static bool flash_program(void *ctx, uint32_t addr,
                          const uint8_t *buf, uint32_t len)
{
    (void)ctx;
    while (len) {                        /* split at 256 B page edges */
        uint32_t chunk = 256u - (addr & 0xFFu);
        if (chunk > len) chunk = len;
        write_enable();
        spi_cs(0, 1);
        cmd_addr(CMD_PP, addr);
        spi_write(buf, chunk);
        spi_cs(0, 0);
        if (!wait_ready()) return false;
        addr += chunk; buf += chunk; len -= chunk;
    }
    return true;
}
static bool flash_erase(void *ctx, uint32_t addr)
{
    (void)ctx;
    write_enable();
    spi_cs(0, 1);
    cmd_addr(CMD_SE, addr);
    spi_cs(0, 0);
    return wait_ready();
}

void spi_flash_ops_init(pf_ops_t *ops)
{
    ops->read = flash_read;
    ops->program = flash_program;
    ops->erase_sector = flash_erase;
    ops->ctx = 0;
}
