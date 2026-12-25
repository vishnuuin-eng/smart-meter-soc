/* M085 SET+LCD leaf slot: production overlay_dlms.c verbatim
 * plus local dlms_clock_set copy (production main.c) so the
 * resident copy can gc out. Wrapper installs it in ctx. */
#include "ctx085.h"
#include "rtc_regs.h"
static void clock_set085(const uint8_t dt[12])
{
    RTC32(R_YEAR)    = (((uint32_t)dt[0] << 8) | dt[1]) - 2024u;
    RTC32(R_MONTH)   = dt[2];
    RTC32(R_DAYS)    = dt[3];
    RTC32(R_HOURS)   = dt[5];
    RTC32(R_MINUTES) = dt[6];
    RTC32(R_SECONDS) = dt[7];
}
#include "overlay_dlms.c"
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    c->o.clock_set = clock_set085;
    return overlay_dlms_entry(&c->o);
}
