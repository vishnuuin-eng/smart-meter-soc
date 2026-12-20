/* Overlay payload (5be): DLMS SET-normal + boot TRNG reseed +
 * LCD readout, running from dmem 0x4C00 (see overlay_dlms.h).
 * Built by fw/build_overlay.sh into a <=1024 B image for flash
 * 0x0C4000; host-tested by fw/overlay_dlms_test.c.
 *
 * SET scope (deliberately small, same style as GET in 5y):
 * SET-request normal (C1 01) only; SET-with-list and glo-SET
 * (ciphering associations) are not implemented and the frame is
 * dropped, documented in fw/SET_RESULTS.md. Writable objects:
 *   0.0.1.0.0.255 class 8 attr 2  clock date-time (octet-string)
 *   1.0.99.1.0.255 class 7 attr 4 capture_period (double-long-
 *                                 unsigned seconds)
 * Everything else: read-write-denied / object-undefined /
 * object-class-inconsistent / type-unmatched / other-reason,
 * mirroring the GET error codes. Association gating (established
 * non-ciphering association, or legacy public mode) is done by
 * the imem dispatcher in dlms_hdlc.c before this payload runs,
 * exactly like plain GET. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
#include "trng_regs.h"
#include "lcd_regs.h"
#endif

/* ---- SET-normal ---- */

/* cap is not checked: the imem dispatcher always passes
 * DLMS_MAX_FRAME-19 = 157 B, the response is 4 B. */
static uint16_t set_resp(uint8_t *resp, uint8_t invoke, uint8_t result)
{
    resp[0] = 0xC5u; resp[1] = 0x01u; resp[2] = invoke; resp[3] = result;
    return 4u;
}

/* Validate a COSEM date-time for the RTC (years since 2024 in
 * hardware, packed_ts ceiling 2087 in the profile log). All
 * fields must be specified: a partial clock set (0xFF wildcards)
 * is rejected rather than guessed. Weekday/deviation/status are
 * ignored on write, as in most meter clock objects. */
static int datetime_valid(const uint8_t *dt)
{
    uint32_t year = ((uint32_t)dt[0] << 8) | dt[1];
    uint32_t mon = dt[2], day = dt[3];
    /* .rodata table is fine here: payload runs from dmem, which
     * is data-readable (unlike imem ROM). */
    static const uint8_t mdays[12] =
        {31,28,31,30,31,30,31,31,30,31,30,31};
    if (year < 2024u || year > 2087u) return 0;
    if (mon < 1u || mon > 12u) return 0;
    uint32_t maxd = mdays[mon - 1u];
    if (mon == 2u && (year & 3u) == 0u) maxd = 29u; /* 2024..2087:
        leap iff year%4==0 (2100 out of range, 2000 below it) */
    if (day < 1u || day > maxd) return 0;
    if (dt[5] > 23u || dt[6] > 59u || dt[7] > 59u) return 0;
    if (dt[8] > 99u && dt[8] != 0xFFu) return 0;   /* hundredths */
    return 1;
}

static uint16_t handle_set(overlay_ctx_t *c)
{
    const uint8_t *a = c->apdu;
    /* C1 01 invoke class(2) obis(6) attr access value... */
    if (c->alen < 13u || a[0] != 0xC1u || a[1] != 0x01u) return 0;
    uint8_t invoke = a[2];
    uint16_t class_id = (uint16_t)((a[3] << 8) | a[4]);
    uint32_t cde = ((uint32_t)a[7] << 16) | ((uint32_t)a[8] << 8) | a[9];
    uint8_t attr = a[11];
    const uint8_t *v = a + 13;
    uint16_t vlen = (uint16_t)(c->alen - 13u);
    if (a[12] != 0u)  /* selective access on SET: unsupported */
        return set_resp(c->resp, invoke, 250u);

    if (a[5] == 0u && a[6] == 0u && cde == 0x010000u && a[10] == 255u) {
        /* 0.0.1.0.0.255 clock */
        if (class_id != 8u)
            return set_resp(c->resp, invoke, 9u);
        if (attr != 2u)
            return set_resp(c->resp, invoke, 3u);
        if (vlen != 14u || v[0] != 9u || v[1] != 12u)
            return set_resp(c->resp, invoke, 12u);
        if (!datetime_valid(v + 2))
            return set_resp(c->resp, invoke, 250u);
        if (c->clock_set) c->clock_set(v + 2);
        return set_resp(c->resp, invoke, 0u);
    }
    if (a[5] == 1u && a[6] == 0u && cde == 0x630100u && a[10] == 255u) {
        /* 1.0.99.1.0.255 load profile */
        if (class_id != 7u)
            return set_resp(c->resp, invoke, 9u);
        if (attr != 4u)   /* buffer/capture_objects/... read-only */
            return set_resp(c->resp, invoke, 3u);
        if (vlen != 5u || v[0] != 6u)
            return set_resp(c->resp, invoke, 12u);
        uint32_t period = ((uint32_t)v[1] << 24) | ((uint32_t)v[2] << 16)
                        | ((uint32_t)v[3] << 8) | v[4];
        /* Capture alignment is minute-of-day based (5ad): period
         * must be whole minutes dividing a day. */
        if (period < 60u || period > 86400u || period % 60u != 0u ||
            86400u % period != 0u)
            return set_resp(c->resp, invoke, 250u);
        if (c->profile) c->profile->period_s = period;
        return set_resp(c->resp, invoke, 0u);
    }
    return set_resp(c->resp, invoke, 4u); /* object-undefined */
}

/* ---- payload entry (slot DLMS) ---- */

__attribute__((section(".text.entry")))
int overlay_dlms_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
    if (c->kind == OVERLAY_KIND_SET)
        return (int)handle_set(c);
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_TRNG) {
        uint8_t entropy[16];
        int ok = trng_collect(entropy, 16) ? 1 : 0;
        if (ok && c->reseed) c->reseed(entropy);
        for (int i = 0; i < 16; i++) entropy[i] = 0;
        return ok;
    }
    if (c->kind == OVERLAY_KIND_LCD) {
        lcd_show_u32(0u, c->lcd_value, 8u);
        return 1;
    }
#endif
    return -1;
}
