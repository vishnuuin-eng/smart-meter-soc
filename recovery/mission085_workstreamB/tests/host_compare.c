/* M085 host comparison: production dlms_hdlc_feed vs candidate
 * resident dispatch + leaf slots (in-process slot simulation).
 * Same frames, same initial state; tx bytes compared per step.
 * BLK phase slots simulated via production dlms_blk_hook_direct
 * with staged ctx fields (phase code itself is production
 * dlms_block.c in both). SPI/MMIO slots not exercised. */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "dlms_hdlc.h"
#include "dlms_block.h"
#include "ctx085.h"


int entry_get(void *), entry_profile(void *), entry_frame(void *),
    entry_assoc(void *), entry_crypto(void *), entry_set(void *);
uint16_t feed085(dlms_hdlc_t *, const dlms_objects_t *, uint8_t,
                 uint8_t *);
int overlay_dlms_entry(void *); /* production SET payload */

ctx085_t g_ctx085;
static uint8_t stage[DLMS_MAX_FRAME];
static int slot_loads[16];

int res_overlay_run(uint32_t slot, uint8_t kind)
{
    g_ctx085.o.kind = kind;
    if (slot < 16) slot_loads[slot]++;
    switch (slot) {
    case SLOT085_GET: return entry_get(&g_ctx085);
    case SLOT085_PROFILE: return entry_profile(&g_ctx085);
    case SLOT085_FRAME: return entry_frame(&g_ctx085);
    case SLOT085_ASSOC: return entry_assoc(&g_ctx085);
    case SLOT085_CRYPTO: return entry_crypto(&g_ctx085);
    case SLOT085_SET: return entry_set(&g_ctx085);
    case SLOT085_BLK_PARSE: case SLOT085_BLK_COUNT:
    case SLOT085_BLK_FETCH: case SLOT085_BLK_LAST4:
    case SLOT085_BLK_ENCODE: {
        /* staged blk_op -> production direct phase dispatch */
        uint8_t op = g_ctx085.blk_req_op;
        return (int)dlms_blk_hook_direct(
            0, g_ctx085.o.hdlc, op, g_ctx085.blk_desc,
            g_ctx085.blk_desc_len, g_ctx085.blk_req_invoke,
            g_ctx085.blk_req_arg, g_ctx085.blk_req_arg2,
            g_ctx085.blk_req_resp, g_ctx085.blk_cap,
            g_ctx085.o.blk_staging);
    }
    default: return -1;
    }
}

/* production set/aare hooks */
static uint16_t prod_set_hook(void *u, const uint8_t *apdu,
                              uint16_t alen, uint8_t *resp,
                              uint16_t cap);
static dlms_profile_t *g_prof_ptr;
static void clock_set_rec(const uint8_t dt[12])
{ (void)dt; }
static overlay_ctx_t prod_ctx;
static uint16_t prod_set_hook(void *u, const uint8_t *apdu,
                              uint16_t alen, uint8_t *resp,
                              uint16_t cap)
{
    (void)u;
    prod_ctx.kind = OVERLAY_KIND_SET;
    prod_ctx.apdu = apdu; prod_ctx.alen = alen;
    prod_ctx.resp = resp; prod_ctx.cap = cap;
    prod_ctx.clock_set = clock_set_rec;
    prod_ctx.profile = g_prof_ptr;
    int n = overlay_dlms_entry(&prod_ctx);
    return n > 0 ? (uint16_t)n : 0;
}
uint16_t dlms_build_aare(dlms_hdlc_t *, uint8_t *, int, uint8_t,
                         uint8_t, int);
