/* M085 SET+LCD leaf slot: production overlay_dlms.c verbatim
 * (SET-normal + LCD), entry renamed to overlay_entry and ctx
 * widened to ctx085_t (overlay_ctx_t is its first member). */
#include "ctx085.h"
#include "overlay_dlms.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    return overlay_dlms_entry(&c->o);
}
