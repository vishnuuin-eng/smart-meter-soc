/* M085 PF leaf slot: pf_init + pf_append (production
 * profile_flash.c full, no PF_*_IN_OVERLAY exclusion).
 * pf_iter_* gc'd unless referenced. Ops = resident SPI. */
#include "ctx085.h"
#include "profile_flash.c"
#include "lib.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind == OVERLAY_KIND_PF_INIT)
        return pf_init(c->o.pf, c->o.ops, PF_BASE_ADDR,
                       PF_SECTORS) ? 1 : 0;
    if (c->o.kind == OVERLAY_KIND_PF_APPEND)
        return pf_append(c->o.pf, c->o.entry) ? 1 : 0;
    return -1;
}
