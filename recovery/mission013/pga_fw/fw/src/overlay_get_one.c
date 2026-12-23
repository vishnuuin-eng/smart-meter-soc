/* Overlay payload, GET_ONE slot @0x0CD800 (MISSION013):
 * one GET descriptor -> A-XDR result (fw/dlms_get.c, gc-sections
 * keep only this phase; profile_flash.c included for pf_count,
 * profile-buffer attr 2 is yielded resident and never served
 * here). Without this image GET answers temporary-failure. */
#include "overlay_dlms.h"
#include "dlms_get.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_get.c"
#include "dlms_profile.c"
#include "profile_flash.c"
#endif

__attribute__((section(".text.entry")))
int overlay_get_one_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_GET_ONE)
        return (int)dlms_get_one(c->hdlc, c->objects, c->apdu,
                                 c->alen, c->resp, c->cap);
#endif
    (void)c;
    return -1;
}
