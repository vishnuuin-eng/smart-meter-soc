/* SPI-flash code overlay loader (5bd, compacted 5be): see
 * overlay.h. Linked into main firmware from 5be: the payload
 * (fw/overlay_dlms.c) carries DLMS SET plus the boot TRNG
 * reseed and LCD readout moved out of imem to fund this loader.
 * Verified by fw/overlay_test.c (host) + tb/tb_overlay.v (RTL
 * fetch/call/return/load/store from dmem). */
#include "overlay.h"
#include <stddef.h>

uint32_t overlay_crc32(const uint8_t *p, uint32_t n)
{
    uint32_t crc = 0xFFFFFFFFu;
    while (n--) {
        crc ^= *p++;
        for (int b = 0; b < 8; b++)
            crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)-(int32_t)(crc & 1u));
    }
    return crc ^ 0xFFFFFFFFu;
}

overlay_entry_t overlay_load(const pf_ops_t *ops, uint32_t slot_addr)
{
    /* Header as u32 words (little-endian flash format): magic,
     * len, crc32, entry_off. hdr is word-aligned on the stack,
     * so no unaligned access on target. */
    uint32_t hdr[OVERLAY_HDR / 4u];
    if (!ops->read(ops->ctx, slot_addr, (uint8_t *)hdr,
                   OVERLAY_HDR))
        return NULL;
    if (hdr[0] != 0x314C564Fu)            /* "OVL1" little-endian */
        return NULL;
    uint32_t len = hdr[1], entry = hdr[3];
    if (len == 0 || len > OVERLAY_MAX || entry >= len || (entry & 1u))
        return NULL;
#ifdef OVERLAY_HOST_TEST
    extern uint8_t overlay_host_buf[OVERLAY_MAX];
    uint8_t *dst = overlay_host_buf;
#else
    uint8_t *dst = (uint8_t *)(uintptr_t)OVERLAY_BASE;
#endif
    if (!ops->read(ops->ctx, slot_addr + OVERLAY_HDR, dst, len))
        return NULL;
    if (overlay_crc32(dst, len) != hdr[2])
        return NULL;
    return (overlay_entry_t)(uintptr_t)(OVERLAY_BASE + entry);
}
