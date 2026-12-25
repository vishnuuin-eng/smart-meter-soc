/* M085 BLK last4 phase slot: production overlay_blk_last4.c
 * payload adapted to ctx085 staged request fields.
 * dlms_block.c phase code verbatim via include + gc. */
#include "ctx085.h"
#include "dlms_block.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_block.c"
#include "dlms_profile.c"
#include "profile_flash.c"
#include "spi_flash.c"
#include "lib.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    spi_flash_ops_init((pf_ops_t *)c->o.ops);
    if (c->o.kind == OVERLAY_KIND_BLK_LAST4)
        return (int)dlms_blk_last4(c->o.hdlc, c->o.blk_staging);
    return -1;
}
