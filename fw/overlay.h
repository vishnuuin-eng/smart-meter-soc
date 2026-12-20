/* SPI-flash code overlay (5bd): rarely-used firmware (DLMS
 * SET/block/event, queued) lives in external NOR flash and runs
 * from the top 1 KB of dmem, because imem has 11 B spare (5bc).
 * RTL fetch path: soc_full fetches pc 0x4000-0x4FFF from dmem.
 *
 * Flash layout (CS0): boot A 0x000000, boot B 0x020000, profile
 * log 0x040000, sec_store 0x0C0000-0x0C4000, overlay sectors
 * 0x0C4000-0x0C9000 holding 2 KB slots: DLMS at 0x0C4000
 * (SET/TRNG/LCD, 5be), BOOT at 0x0C4800 (pf_init, 5be), FLUSH
 * at 0x0C5000 (pf_append, 5bf), AARE at 0x0C5800 (build_aare,
 * 5bf), and the CP002-06 block-transfer phases BLK_PARSE
 * 0x0C6000, BLK_COUNT 0x0C6800, BLK_FETCH 0x0C7000,
 * BLK_LAST4 0x0C7800, BLK_ENCODE 0x0C8000, STATE 0x0C8800
 * (CP003-05 meter-state load/save; this was the reserved
 * event-log slot -- event log moves above the meter-state
 * sectors at 0x0CA000-0x0CC000). Each slot: header 16 B
 * + payload <= 1024 B. Existing regions are unmoved
 * (flash-map compatible); event/billing logs move above
 * 0x0CB000. Factory provisioning must write all ten images;
 * a missing block image degrades profile-buffer GET to
 * temporary-failure, metering unaffected.
 * Header (little-endian): magic "OVL1", len u32, crc32 u32
 * (IEEE, payload only), entry_off u32 (byte offset in payload).
 * Integrity only, like the boot loader: signature verification
 * is a production decision, and overlay code runs with full
 * privilege -- only load factory-provisioned images.
 *
 * Payload rules: linked at OVERLAY_BASE, position-dependent is
 * fine; must not use .data/.bss of its own (share via a context
 * pointer argument), must return to caller, must not exceed the
 * 1 KB window, interrupts during overlay execution trap to the
 * imem mtvec handler and return normally (fetch mux is per-pc).
 * Stack top moves to OVERLAY_BASE (fw/soc_fw.ld): bss ends
 * ~0x4890, leaving ~880 B stack below the overlay window. */
#ifndef OVERLAY_H
#define OVERLAY_H
#include <stdint.h>
#include <stdbool.h>
#include "profile_flash.h"   /* pf_ops_t flash read vtable */

#define OVERLAY_SLOT_DLMS  0x0C4000u
#define OVERLAY_SLOT_BOOT  0x0C4800u
#define OVERLAY_SLOT_FLUSH 0x0C5000u
#define OVERLAY_SLOT_AARE   0x0C5800u
#define OVERLAY_SLOT_BLK_PARSE  0x0C6000u
#define OVERLAY_SLOT_BLK_COUNT  0x0C6800u
#define OVERLAY_SLOT_BLK_FETCH  0x0C7000u
#define OVERLAY_SLOT_BLK_LAST4  0x0C7800u
#define OVERLAY_SLOT_BLK_ENCODE 0x0C8000u
#define OVERLAY_SLOT_STATE_LOAD 0x0C8800u  /* CP003-05 */
#define OVERLAY_SLOT_STATE_SAVE 0x0C9000u  /* CP003-05 */
#define OVERLAY_FLASH_ADDR OVERLAY_SLOT_DLMS /* 5bd name */
#define OVERLAY_BASE       0x4C00u
#define OVERLAY_MAX        1024u
#define OVERLAY_HDR        16u

typedef int (*overlay_entry_t)(void *ctx);

/* Load + CRC-verify the overlay image into dmem. Returns entry
 * point or NULL on bad magic/length/CRC/transport error. The
 * previous overlay contents are clobbered either way once the
 * payload read starts; callers must not be executing overlay
 * code while loading. */
overlay_entry_t overlay_load(const pf_ops_t *ops, uint32_t slot_addr);

/* 5be: overlay_call() was removed to fund the loader in imem
 * (11 B spare at 5bc); callers do entry = overlay_load(ops) and
 * call it themselves, which also lets each caller pick its own
 * failure response. Loader compacted 360 -> ~186 B (u32 header
 * words, no get32 helpers). */

uint32_t overlay_crc32(const uint8_t *p, uint32_t n);
#endif
