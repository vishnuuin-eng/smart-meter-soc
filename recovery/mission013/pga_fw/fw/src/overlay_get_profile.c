/* Overlay payload, GET_PROFILE slot @0x0CE000 (MISSION013):
 * load-profile non-buffer attributes (fw/dlms_get.c,
 * gc-sections keep only this phase; profile_flash.c included
 * for pf_count). Without this image profile GET answers
 * temporary-failure. */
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
int overlay_get_profile_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_GET_PROFILE)
        return (int)dlms_get_profile_nonbuffer(c->hdlc, c->apdu,
                                               c->alen, c->resp,
                                               c->cap);
#endif
    (void)c;
    return -1;
}
