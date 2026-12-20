/* Overlay payload, STATE_SAVE slot (CP003-05): meter-state save
 * (calibration + energy persistence, fw/meter_state.c) out of
 * imem. Flash 0x0C9000. Runs from the main loop on the 60-window
 * cadence, never the ISR. Without this image, state is not
 * persisted (metering unaffected, energy/cal lost on power cut
 * as pre-CP003) and main.c retries each cadence. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#define MS_SAVE_ONLY
#define MS_MASK_IRQ   /* live g_dlms: masked block copy */
#include "profile_flash.c"   /* pf_crc16 only survives gc */
#include "dlms_model.c"      /* dlms_init only survives gc */
#include "meter_state.c"
#include "lib.c"             /* memcpy/memset for the payload */
#endif

__attribute__((section(".text.entry")))
int overlay_state_save_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_STATE_SAVE) {
        /* CP004 save phase 2: packed/seq/flags from prepare */
        uint8_t st = ms_write_record(c->ops, c->dlms,
                                     *c->creep_thresh,
                                     (uint32_t)c->blk_arg,
                                     (uint32_t)c->blk_arg2,
                                     c->dlms->ms_status & ~7u);
        c->dlms->ms_status = st;
        return st;
    }
#endif
    (void)c;
    return -1;
}
