/* Overlay payload, AARE slot (5bf): dlms_build_aare moved out
 * of imem to fund DLMS block transfer. Association setup is
 * rare (once per client session), so the overlay load (~1 KB
 * SPI read) is irrelevant. Without this image AARQ is dropped
 * (association unavailable, fail-closed); metering and legacy
 * plain GET are unaffected. Single source: includes
 * fw/dlms_aare.c; the imem firmware does not link that file. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "dlms_aare.c"
#endif

__attribute__((section(".text.entry")))
int overlay_aare_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_AARE)
        return (int)dlms_build_aare(c->hdlc, c->resp, c->aare_accepted,
                                    c->aare_diag, c->aare_context,
                                    c->aare_include_stoc);
#endif
    (void)c;
    return -1;
}
