/* Host test for overlay SET payload + dlms_hdlc set_hook gating
 * (5be). The payload entry is called directly (host build,
 * OVERLAY_PAYLOAD_HOST: TRNG/LCD MMIO kinds compiled out), and
 * end-to-end through HDLC frames with the hook wired the same
 * way main.c wires it (minus the flash loader).
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -DOVERLAY_PAYLOAD_HOST \
 *       -o /tmp/overlay_dlms_test fw/overlay_dlms_test.c \
 *       fw/overlay_dlms.c fw/dlms_hdlc.c fw/dlms_model.c \
 *       fw/dlms_profile.c fw/profile_flash.c fw/dlms_crypto.c
 *   /tmp/overlay_dlms_test */
#include <stdio.h>
#include <string.h>
#include "overlay_dlms.h"
#include "dlms_hdlc.h"

static int fails;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL %s\n", m); fails++; } \
                         else printf("ok %s\n", m); } while (0)

static uint8_t got_dt[12];
static int clock_set_calls;
static void clock_set(const uint8_t dt[12])
{ memcpy(got_dt, dt, 12); clock_set_calls++; }

static dlms_profile_t profile;
static overlay_ctx_t ctx;
static uint8_t resp[64];

static int run_set(const uint8_t *apdu, uint16_t alen)
{
    memset(&ctx, 0, sizeof ctx);
    ctx.kind = OVERLAY_KIND_SET;
    ctx.apdu = apdu; ctx.alen = alen;
    ctx.resp = resp; ctx.cap = sizeof resp;
    ctx.clock_set = clock_set;
    ctx.profile = &profile;
    return overlay_dlms_entry(&ctx);
}

/* SET-normal builder: class, obis, attr, value bytes. */
static int set_apdu(uint8_t *out, uint8_t invoke, uint16_t class_id,
                    const uint8_t obis[6], uint8_t attr,
                    const uint8_t *val, int vlen)
{
    out[0] = 0xC1; out[1] = 0x01; out[2] = invoke;
    out[3] = (uint8_t)(class_id >> 8); out[4] = (uint8_t)class_id;
    memcpy(out + 5, obis, 6);
    out[11] = attr; out[12] = 0;
    memcpy(out + 13, val, (size_t)vlen);
    return 13 + vlen;
}

static const uint8_t OBIS_CLOCK[6] = {0,0,1,0,0,255};
static const uint8_t OBIS_PROFILE[6] = {1,0,99,1,0,255};

