/* Overlay payload, BLK_PARSE slot @0x0C6000 (CP002-06):
 * DLMS range_descriptor parse (capture_col + datetime_bound)
 * moved out of imem for the 10% reserve. Runs once per
 * selective-access profile GET; overlay load is irrelevant
 * next to the flash-log scan that follows. Without this
 * image selective profile GET answers temporary-failure;
 * plain/entry GET, metering and crypto are unaffected.
 * Single source: includes fw/dlms_block.c; gc-sections keeps
 * the parse phase only. */
#include "overlay_dlms.h"
#include "dlms_block.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "dlms_block.c"
#endif

__attribute__((section(".text.entry")))
int overlay_blk_parse_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_BLK_PARSE_RANGE)
        return (int)dlms_blk_parse_range(c->hdlc, c->apdu, c->alen);
#endif
    (void)c;
    return -1;
}
