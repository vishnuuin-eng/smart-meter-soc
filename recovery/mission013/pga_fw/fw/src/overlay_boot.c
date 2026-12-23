/* Overlay payload, BOOT slot (5be): boot/rare paths moved out
 * of imem to fund the overlay loader + SET hook (see
 * overlay_dlms.h): TRNG collect+reseed, LCD readout draw, and
 * profile-flash pf_init (TRNG/LCD kinds live in the DLMS slot:
 * pf_init + helpers alone are 976 B of the 1 KB window).
 * Built by fw/build_overlay.sh into a
 * <=1024 B image for flash 0x0C4800.
 *
 * pf_init is not copied here: this file includes
 * profile_flash.c (without PF_INIT_IN_OVERLAY) and the payload
 * link gc-sections everything except pf_init and its helpers.
 * The imem firmware build defines PF_INIT_IN_OVERLAY so only
 * one copy exists on the chip, in this payload. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "profile_flash.c"
#endif

__attribute__((section(".text.entry")))
int overlay_boot_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_PF_INIT)
        return pf_init(c->pf, c->ops, PF_BASE_ADDR, PF_SECTORS)
               ? 1 : 0;
#endif
    (void)c;
    return -1;
}
