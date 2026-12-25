/* M085 BLK encode phase slot: production overlay_blk_encode.c
 * payload adapted to ctx085 staged request fields.
 * dlms_block.c phase code verbatim via include + gc. */
#include "ctx085.h"
#include "dlms_block.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_block.c"
#include "dlms_profile.c"
#include "profile_flash.c"
#include "lib.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind == OVERLAY_KIND_BLK_ENCODE)
        return (int)dlms_blk_encode(c->o.hdlc, c->o.blk_staging, (uint16_t)c->blk_req_arg, c->blk_req_resp);
    if (c->o.kind == OVERLAY_KIND_BLK_DATABLOCK)
        return (int)dlms_blk_datablock(c->o.hdlc, c->blk_req_invoke,
            c->blk_req_arg, c->blk_req_arg2, c->o.blk_staging,
            (uint16_t)c->blk_got, c->blk_req_resp, c->blk_cap);
    return -1;
}
