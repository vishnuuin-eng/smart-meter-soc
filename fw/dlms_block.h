/* DLMS load-profile block-transfer cluster (5bf), relocated to
 * SPI-flash overlay slots in recovery CP002-06 to restore the
 * 10% imem reserve. Single source: the overlay payloads
 * (fw/overlay_blk_*.c) include this file and gc-sections keep
 * only the phase each slot runs; host tests link it directly
 * and install dlms_blk_hook_direct. The imem firmware does NOT
 * link this file: fw/dlms_hdlc.c keeps only orchestration and
 * calls the phases through dlms_hdlc_t.blk_hook (main.c loads
 * the slot per phase). Crypto, the metrology ISR and all
 * realtime paths stay resident in imem.
 *
 * Phase split is forced by the 1 KB overlay window: the whole
 * cluster is ~2.6 KB resident, no single phase below exceeds
 * the window (measured CP002-06, clang 23.1.8 -Oz -flto):
 *   parse_range 930 B, count 906 B, fetch/scan_init 980 B,
 *   last4 1018 B (6 B margin -- thinnest; split before
 *   growing), datablock/encode 632 B.
 * State lives in dlms_hdlc_t (blk_* fields) and the caller's
 * 4-entry staging buffer, never in payload .data/.bss, so
 * phases can run from different slots back to back.
 *
 * Return convention: -1 is reserved for "overlay unavailable"
 * (loader failure in main.c) and is never returned here, so
 * resident code can tell provisioning faults from protocol
 * errors. Scan failures return -2 (first scan) / -3 (rescan),
 * matching the pre-relocation error paths. */
#ifndef DLMS_BLOCK_H
#define DLMS_BLOCK_H
#include <stdint.h>
#include "dlms_hdlc.h"

/* blk_hook op codes (dlms_hdlc_t.blk_hook). Argument use per op:
 *   PARSE_RANGE: d/avail = descriptor; returns 0 or DLMS
 *     data-access-result (4/250); -1 = overlay unavailable.
 *     Resident code has already set blk defaults and checked
 *     the access-parameter header; this parses selector 1.
 *   COUNT: returns total matching entries (>=0, blk_remaining
 *     set, scan cursor reset to start), -2 first scan failed,
 *     -3 rescan failed, -1 unavailable.
 *   SCAN_INIT: returns 1 ok, 0 scan failed, -1 unavailable.
 *   FETCH: arg = want (<=4); staging filled; returns got
 *     (0..want), -1 unavailable. Scan must be initialised
 *     (COUNT or SCAN_INIT) and is advanced by got entries.
 *   LAST4: staging filled with newest <=4 matching entries in
 *     chronological order; returns total seen (>=0), -2 scan
 *     failed, -1 unavailable.
 *   DATABLOCK: invoke, arg = first_total (-1 = later block),
 *     arg2 = raw-data length, avail = entries in staging,
 *     resp/cap = APDU buffer. Writes the datablock header
 *     (block number 1 if first_total>=0 else h->blk_next_no)
 *     plus the staged entries; returns bytes written.
 *     Resident code fetches/encodes any remaining entries of
 *     the block and updates blk_remaining/blk_next_no/last.
 *   ENCODE: arg = entries in staging, resp = output (caller
 *     checked capacity); returns bytes written. */
#define DLMS_BLK_OP_PARSE_RANGE 0u
#define DLMS_BLK_OP_COUNT       1u
#define DLMS_BLK_OP_SCAN_INIT   2u
#define DLMS_BLK_OP_FETCH       3u
#define DLMS_BLK_OP_LAST4       4u
#define DLMS_BLK_OP_DATABLOCK   5u
#define DLMS_BLK_OP_ENCODE      6u

int32_t dlms_blk_parse_range(dlms_hdlc_t *h, const uint8_t *d,
                             uint16_t avail);
int32_t dlms_blk_count(dlms_hdlc_t *h);
int32_t dlms_blk_scan_init(dlms_hdlc_t *h);
int32_t dlms_blk_fetch(dlms_hdlc_t *h, dlms_profile_entry_t *staging,
                       uint16_t want);
int32_t dlms_blk_last4(dlms_hdlc_t *h, dlms_profile_entry_t *staging);
int32_t dlms_blk_datablock(dlms_hdlc_t *h, uint8_t invoke,
                           int32_t first_total, int32_t raw_len,
                           const dlms_profile_entry_t *staging,
                           uint16_t fetched, uint8_t *resp,
                           uint16_t cap);
int32_t dlms_blk_encode(dlms_hdlc_t *h,
                        const dlms_profile_entry_t *staging,
                        uint16_t n, uint8_t *resp);

/* Direct dispatch for host tests (no flash loader). Signature
 * matches dlms_hdlc_t.blk_hook. */
int32_t dlms_blk_hook_direct(void *ctx, dlms_hdlc_t *h, uint8_t op,
                             const uint8_t *d, uint16_t avail,
                             uint8_t invoke, int32_t arg,
                             int32_t arg2, uint8_t *resp,
                             uint16_t cap,
                             dlms_profile_entry_t *staging);
#endif
