/* Overlay payload, GET_MAIN slot @0x0CD000 (MISSION013):
 * GET-request process state machine + descriptor-length parse
 * (fw/dlms_get.c, gc-sections keep only this phase). Yields per
 * descriptor to resident code; without this image GET-normal/
 * with-list answer temporary-failure, GET-next/metering run.
 * Single source: includes fw/dlms_get.c. */
#include "overlay_dlms.h"
#include "dlms_get.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "dlms_get.c"
#endif

__attribute__((section(".text.entry")))
int overlay_get_main_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_GET_MAIN)
        return (int)dlms_get_main_step(c->hdlc, c->objects, c->apdu,
                                       c->alen, c->resp, c->cap,
                                       (dlms_get_state_t *)c->get_state);
#endif
    (void)c;
    return -1;
}
