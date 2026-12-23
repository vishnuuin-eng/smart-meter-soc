/* MISSION013 GET overlay host test: direct-hook semantics,
 * fail-closed temporary-failure (no hook / loader -1), resident
 * GET-next, mixed with-list profile-buffer yield, corrupt
 * overlay state bounds, and GET-slot image CRC rejection.
 * Build (from pga_fw/): gcc -std=c99 -Wall -Wextra -O1
 *   -DOVERLAY_HOST_TEST -I fw/src fw/tests/get_overlay_test.c
 *   fw/src/dlms_hdlc.c fw/src/dlms_get.c fw/src/dlms_block.c
 *   fw/src/dlms_model.c fw/src/dlms_profile.c
 *   fw/src/profile_flash.c fw/src/dlms_crypto.c fw/src/overlay.c
 *   -o /tmp/get_overlay_test && /tmp/get_overlay_test */
#include <stdio.h>
#include <string.h>
#include "dlms_hdlc.h"
#include "dlms_block.h"
#include "dlms_get.h"
#include "overlay.h"

uint8_t overlay_host_buf[OVERLAY_MAX];
static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

static uint16_t tcrc(const uint8_t *p, int n)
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
static int tframe(uint8_t *out, const uint8_t *info, int ilen)
{
    int flen = 5 + 2 + ilen + 2, n = 0;
    out[n++] = 0x7E; out[n++] = (uint8_t)(0xA0 | (flen >> 8));
    out[n++] = (uint8_t)flen; out[n++] = 0x03; out[n++] = 0x21;
    out[n++] = 0x10;
    uint16_t h = tcrc(out + 1, 5);
    out[n++] = (uint8_t)h; out[n++] = (uint8_t)(h >> 8);
    memcpy(out + n, info, (size_t)ilen); n += ilen;
    uint16_t f = tcrc(out + 1, n - 1);
    out[n++] = (uint8_t)f; out[n++] = (uint8_t)(f >> 8);
    out[n++] = 0x7E;
    return n;
}

static dlms_hdlc_t h;
static dlms_objects_t obj;
static dlms_profile_t prof;
static uint8_t tx[DLMS_MAX_FRAME];
static int feed(const uint8_t *frame, int n)
{
    int r = 0;
    for (int i = 0; i < n; i++) {
        int k = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (k) r = k;
    }
    return r;
}
static void setup(void)
{
    dlms_init(&obj);
    obj.active_import = 12345;
    dlms_profile_init(&prof, 900);
    dlms_hdlc_init(&h);
    h.profile = &prof;
    h.blk_hook = dlms_blk_hook_direct;
    h.get_hook = dlms_get_hook_direct;
}
/* APDU starts at tx+11 (flag fmt len dest src ctrl HCS LLC). */
static const uint8_t get_normal[] = {0xE6,0xE6,0x00, 0xC0,0x01,0x41,
    0,3, 1,0,1,8,0,255, 2,0};
static const uint8_t get_list_mixed[] = {0xE6,0xE6,0x00, 0xC0,0x03,0x42,2,
    0,3, 1,0,1,8,0,255, 2,0,          /* energy register */
    0,7, 1,0,99,1,0,255, 2,0};        /* profile buffer (empty) */
static const uint8_t get_next[] = {0xE6,0xE6,0x00, 0xC0,0x02,0x43,
    0,0,0,1};

static int32_t hook_unavailable(void *ctx, dlms_hdlc_t *hh,
    const dlms_objects_t *o, uint8_t op, const uint8_t *a,
    uint16_t al, uint8_t *r, uint16_t cap, void *st)
{
    (void)ctx; (void)hh; (void)o; (void)op; (void)a; (void)al;
    (void)r; (void)cap; (void)st;
    return -1;  /* loader failure simulation */
}
static int32_t hook_corrupt_state(void *ctx, dlms_hdlc_t *hh,
    const dlms_objects_t *o, uint8_t op, const uint8_t *a,
    uint16_t al, uint8_t *r, uint16_t cap, void *st_)
{
    (void)ctx; (void)hh; (void)o; (void)a; (void)al; (void)r; (void)cap;
    dlms_get_state_t *st = (dlms_get_state_t *)st_;
    if (op == DLMS_GET_OP_MAIN) {
        st->off = 999; st->dlen = 10; st->n = 3;
        return DLMS_GET_YIELD_ONE;
    }
    return 0;
}

