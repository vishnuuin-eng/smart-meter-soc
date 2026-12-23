/* Overlay payload, BLK_FETCH slot @0x0C7000 (CP002-06):
 * scan-init + fetch-next-batch (<=4 entries into the caller's
 * bss staging) for block transfer / selective with-list.
 * One load per batch; a full single-column datablock needs
 * ~5 fetch loads (~13 ms each estimated, CP002 report),
 * small next to the 9600-baud frame time. Without this
 * image block streaming aborts fail-closed. Single source:
 * includes fw/dlms_block.c + profile sources. */
#include "overlay_dlms.h"
#include "dlms_block.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_block.c"
#include "dlms_profile.c"
#include "profile_flash.c"
#endif

__attribute__((section(".text.entry")))
int overlay_blk_fetch_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_BLK_FETCH)
        return (int)dlms_blk_fetch(c->hdlc, c->blk_staging,
                                   (uint16_t)c->blk_arg);
    if (c->kind == OVERLAY_KIND_BLK_SCAN_INIT)
        return (int)dlms_blk_scan_init(c->hdlc);
#endif
    (void)c;
    return -1;
}
