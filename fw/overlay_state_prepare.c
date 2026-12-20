/* Overlay payload, STATE_PREPARE slot (CP004 FW-01/FW-02):
 * meter-state save phase 1 (scan/decide, fw/meter_state.c)
 * out of imem. Flash 0x0C9800 (was reserved event-log slot).
 * Main runs this, then STATE_SAVE write phase, on the save
 * cadence. Without this image state is not persisted and
 * main retries each cadence (metering unaffected). */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#define MS_LOAD_ONLY
#include "profile_flash.c"   /* pf_crc16 only survives gc */
#include "meter_state.c"
#include "lib.c"             /* memcpy/memset for the payload */
#endif

__attribute__((section(".text.entry")))
int overlay_state_prepare_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_STATE_PREPARE) {
        uint32_t packed, seq;
        uint8_t st = ms_prepare_save(c->ops, c->dlms,
                                     *c->creep_thresh, false,
                                     &packed, &seq);
        c->blk_arg = (int32_t)packed;   /* reuse blk fields */
        c->blk_arg2 = (int32_t)seq;
        c->dlms->ms_status = st;
        return st;
    }
#endif
    (void)c;
    return -1;
}
