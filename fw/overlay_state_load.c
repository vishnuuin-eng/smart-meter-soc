/* Overlay payload, STATE_LOAD slot (CP003-05): meter-state load (CP004: save-prepare is its own slot)
 * (calibration + energy restore, fw/meter_state.c) out of imem.
 * Flash 0x0C8800. Without this image, metering runs uncalibrated
 * on defaults (gain 1.0, phase 3100 urad, creep disabled, energy
 * from zero) exactly as pre-CP003 -- degraded, never silently
 * calibrated. Load/save are separate slots: the combined payload
 * exceeded the 1 KB window (measured 1238 B). */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#define MS_LOAD_ONLY
#include "profile_flash.c"   /* pf_crc16 only survives gc */
#include "dlms_model.c"      /* dlms_init only survives gc */
#include "meter_state.c"
#include "lib.c"             /* memcpy/memset for the payload */
#endif

__attribute__((section(".text.entry")))
int overlay_state_load_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_STATE_LOAD)
        return ms_load2(c->ops, c->dlms, c->creep_thresh);
#endif
    (void)c;
    return -1;
}