static uint16_t prod_aare_hook(void *u, dlms_hdlc_t *h,
                               uint8_t *resp, int acc, uint8_t diag,
                               uint8_t ctxid, int stoc)
{ (void)u; return dlms_build_aare(h, resp, acc, diag, ctxid, stoc); }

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
static int tframe(uint8_t *out, uint8_t ctrl, const uint8_t *info,
                  int ilen)
{
    int flen = 5 + (ilen ? 2 : 0) + ilen + 2, n = 0;
    out[n++] = 0x7E; out[n++] = (uint8_t)(0xA0 | (flen >> 8));
    out[n++] = (uint8_t)flen; out[n++] = 0x03; out[n++] = 0x21;
    out[n++] = ctrl;
    if (ilen) {
        uint16_t h = tcrc(out + 1, 5);
        out[n++] = (uint8_t)h; out[n++] = (uint8_t)(h >> 8);
        memcpy(out + n, info, ilen); n += ilen;
    }
    uint16_t f = tcrc(out + 1, n - 1);
    out[n++] = (uint8_t)f; out[n++] = (uint8_t)(f >> 8);
    out[n++] = 0x7E;
    return n;
}
static void clock_fn(uint8_t out[12])
{
    static const uint8_t t[12] =
        {0x07,0xEA,12,18,5,7,18,14,0,0x80,0x00,0x00};
    memcpy(out, t, 12);
}

typedef struct {
    dlms_objects_t obj;
    dlms_hdlc_t h;
    dlms_profile_t prof;
    dlms_assoc_cfg_t assoc;
    uint8_t tx[DLMS_MAX_FRAME];
} side_t;
static side_t P, C;
static int errors, step_no;