int main(void)
{
    uint8_t apdu[64];
    dlms_profile_init(&profile, 1800);

    /* clock SET: 2026-12-20 Sun 14:40:00 */
    const uint8_t dtval[14] = {9,12, 0x07,0xEA,12,20,7,14,40,0,0,
                               0x80,0x00,0x00};
    int n = set_apdu(apdu, 0x41, 8, OBIS_CLOCK, 2, dtval, 14);
    CHECK(run_set(apdu, (uint16_t)n) == 4 &&
          resp[0] == 0xC5 && resp[1] == 0x01 && resp[2] == 0x41 &&
          resp[3] == 0, "clock SET success response");
    CHECK(clock_set_calls == 1 && memcmp(got_dt, dtval + 2, 12) == 0,
          "clock_set received exact date-time");

    /* invalid dates rejected, clock not touched */
    static const struct { uint8_t dt[12]; const char *msg; } bad[] = {
        {{0x07,0xEA,2,30,0,0,0,0,0,0x80,0,0}, "Feb 30 rejected"},
        {{0x07,0xE7,2,29,0,0,0,0,0,0x80,0,0}, "2023-02-29 rejected (range)"},
        {{0x07,0xE8,2,29,0,0,0,0,0,0x80,0,0}, "2024-02-29 ok is separate"},
        {{0x07,0xEA,13,1,0,0,0,0,0,0x80,0,0}, "month 13 rejected"},
        {{0x07,0xEA,12,20,0,24,0,0,0,0x80,0,0}, "hour 24 rejected"},
        {{0x07,0xEA,0xFF,20,0,0,0,0,0,0x80,0,0}, "wildcard month rejected"},
        {{0x08,0x28,1,1,0,0,0,0,0,0x80,0,0}, "year 2088 rejected"},
    };
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        uint8_t v[14] = {9,12};
        memcpy(v + 2, bad[i].dt, 12);
        int before = clock_set_calls;
        n = set_apdu(apdu, 1, 8, OBIS_CLOCK, 2, v, 14);
        int r = run_set(apdu, (uint16_t)n);
        if (i == 2) {   /* 2024-02-29 leap day: must succeed */
            CHECK(r == 4 && resp[3] == 0 && clock_set_calls == before + 1,
                  bad[i].msg);
        } else {
            CHECK(r == 4 && resp[3] == 250 && clock_set_calls == before,
                  bad[i].msg);
        }
    }

    /* wrong type / attr / class / object */
    const uint8_t u32val[5] = {6, 0, 0, 0x07, 0x08};   /* 1800 */
    n = set_apdu(apdu, 2, 8, OBIS_CLOCK, 2, u32val, 5);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 12,
          "clock SET wrong A-XDR type -> 12");
    n = set_apdu(apdu, 2, 8, OBIS_CLOCK, 1, dtval, 14);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 3,
          "clock attr1 SET -> read-write-denied");
    n = set_apdu(apdu, 2, 3, OBIS_CLOCK, 2, dtval, 14);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 9,
          "clock wrong class -> 9");
    const uint8_t obis_energy[6] = {1,0,1,8,0,255};
    n = set_apdu(apdu, 2, 3, obis_energy, 2, u32val, 5);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 4,
          "energy register SET -> object-undefined (read-only)");

    /* capture_period SET */
    const uint8_t period900[5] = {6, 0, 0, 0x03, 0x84};
    n = set_apdu(apdu, 3, 7, OBIS_PROFILE, 4, period900, 5);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 0 &&
          profile.period_s == 900, "capture_period SET 900 s");
    static const uint32_t bad_periods[] = {0, 59, 90, 1000, 86401, 172800};
    for (unsigned i = 0; i < sizeof bad_periods / sizeof bad_periods[0]; i++) {
        uint32_t p = bad_periods[i];
        uint8_t v[5] = {6, (uint8_t)(p >> 24), (uint8_t)(p >> 16),
                        (uint8_t)(p >> 8), (uint8_t)p};
        n = set_apdu(apdu, 3, 7, OBIS_PROFILE, 4, v, 5);
        CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 250 &&
              profile.period_s == 900, "bad capture_period rejected");
    }
    n = set_apdu(apdu, 3, 7, OBIS_PROFILE, 2, period900, 5);
    CHECK(run_set(apdu, (uint16_t)n) == 4 && resp[3] == 3,
          "profile buffer SET -> read-write-denied");

    /* malformed / unsupported subtypes drop */
    apdu[0] = 0xC1; apdu[1] = 0x03; apdu[2] = 1;   /* with-list */
    CHECK(run_set(apdu, 13) == 0, "SET-with-list dropped");
    CHECK(run_set(apdu, 5) == 0, "truncated SET dropped");

    /* ---- end-to-end through HDLC + set_hook gating ---- */
    static dlms_hdlc_t h;
    static dlms_objects_t obj;
    static uint8_t tx[DLMS_MAX_FRAME];
    dlms_init(&obj);
    dlms_hdlc_init(&h);
    /* hook = direct payload call, as main.c does via overlay */
    extern uint16_t test_hook(void *, const uint8_t *, uint16_t,
                              uint8_t *, uint16_t);
    h.set_hook = test_hook;

    /* build an HDLC I-frame carrying the clock SET (CRC X-25) */
    n = set_apdu(apdu, 0x42, 8, OBIS_CLOCK, 2, dtval, 14);
    uint8_t frame[64];
    int flen = 5 + 2 + 3 + n + 2, k = 0;
    frame[k++] = 0x7E; frame[k++] = (uint8_t)(0xA0 | (flen >> 8));
    frame[k++] = (uint8_t)flen; frame[k++] = 0x03; frame[k++] = 0x21;
    frame[k++] = 0x10;
    /* HCS/FCS via the same bitwise CRC the host test uses */
    extern uint16_t test_crc(const uint8_t *, int);
    uint16_t hc = test_crc(frame + 1, 5);
    frame[k++] = (uint8_t)hc; frame[k++] = (uint8_t)(hc >> 8);
    frame[k++] = 0xE6; frame[k++] = 0xE6; frame[k++] = 0x00;
    memcpy(frame + k, apdu, (size_t)n); k += n;
    uint16_t fc = test_crc(frame + 1, k - 1);
    frame[k++] = (uint8_t)fc; frame[k++] = (uint8_t)(fc >> 8);
    frame[k++] = 0x7E;

    int before = clock_set_calls, r = 0;
    for (int i = 0; i < k; i++) {
        int m = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (m) r = m;
    }
    /* response info field: LLC E6 E7 00 C5 01 42 00 */
    CHECK(r > 0 && clock_set_calls == before + 1,
          "HDLC SET frame dispatched to hook (legacy public mode)");
    int found = 0;
    for (int i = 0; i + 3 < r; i++)
        if (tx[i] == 0xC5 && tx[i+1] == 0x01 && tx[i+2] == 0x42 &&
            tx[i+3] == 0) found = 1;
    CHECK(found, "HDLC SET response C5 01 invoke 0 on the wire");

    /* association configured but not established: SET dropped,
     * same gating as plain GET */
    static dlms_assoc_cfg_t cfg;
    memset(&cfg, 0, sizeof cfg);
    h.assoc = &cfg; h.assoc_state = 0;
    before = clock_set_calls; r = 0;
    for (int i = 0; i < k; i++) {
        int m = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (m) r = m;
    }
    CHECK(r == 0 && clock_set_calls == before,
          "SET dropped when association not established");

    /* no hook: dropped */
    h.assoc = NULL; h.set_hook = NULL;
    before = clock_set_calls; r = 0;
    for (int i = 0; i < k; i++) {
        int m = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (m) r = m;
    }
    CHECK(r == 0 && clock_set_calls == before,
          "SET dropped with no hook installed");

    printf(fails ? "overlay_dlms_test FAIL (%d)\n"
                 : "overlay_dlms_test PASS\n", fails);
    return fails != 0;
}

uint16_t test_crc(const uint8_t *p, int n)
{
    uint16_t c = 0xFFFFu;
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++)
            c = (c & 1u) ? (uint16_t)((c >> 1) ^ 0x8408u)
                         : (uint16_t)(c >> 1);
    }
    return (uint16_t)~c;
}

uint16_t test_hook(void *unused, const uint8_t *apdu, uint16_t alen,
                   uint8_t *resp_, uint16_t cap)
{
    (void)unused;
    overlay_ctx_t c;
    memset(&c, 0, sizeof c);
    c.kind = OVERLAY_KIND_SET;
    c.apdu = apdu; c.alen = alen; c.resp = resp_; c.cap = cap;
    c.clock_set = clock_set;
    c.profile = &profile;
    int n = overlay_dlms_entry(&c);
    return n > 0 ? (uint16_t)n : 0;
}
