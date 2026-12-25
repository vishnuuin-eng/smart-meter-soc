/* M085 PF leaf slot: pf_init + pf_append + flush cadence.
 * Production profile_flash.c full; SPI driver duplicated
 * in-slot, ops pointers re-init at entry. Mailbox PF_STAT/
 * PF_COUNT updates as production main.c. */
#include "ctx085.h"
#include "profile_flash.c"
#include "dlms_profile.c"
#include "spi_flash.c"
#include "lib.c"
#define MAILBOX085 ((volatile uint32_t *)0x4000u)
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    spi_flash_ops_init((pf_ops_t *)c->o.ops);
    if (c->o.kind == OVERLAY_KIND_PF_INIT) {
        if (pf_init(c->o.pf, c->o.ops, PF_BASE_ADDR, PF_SECTORS)) {
            MAILBOX085[27] = 1u;              /* MB_PF_STAT */
            MAILBOX085[26] = pf_count(c->o.pf); /* MB_PF_COUNT */
            return 1;
        }
        MAILBOX085[27] = 3u;
        return 0;
    }
    if (c->o.kind == OVERLAY_KIND_PF_APPEND)
        return pf_append(c->o.pf, c->o.entry) ? 1 : 0;
    if (c->o.kind == KIND085_PF_FLUSH_CHECK) {
        /* Production main-loop flush while loop verbatim. */
        while (c->o.pf->ready &&
               *c->pf_flushed < c->o.profile->captures) {
            uint32_t lag = c->o.profile->captures - *c->pf_flushed;
            const dlms_profile_entry_t *e =
                dlms_profile_get(c->o.profile,
                    (uint16_t)(c->o.profile->in_use - lag));
            if (e && pf_append(c->o.pf, e))
                MAILBOX085[26] = pf_count(c->o.pf);
            else
                MAILBOX085[27] = 3u;
            (*c->pf_flushed)++;
        }
        return 1;
    }
    return -1;
}