static void setup(side_t *s, int candidate)
{
    memset(s, 0, sizeof *s);
    dlms_init(&s->obj);
    dlms_hdlc_init(&s->h);
    s->h.clock_fn = clock_fn;
    dlms_profile_init(&s->prof, 1800);
    s->h.profile = &s->prof;
    s->obj.active_import = 12345;
    s->obj.vrms_mv = 230000;
    s->obj.irms_ma = 10000;
    s->obj.freq_cHz = 5000;
    /* 3 profile entries in SRAM ring */
    for (int i = 0; i < 3; i++) {
        s->prof.ring[i].packed_ts = 1000 + i;
        s->prof.ring[i].energy = 100 + i;
        s->prof.ring[i].vrms_dv = 2300;
        s->prof.ring[i].irms_ma = 10000;
        s->prof.ring[i].freq_chz = 5000;
    }
    s->prof.head = 3;
    s->prof.in_use = 3;
    s->prof.captures = 3;
    s->assoc.allow_no_auth = 1;
    s->h.assoc = &s->assoc;
    if (!candidate) {
        s->h.blk_hook = dlms_blk_hook_direct;
        s->h.set_hook = prod_set_hook;
        s->h.aare_hook = prod_aare_hook;
        g_prof_ptr = &s->prof;
    }
}
static int feed_side(side_t *s, int candidate,
                     const uint8_t *frame, int n)
{
    int r = 0;
    memset(s->tx, 0, sizeof s->tx);
    for (int i = 0; i < n; i++) {
        int k = candidate
            ? feed085(&s->h, &s->obj, frame[i], s->tx)
            : dlms_hdlc_feed(&s->h, &s->obj, frame[i], s->tx);
        if (k) r = k;
    }
    return r;
}
static void step(const char *name, const uint8_t *frame, int n)
{
    step_no++;
    int rp = feed_side(&P, 0, frame, n);
    /* candidate ctx points at candidate side state */
    g_ctx085.o.hdlc = &C.h;
    g_ctx085.o.dlms = &C.obj;
    g_ctx085.o.profile = &C.prof;
    g_ctx085.assoc_cfg = &C.assoc;
    int rc = feed_side(&C, 1, frame, n);
    int ok = rp == rc && (rp == 0 || memcmp(P.tx, C.tx, rp) == 0)
             && P.h.ns == C.h.ns
             && P.h.assoc_state == C.h.assoc_state
             && P.h.blk_next_no == C.h.blk_next_no;
    printf("%s step %d %s (prod %d B, cand %d B)\n",
           ok ? "ok  " : "FAIL", step_no, name, rp, rc);
    if (!ok) {
        errors++;
        printf("  prod:"); for (int i = 0; i < rp; i++)
            printf(" %02X", P.tx[i]);
        printf("\n  cand:"); for (int i = 0; i < rc; i++)
            printf(" %02X", C.tx[i]);
        printf("\n");
    }
}
static int apdu_frame(uint8_t *out, uint8_t ns,
                      const uint8_t *apdu, int alen)
{
    uint8_t info[180];
    info[0] = 0xE6; info[1] = 0xE6; info[2] = 0;
    memcpy(info + 3, apdu, alen);
    return tframe(out, (uint8_t)(0x10 | (ns << 1)), info,
                  alen + 3);
}
int main(void)
{
    uint8_t frame[256];
    setup(&P, 0);
    setup(&C, 1);
    memset(&g_ctx085, 0, sizeof g_ctx085);
    g_ctx085.stage = stage;

    static const uint8_t snrm[] =
        {0x7E,0xA0,0x07,0x03,0x21,0x93,0x0F,0x01,0x7E};
    step("SNRM", snrm, sizeof snrm);

    /* AARQ no-auth, context LN: minimal valid per handle_aarq
     * (fields A1 context OID, BE user-info initiate) */
    static const uint8_t aarq[] = {
        0x60, 0x1D,
        0xA1, 0x09, 0x06, 0x07, 0x60, 0x85, 0x74, 0x05, 0x08,
        0x01, 0x01,
        0xBE, 0x10, 0x04, 0x0E, 0x01, 0x00, 0x00, 0x00, 0x06,
        0x5F, 0x1F, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00 };
    step("AARQ no-auth", frame,
         apdu_frame(frame, 0, aarq, sizeof aarq));

    static const uint8_t get_e[] = {0xC0,0x01,0x41,0x00,0x03,
        1,0,1,8,0,255,2,0};
    step("GET energy", frame,
         apdu_frame(frame, 1, get_e, sizeof get_e));
    static const uint8_t get_clk[] = {0xC0,0x01,0x42,0x00,0x08,
        0,0,1,0,0,255,2,0};
    step("GET clock", frame,
         apdu_frame(frame, 2, get_clk, sizeof get_clk));
    static const uint8_t get_prof7[] = {0xC0,0x01,0x43,0x00,0x07,
        1,0,99,1,0,255,7,0};
    step("GET profile entries_in_use", frame,
         apdu_frame(frame, 3, get_prof7, sizeof get_prof7));
    static const uint8_t get_profbuf[] = {0xC0,0x01,0x44,0x00,0x07,
        1,0,99,1,0,255,2,0};
    step("GET profile buffer (block path)", frame,
         apdu_frame(frame, 4, get_profbuf, sizeof get_profbuf));
    static const uint8_t get_next[] = {0xC0,0x02,0x45,0,0,0,2};
    step("GET-next (none/wrong)", frame,
         apdu_frame(frame, 5, get_next, sizeof get_next));
    /* with-list: energy + profile buffer truncated */
    static const uint8_t get_list[] = {0xC0,0x03,0x46,0x02,
        0x00,0x03,1,0,1,8,0,255,2,0,
        0x00,0x07,1,0,99,1,0,255,2,0};
    step("GET with-list mixed profile", frame,
         apdu_frame(frame, 6, get_list, sizeof get_list));
    /* SET capture_period 900 */
    static const uint8_t set_period[] = {0xC1,0x01,0x47,0x00,0x07,
        1,0,99,1,0,255,4,0, 0x06,0,0,0x03,0x84};
    step("SET capture_period", frame,
         apdu_frame(frame, 7, set_period, sizeof set_period));
    printf("period prod=%u cand=%u\n", P.prof.period_s,
           C.prof.period_s);
    if (P.prof.period_s != C.prof.period_s) errors++;
    /* RLRQ */
    static const uint8_t rlrq[] = {0x62,0x03,0x80,0x01,0x00};
    step("RLRQ", frame, apdu_frame(frame, 0, rlrq, sizeof rlrq));
    /* bad FCS: corrupt last FCS byte of GET energy frame */
    int n = apdu_frame(frame, 1, get_e, sizeof get_e);
    frame[n - 2] ^= 0xFF;
    step("bad FCS drop", frame, n);
    /* plain GET after RLRQ with assoc configured: gated drop */
    step("GET gated after RLRQ", frame,
         apdu_frame(frame, 2, get_e, sizeof get_e));

    printf("slot calls:");
    for (int i = 1; i < 16; i++)
        if (slot_loads[i]) printf(" %d:%d", i, slot_loads[i]);
    printf("\n%s (%d errors)\n", errors ? "FAIL" : "PASS", errors);
    return errors ? 1 : 0;
}
