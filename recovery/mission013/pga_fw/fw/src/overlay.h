/* SPI-flash code overlay (5bd): rarely-used firmware (DLMS
 * SET/block/event, queued) lives in external NOR flash and runs
 * from the top 1 KB of dmem, because imem has 11 B spare (5bc).
 * RTL fetch path: soc_full fetches pc 0x4000-0x4FFF from dmem.
 *
 * Flash layout (CS0): boot A 0x000000, boot B 0x020000, profile
 * log 0x040000-0x0C0000, sec_store 0x0C0000-0x0C4000, overlay
 * slots (2 KB each) 0x0C4000 DLMS (SET/LCD), 0x0C4800 BOOT
 * (pf_init), 0x0C5000 FLUSH, 0x0C5800 AARE, 0x0C6000-0x0C8800
 * block phases, 0x0C8800 STATE_LOAD, 0x0C9000 STATE_SAVE
 * (write), 0x0C9800 STATE_PREPARE (CP004 scan), meter-state
 * data 0x0CA000-0x0CC000, 0x0CC000 SEC (CP004 sec_persist +
 * TRNG reseed), event/billing reserved above 0x0CD000.
 * Each slot: header 16 B + payload <= 1152 B (CP004 window).
 * Factory provisioning must write all 13 images; a missing
 * image degrades its function fail-closed, metering runs.
 * Header (little-endian): magic "OVL1", len u32, crc32 u32
 * (IEEE, payload only), entry_off u32 (byte offset in payload).
 * Integrity only, like the boot loader: signature verification
 * is a production decision, and overlay code runs with full
 * privilege -- only load factory-provisioned images.
 *
 * Payload rules: linked at OVERLAY_BASE, position-dependent is
 * fine; must not use .data/.bss of its own (share via a context
 * pointer argument), must return to caller, must not exceed the
 * 1152 B window, interrupts during overlay execution trap to the
 * imem mtvec handler and return normally (fetch mux is per-pc).
 * Stack top = OVERLAY_BASE (fw/soc_fw.ld): CP004 bss ends
 * 0x478C, leaving 1012 B stack below the overlay window. */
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
#define OVERLAY_SLOT_STATE_PREPARE 0x0C9800u /* CP004 save phase 1;
 * was reserved event-log slot, event log above 0x0CC000 */
#define OVERLAY_SLOT_SEC 0x0CC000u /* CP004 sec_persist */
/* MISSION013 GET cluster phases. Allocated from the event/
 * billing reserve above 0x0CD000 in this isolated copy only:
 * production slot allocation (event/billing log start moves to
 * 0x0CE000) is an owner decision before adoption. */
#define OVERLAY_SLOT_GET_MAIN 0x0CD000u
#define OVERLAY_SLOT_GET_ONE  0x0CD800u
#define OVERLAY_SLOT_GET_PROFILE 0x0CE000u
#define OVERLAY_SLOT_GET_TRUNC   0x0CE800u
#define OVERLAY_FLASH_ADDR OVERLAY_SLOT_DLMS /* 5bd name */
/* CP004: window enlarged 1024 -> 1152 B for the FW-01/FW-02
 * state logic, funded by profile ring 64 -> 48 entries
 * (256 B BSS freed, stack space grows net +128 B). All
 * payloads relink at the new base; provisioning rewrites
 * all 13 images. */
#define OVERLAY_BASE       0x4B80u
#define OVERLAY_MAX        1152u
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