/* fake flash for overlay_load integrity checks */
static uint8_t flash[0x0CE000];
static bool rd(void *ctx, uint32_t a, uint8_t *b, uint32_t n)
{ (void)ctx; memcpy(b, flash + a, n); return true; }
static void put32(uint8_t *p, uint32_t v)
{ p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24; }

int main(void)
{
    uint8_t frame[DLMS_MAX_FRAME];
    int n;

    setup();
    n = feed(frame, tframe(frame, get_normal, sizeof get_normal));
    CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x01 && tx[14] == 0x00 &&
          tx[15] == 0x06 && tx[19] == 0x39,
          "direct GET normal energy 12345");

    setup();
    n = feed(frame, tframe(frame, get_list_mixed, sizeof get_list_mixed));
    /* C4 03 42 02 | 00 06 00003039 | 00 01 00 (empty profile) */
    CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x03 && tx[14] == 2 &&
          tx[15] == 0x00 && tx[16] == 0x06 && tx[21] == 0x00 &&
          tx[22] == 0x01 && tx[23] == 0x00,
          "mixed with-list register+profile-buffer yield");

    setup(); h.get_hook = 0;
    n = feed(frame, tframe(frame, get_normal, sizeof get_normal));
    CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x01 && tx[14] == 0x01 &&
          tx[15] == 2, "no GET hook -> temporary-failure normal");

    setup(); h.get_hook = 0;
    n = feed(frame, tframe(frame, get_list_mixed, sizeof get_list_mixed));
    CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x03 && tx[14] == 2 &&
          tx[15] == 0x01 && tx[16] == 2 && tx[17] == 0x01 && tx[18] == 2,
          "no GET hook -> temporary-failure with-list");

    setup(); h.get_hook = hook_unavailable;
    n = feed(frame, tframe(frame, get_normal, sizeof get_normal));
    CHECK(n > 0 && tx[14] == 0x01 && tx[15] == 2,
          "loader -1 -> temporary-failure");

    setup(); h.get_hook = 0;
    n = feed(frame, tframe(frame, get_next, sizeof get_next));
    CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x02 && tx[19] == 0x01 &&
          tx[20] == 16, "GET-next resident without GET overlay -> error 16");

    setup(); h.get_hook = hook_corrupt_state;
    n = feed(frame, tframe(frame, get_normal, sizeof get_normal));
    CHECK(n == 0, "corrupt overlay state offsets -> drop, no OOB");

    /* GET slot image integrity: valid loads, corrupt CRC rejects */
    pf_ops_t ops = { rd, NULL, NULL, NULL };
    const uint8_t payload[] = {0x82,0x80,0x13,0x00,0xAA,0xBB};
    uint8_t *hdr = flash + OVERLAY_SLOT_GET_MAIN;
    memcpy(hdr, "OVL1", 4); put32(hdr + 4, sizeof payload);
    put32(hdr + 8, overlay_crc32(payload, sizeof payload));
    put32(hdr + 12, 0);
    memcpy(hdr + OVERLAY_HDR, payload, sizeof payload);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_GET_MAIN) != NULL,
          "GET_MAIN slot valid image loads");
    flash[OVERLAY_SLOT_GET_MAIN + OVERLAY_HDR] ^= 0xFF;
    CHECK(overlay_load(&ops, OVERLAY_SLOT_GET_MAIN) == NULL,
          "GET_MAIN slot corrupt payload rejected (CRC)");
    hdr = flash + OVERLAY_SLOT_GET_ONE;
    memcpy(hdr, "OVL1", 4); put32(hdr + 4, OVERLAY_MAX + 1);
    put32(hdr + 8, 0); put32(hdr + 12, 0);
    CHECK(overlay_load(&ops, OVERLAY_SLOT_GET_ONE) == NULL,
          "GET_ONE slot oversize rejected");

    printf(errors ? "get_overlay_test FAIL (%d)\n"
                  : "get_overlay_test PASS\n", errors);
    return errors != 0;
}
