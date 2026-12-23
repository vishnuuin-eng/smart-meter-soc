/* Overlay payload, BLK_COUNT slot @0x0C6800 (CP002-06):
 * exact matching-entry count for profile-buffer GET-normal
 * (scan + blk_next_match + pf_iter), moved out of imem.
 * Without this image profile-buffer GET-normal answers
 * temporary-failure; metering/GET of other objects and
 * crypto stay resident and unaffected. Single source:
 * includes fw/dlms_block.c + profile sources; gc-sections
 * keeps the count phase only. */
#include "overlay_dlms.h"
#include "dlms_block.h"
#ifndef OVERLAY_PAYLOAD_HOST
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "dlms_block.c"
#include "dlms_profile.c"
#include "profile_flash.c"
#endif

__attribute__((section(".text.entry")))
int overlay_blk_count_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_BLK_COUNT)
        return (int)dlms_blk_count(c->hdlc);
#endif
    (void)c;
    return -1;
}
