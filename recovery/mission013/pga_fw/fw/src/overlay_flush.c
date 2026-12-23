/* Overlay payload, FLUSH slot (5bf): profile-flash pf_append
 * moved out of imem to fund DLMS block transfer. Runs once per
 * captured entry (30-min cadence), so the overlay load (~1 KB
 * SPI read) is irrelevant next to the NOR program/erase time.
 * Without this image, entries stay in the SRAM ring only
 * (MB_PF_STAT=3 in main.c); metering/GET are unaffected.
 * Single source: includes profile_flash.c with PF_INIT_IN_OVERLAY
 * (pf_init lives in the BOOT slot); gc-sections keeps pf_append
 * and its helpers only. The imem build defines
 * PF_APPEND_IN_OVERLAY so only this copy exists on the chip. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#include "profile_flash.c"
#endif

__attribute__((section(".text.entry")))
int overlay_flush_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_PF_APPEND)
        return pf_append(c->pf, c->entry) ? 1 : 0;
#endif
    (void)c;
    return -1;
}
