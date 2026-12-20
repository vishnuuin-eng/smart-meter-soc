/* SPI-flash code overlay loader (5bd): see overlay.h.
 * Not yet linked into main firmware (imem 11 B spare, 5bc):
 * gc-sectioned out until the SET/block/event step moves a
 * feature into the overlay and frees the loader's ~300 B.
 * Verified by fw/overlay_test.c (host) + tb/tb_overlay.v (RTL
 * fetch/call/return/load/store from dmem). */
#include "overlay.h"
#include <stddef.h>

uint32_t overlay_crc32(const uint8_t *p, uint32_t n)
{
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < n; i++) {
        crc ^= p[i];
        for (int b = 0; b < 8; b++)
            crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)-(int32_t)(crc & 1u));
    }
    return crc ^ 0xFFFFFFFFu;
}

static uint32_t get32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

overlay_entry_t overlay_load(const pf_ops_t *ops)
{
    uint8_t hdr[OVERLAY_HDR];
    if (!ops->read(ops->ctx, OVERLAY_FLASH_ADDR, hdr, OVERLAY_HDR))
        return NULL;
    if (hdr[0] != 'O' || hdr[1] != 'V' || hdr[2] != 'L' || hdr[3] != '1')
        return NULL;
    uint32_t len = get32(hdr + 4), crc = get32(hdr + 8);
    uint32_t entry = get32(hdr + 12);
    if (len == 0 || len > OVERLAY_MAX || entry >= len || (entry & 1u))
        return NULL;
#ifdef OVERLAY_HOST_TEST
    extern uint8_t overlay_host_buf[OVERLAY_MAX];
    uint8_t *dst = overlay_host_buf;
#else
    uint8_t *dst = (uint8_t *)(uintptr_t)OVERLAY_BASE;
#endif
    if (!ops->read(ops->ctx, OVERLAY_FLASH_ADDR + OVERLAY_HDR, dst, len))
        return NULL;
    if (overlay_crc32(dst, len) != crc)
        return NULL;
    return (overlay_entry_t)(uintptr_t)(OVERLAY_BASE + entry);
}

int overlay_call(const pf_ops_t *ops, void *ctx)
{
    overlay_entry_t e = overlay_load(ops);
    if (!e) return OVERLAY_ERR;
    return e(ctx);
}
