/* Mission069 resident overlay dispatch (candidate). Replaces
 * fw/overlay.c software CRC loader: HW assist streams+MACs.
 * Resident cost is this file only (measured in build log). */
#include "overlay2.h"
#include <stddef.h>

static uint32_t g_loaded;

uint32_t overlay2_loaded(void) { return g_loaded; }

__attribute__((section(".text.hot")))
int overlay2_call(uint32_t slot_id, void *ctx)
{
    if (slot_id == 0 || slot_id > 15u)
        return -1;
    if (g_loaded != slot_id) {
        g_loaded = 0;             /* fail-closed until verified */
        ASSIST_SLOT = OVL2_SLOT(slot_id);
        ASSIST_CTRL = (slot_id << 8) | 1u;   /* expect id + start */
        uint32_t st;
        do {
            st = ASSIST_STATUS;
        } while (st & ASSIST_ST_BUSY);
        if (!(st & ASSIST_ST_OK) || !(st & ASSIST_ST_VALID))
            return -1;
        g_loaded = slot_id;
    }
    overlay2_entry_t e =
        (overlay2_entry_t)(uintptr_t)ASSIST_ENTRY;
    if ((uint32_t)(uintptr_t)e < OVERLAY_BASE2 ||
        (uint32_t)(uintptr_t)e >= OVERLAY_BASE2 + OVERLAY_MAX2)
        return -1;
    return e(ctx);
}
