/* Overlay payload, BLK_LAST4 slot @0x0C7800 (CP002-06):
 * plain-buffer with-list newest-<=4 scan, moved out of imem.
 * One load for the whole source scan. Payload is 1018/1024 B
 * (thinnest margin of the block slots; linker ASSERT guards
 * growth). Without this image plain with-list profile GET
 * answers temporary-failure. Single source: includes
 * fw/dlms_block.c + profile sources. */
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
int overlay_blk_last4_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_BLK_LAST4)
        return (int)dlms_blk_last4(c->hdlc, c->blk_staging);
#endif
    (void)c;
    return -1;
}
