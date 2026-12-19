/* SPI NOR flash driver on the 5s SPI master, CS0 (milestone 5ae).
 * Standard Winbond-style command set: READ 0x03, PAGE PROGRAM
 * 0x02 (256 B pages), SECTOR ERASE 0x20 (4 KB), WRITE ENABLE
 * 0x06, READ STATUS 0x05 (WIP bit 0). Polled: a sector erase
 * blocks 45-400 ms, so callers run this from the main loop only.
 * Exposes the pf_ops_t vtable profile_flash.c consumes. */
#ifndef SPI_FLASH_H
#define SPI_FLASH_H
#include "profile_flash.h"

/* Fill ops with the CS0 driver (runtime-filled, not a const
 * table: ROM is not data-readable on this Harvard core, 5t). */
void spi_flash_ops_init(pf_ops_t *ops);

#endif /* SPI_FLASH_H */
