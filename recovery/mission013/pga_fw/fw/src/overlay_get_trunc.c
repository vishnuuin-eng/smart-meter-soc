/* Overlay payload, GET_TRUNC slot @0x0CE800 (MISSION013):
 * with-list profile-buffer truncation step (fw/dlms_get.c,
 * gc-sections keep only this phase). Yields each block phase to
 * resident code, which loads the block slots; without this
 * image with-list profile-buffer GET answers temporary-failure
 * via the resident stub when the load fails. */
#include "overlay_dlms.h"
#include "dlms_get.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "dlms_get.c"
#endif

__attribute__((section(".text.entry")))
int overlay_get_trunc_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_GET_TRUNC)
        return (int)dlms_get_trunc_step(c->hdlc, c->apdu, c->alen,
                                        c->resp, c->cap,
                                        (dlms_get_state_t *)c->get_state);
#endif
    (void)c;
    return -1;
}
