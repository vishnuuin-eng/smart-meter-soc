/* Overlay payload, BLK_ENCODE slot @0x0C8000 (CP002-06):
 * datablock header + staged-entry A-XDR encode, moved out
 * of imem. Resident code owns block-fill arithmetic and
 * blk_remaining/blk_next_no bookkeeping. Without this image
 * block streaming aborts fail-closed. Single source:
 * includes fw/dlms_block.c + dlms_profile.c (entry datetime). */
#include "overlay_dlms.h"
#include "dlms_block.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "dlms_block.c"
#include "dlms_profile.c"
#endif

__attribute__((section(".text.entry")))
int overlay_blk_encode_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_BLK_DATABLOCK)
        return (int)dlms_blk_datablock(c->hdlc, c->blk_invoke,
                                       c->blk_arg, c->blk_arg2,
                                       c->blk_staging, c->alen,
                                       c->resp, c->cap);
    if (c->kind == OVERLAY_KIND_BLK_ENCODE)
        return (int)dlms_blk_encode(c->hdlc, c->blk_staging,
                                    (uint16_t)c->blk_arg, c->resp);
#endif
    (void)c;
    return -1;
}
