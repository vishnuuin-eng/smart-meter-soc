/* SPI-flash code overlay (5bd): rarely-used firmware (DLMS
 * SET/block/event, queued) lives in external NOR flash and runs
 * from the top 1 KB of dmem, because imem has 11 B spare (5bc).
 * RTL fetch path: soc_full fetches pc 0x4000-0x4FFF from dmem.
 *
 * Flash layout (CS0): boot A 0x000000, boot B 0x020000, profile
 * log 0x040000, sec_store 0x0C0000-0x0C4000, overlay 0x0C4000
 * (one 4 KB sector; header 16 B + payload <= 1024 B).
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

#define OVERLAY_FLASH_ADDR 0x0C4000u
#define OVERLAY_BASE       0x4C00u
#define OVERLAY_MAX        1024u
#define OVERLAY_HDR        16u

typedef int (*overlay_entry_t)(void *ctx);

/* Load + CRC-verify the overlay image into dmem. Returns entry
 * point or NULL on bad magic/length/CRC/transport error. The
 * previous overlay contents are clobbered either way once the
 * payload read starts; callers must not be executing overlay
 * code while loading. */
overlay_entry_t overlay_load(const pf_ops_t *ops);

/* Load then call with ctx; returns entry's return value, or
 * OVERLAY_ERR if load failed. */
#define OVERLAY_ERR (-1000)
int overlay_call(const pf_ops_t *ops, void *ctx);

uint32_t overlay_crc32(const uint8_t *p, uint32_t n);
#endif
