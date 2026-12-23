/* Load-profile SPI NOR flash store (milestone 5ae).
 *
 * Flash partition decision (same CS0 NOR as the 5aa boot loader):
 *   0x000000  boot slot A (128 KB reserved, image <= 16 KB)
 *   0x020000  boot slot B (128 KB reserved)
 *   0x040000  load profile, 128 x 4 KB sectors = 512 KB
 *             (ends 0x0C0000, so a >= 1 MB part, JEDEC cap >= 0x14)
 *   0x0C0000  DLMS security store, 4 x 4 KB sectors (5ak,
 *             fw/sec_store.h; ends 0x0C4000)
 * Meter-state sectors 0x0CA000-0x0CC000 (CP003-05); SEC overlay
 * 0x0CC000 (CP004); event/billing logs above 0x0CD000.
 *
 * Layout: append-only circular log. Each 4 KB sector has a 16 B
 * header (magic PROF, sector_seq, version, record size, CRC-16,
 * commit byte) then 170 records of 24 B:
 *   seq u32 | dlms_profile_entry_t 16 B | CRC-16 | commit | pad
 * A record is programmed with commit=0xFF, then commit is
 * programmed to 0x00 last: a power cut mid-record leaves an
 * uncommitted/torn slot that recovery skips (the slot is burned,
 * NOR cannot un-program it) and never returns as data. When the
 * head sector fills, the next sector round the circle is erased
 * (it holds the oldest data) and given sector_seq+1, so wear is
 * one erase per sector per full cycle: 128*170 = 21,760 entries
 * = 453 days at 30 min (226 days at 15 min) before overwrite.
 *
 * Boot recovery reads only the 128 sector headers, the head
 * sector and the oldest sector's first records -- not the whole
 * partition (a full scan would take seconds at 1 MHz SPI).
 * count is the seq span (next_seq - oldest_seq); torn records
 * consume a seq, so after a power cut count can overstate the
 * valid records by the number of torn slots (<= 1 per cut).
 * pf_get(i) walks physical circular order counting only valid
 * committed records, so its indexing is exact regardless.
 *
 * The core is transport-agnostic (ops callbacks) so the host
 * test drives a simulated NOR with real 1->0 program semantics;
 * fw/spi_flash.c is the on-chip SPI driver. No const tables
 * (ROM is not data-readable, 5t lesson). */
#ifndef PROFILE_FLASH_H
#define PROFILE_FLASH_H
#include <stdint.h>
#include <stdbool.h>
#include "dlms_profile.h"

#define PF_BASE_ADDR     0x040000u
#define PF_SECTORS       128u
#define PF_SECTOR_SIZE   4096u
#define PF_RECORD_SIZE   24u
#define PF_RECS_PER_SECTOR ((PF_SECTOR_SIZE - 16u) / PF_RECORD_SIZE) /* 170 */
#define PF_CAPACITY      (PF_SECTORS * PF_RECS_PER_SECTOR)           /* 21760 */

typedef struct {
    bool (*read)(void *ctx, uint32_t addr, uint8_t *buf, uint32_t len);
    bool (*program)(void *ctx, uint32_t addr, const uint8_t *buf, uint32_t len);
    bool (*erase_sector)(void *ctx, uint32_t addr); /* addr = sector base */
    void *ctx;
} pf_ops_t;

typedef struct {
    const pf_ops_t *ops;
    uint32_t base;
    uint16_t nsectors;
    uint16_t head_sector;    /* sector being appended to */
    uint16_t head_slot;      /* next record slot in head sector */
    uint32_t head_sector_seq;
    uint32_t next_seq;       /* seq for the next append */
    uint32_t oldest_seq;     /* seq of oldest retained record */
    bool ready;
} profile_flash_t;

/* Recover (or format sector 0 of a blank partition). Returns
 * false only on transport errors; a partition with no valid
 * sector header is formatted, so callers must gate this on a
 * plausible JEDEC ID + capacity (main.c does) to avoid erasing
 * the wrong device. */
/* CRC-16/CCITT-FALSE, shared with sec_store.c (5ak) to save
 * firmware text: one bitwise implementation on the chip. */
uint16_t pf_crc16(const uint8_t *p, uint32_t n);

bool pf_init(profile_flash_t *pf, const pf_ops_t *ops,
             uint32_t base, uint16_t nsectors);

/* Append one captured entry. Erases the next sector when the
 * head fills (45-400 ms on real NOR: call from the main loop,
 * never from the window ISR). */
bool pf_append(profile_flash_t *pf, const dlms_profile_entry_t *e);

/* Entries retained (seq span, see header note on torn slots). */
uint32_t pf_count(const profile_flash_t *pf);

/* i-th valid record in chronological order (0 = oldest).
 * Walks the log, so cost grows with i. */
bool pf_get(profile_flash_t *pf, uint32_t i,
            dlms_profile_entry_t *out, uint32_t *seq_out);

/* Sequential cursor over valid records, oldest first (5af).
 * One pass reads each record once, unlike repeated pf_get(i)
 * which rescans from the oldest sector every call -- this is
 * what DLMS selective access scans with. The cursor is only
 * valid while no pf_append happens (single-threaded main loop
 * owns both, so that holds by construction). */
typedef struct {
    profile_flash_t *pf;
    uint16_t sector;      /* current sector, circular order */
    uint16_t slot;        /* next slot to examine */
    uint16_t left;        /* sectors not yet finished */
} pf_iter_t;

bool pf_iter_init(pf_iter_t *it, profile_flash_t *pf);
bool pf_iter_next(pf_iter_t *it, dlms_profile_entry_t *out,
                  uint32_t *seq_out);

#endif /* PROFILE_FLASH_H */
