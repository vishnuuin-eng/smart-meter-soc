#!/usr/bin/env python3
"""Generate mission085 candidate sources from production fw/.

Production is read-only here. Extracted ranges are verbatim
production code (line ranges noted in each generated file);
new glue is marked M085. Re-running regenerates src/ exactly.
"""
import pathlib, re, sys
B = pathlib.Path(__file__).resolve().parents[3]  # project/meter
D = pathlib.Path(__file__).resolve().parents[1]
FW, SRC = B / "fw", D / "src"
SRC.mkdir(exist_ok=True)

def lines(name, a, b):  # 1-based inclusive
    ls = (FW / name).read_text().splitlines(True)
    return "".join(ls[a-1:b])

def w(name, text):
    (SRC / name).write_text(text)
    print("wrote", name, len(text))

# ---------------- shared ctx ----------------
w("ctx085_v1.h.txt", """/* M085 candidate partition ABI. Resident 5 KB + 3 KB window.
 * Leaf-slot rule: a slot never calls another slot and never
 * returns into overwritten code. Multi-slot sequences are
 * orchestrated by resident code with APDU staging in dmem
 * (stage[] below), e.g. glo-GET = ASSOC decipher -> GET ->
 * ASSOC cipher. State lives in resident .bss structs reached
 * through this ctx; slots have no .data/.bss (linker ASSERT).
 * Slot ids are overlay2_call ids (flash OVL2_SLOT(n)). */
#ifndef CTX085_H
#define CTX085_H
#include "overlay_dlms.h"   /* overlay_ctx_t + production kinds */
#define SLOT085_GET   1u
#define SLOT085_ASSOC 2u
#define SLOT085_SET   3u
#define SLOT085_SEC   4u
#define SLOT085_PF    5u
#define SLOT085_STATE 6u
#define SLOT085_CRYPTO 7u
#define KIND085_GET     20u
#define KIND085_AARQ    21u
#define KIND085_ACTION  22u
#define KIND085_GLO_DEC 23u
#define KIND085_GLO_ENC 24u
#define KIND085_SEC_INIT 25u
typedef struct {
    overlay_ctx_t o;        /* apdu/resp/cap/alen/hdlc/dlms/sec/
                               ops/pf/entry/profile/clock_set/
                               creep_thresh/blk_arg/blk_arg2 */
    uint8_t *stage;         /* 176 B dmem APDU staging */
    uint16_t stage_len;
} ctx085_t;
#endif
""")

# ---------------- resident HDLC dispatch ----------------
# verbatim: fcs/build2/build (12-62), assoc_clear (548-564),
# frame_apdu (837-853), dlms_hdlc_init (1054-1077),
# feed collector body adapted from 1079-1101, handle skeleton
# adapted from 982-1052 (dispatch targets become slot calls).
hdlc_res = """/* M085 resident HDLC: byte collector + frame dispatch only.
 * fcs/build2/build/assoc_clear/frame_apdu/dlms_hdlc_init are
 * verbatim production fw/dlms_hdlc.c (ranges noted); handle()
 * is the production skeleton with process_get/handle_aarq/
 * handle_action/handle_glo_get/set_hook replaced by leaf-slot
 * calls orchestrated here (APDU staging in ctx->stage).
 * Association gating, FCS/HCS/LLC checks, U/RLRQ handling and
 * fail-closed degradation are production semantics unchanged. */
#include "dlms_hdlc.h"
#include "ctx085.h"
#include "../../mission069_rtlfw/fw/overlay2.h"
extern ctx085_t g_ctx085;
extern int res_overlay_run(uint32_t slot, uint8_t kind);
"""
hdlc_res += r"""
/* M085: run one APDU slot; apdu/resp/cap set by caller.
 * Returns APDU length, 0 = drop, -1 = slot unavailable. */
static int run_apdu(uint32_t slot, uint8_t kind,
                    const uint8_t *apdu, uint16_t alen,
                    uint8_t *resp, uint16_t cap)
{
    g_ctx085.o.apdu = apdu; g_ctx085.o.alen = alen;
    g_ctx085.o.resp = resp; g_ctx085.o.cap = cap;
    return res_overlay_run(slot, kind);
}


/* M085 staged profile: PROFILE slot yields blk_op requests;
 * resident runs the phase slot and resumes. Bound 128 phase
 * loads (worst legitimate datablock/truncated sequence is
 * <32; production loops are bounded by counted totals/cap).
 * Exceeding the bound drops the frame fail-closed. */
static int run_profile085(uint8_t mode, const uint8_t *apdu,
                          uint16_t alen, uint8_t *resp,
                          uint16_t cap)
{
    /* packed nibbles, no .rodata table (production style):
     * slot by op0..6: 10,11,12,12,13,14,14 = 0xEEDCCBA
     * kind by op0..6: 6,7,12,8,9,10,11 = 0xBA98C76 */
    g_ctx085.blk_mode = mode;
    g_ctx085.o.blk_staging = g_ctx085.o.hdlc->blk_staging;
    int n = run_apdu(SLOT085_PROFILE, KIND085_PROFILE_START,
                     apdu, alen, resp, cap);
    for (int i = 0; n == RET085_BLK_REQ && i < 128; i++) {
        uint8_t op = g_ctx085.blk_req_op;
        if (op > 6u) return 0;
        int r = res_overlay_run((0x0EEDCCBAu >> (op * 4u)) & 0xFu,
                                (uint8_t)((0x0BA98C76u >> (op * 4u)) & 0xFu));
        if (r == -1 && op != 0u) {
            /* phase unavailable: production blk_hook -1 paths
             * are handled inside PROFILE via blk_result=-1;
             * res_overlay_run -1 also means slot load failed,
             * which production maps to the same -1. */
        }
        g_ctx085.blk_result = r;
        n = res_overlay_run(SLOT085_PROFILE,
                            KIND085_PROFILE_RESUME);
    }
    return n == RET085_BLK_REQ ? 0 : n;
}
static inline int is_profile_desc(const uint8_t *d)
{
    return d[0] == 0u && d[1] == 7u && d[2] == 1u && d[3] == 0u
        && d[4] == 99u && d[5] == 1u && d[6] == 0u
        && d[7] == 255u;
}
/* GET routing: next/profile-buffer -> PROFILE; else GET slot;
 * with-list containing profile -> per-descriptor reassembly
 * (production process_get list semantics: any descriptor
 * returning 0 drops the whole response). */
static int run_get085(dlms_hdlc_t *h, const uint8_t *apdu,
                      uint16_t alen, uint8_t *resp, uint16_t cap)
{
    (void)h;
    if (alen >= 3u && apdu[1] == 0x02u)
        return run_profile085(MODE085_PROFILE_NEXT, apdu, alen,
                              resp, cap);
    if (alen >= 13u && apdu[1] == 0x01u &&
        is_profile_desc(apdu + 3) && apdu[11] == 2u)
        return run_profile085(MODE085_PROFILE_BLOCK, apdu, alen,
                              resp, cap);
    int n = run_apdu(SLOT085_GET, KIND085_GET, apdu, alen,
                     resp, cap);
    if (n != RET085_NEED_LIST) return n;
    /* stage[0]=count, stage[1+i]=descriptor offsets (GET slot
     * scan). Copy offsets: PROFILE/GET calls reuse stage only
     * for glo, not here, but resp reassembly must not alias. */
    uint8_t count = g_ctx085.stage[0];
    /* stage offsets survive PROFILE/GET_ONE calls (only glo
     * staging overwrites stage, not in list path) */
    if (cap < 4u) return 0;
    resp[0] = 0xC4u; resp[1] = 0x03u; resp[2] = apdu[2];
    resp[3] = count;
    uint16_t k = 4;
    for (uint8_t i = 0; i < count; i++) {
        uint16_t off = g_ctx085.stage[1u + i];
        uint16_t dlen = (i + 1u < count ? g_ctx085.stage[2u + i] : alen)
                        - off;
        int r = is_profile_desc(apdu + off)
            ? run_profile085(MODE085_PROFILE_TRUNC, apdu + off,
                             dlen, resp + k,
                             (uint16_t)(cap - k))
            : run_apdu(SLOT085_GET, KIND085_GET_ONE,
                       apdu + off, dlen, resp + k,
                       (uint16_t)(cap - k));
        if (r <= 0) return 0;
        k = (uint16_t)(k + r);
    }
    return (int)k;
}

/* Resident APDU dispatch between FRAME PARSE and framing.
 * Production handle() dispatch order/gating preserved;
 * FCS/HCS/LLC/U/RLRQ/framing in FRAME slot. */
static inline int frame_apdu085(uint16_t apdu_len)
{
    g_ctx085.o.blk_arg = apdu_len;
    int n = res_overlay_run(SLOT085_FRAME, KIND085_FRAME_APDU);
    return n > 0 ? n : 0;
}
static uint16_t handle085(dlms_hdlc_t *h, const dlms_objects_t *o,
                          uint8_t *tx)
{
    (void)o;
    g_ctx085.tx = tx;
    int pn = res_overlay_run(SLOT085_FRAME, KIND085_FRAME_PARSE);
    if (pn <= 0 || g_ctx085.frame_action == FRAME085_DROP)
        return 0;
    if (g_ctx085.frame_action == FRAME085_TX)
        return g_ctx085.frame_len;
    const uint8_t *apdu = h->buf + g_ctx085.frame_apdu_off;
    uint16_t alen = g_ctx085.frame_apdu_len;
    uint8_t *resp = tx + 19;
    uint16_t cap = (uint16_t)(DLMS_MAX_FRAME - 19u);
    int n;
    if (apdu[0] == 0x60u) {
        n = run_apdu(SLOT085_ASSOC, KIND085_AARQ, apdu, alen,
                     resp, cap);
        return n > 0 ? (uint16_t)frame_apdu085((uint16_t)n) : 0u;
    }
    if (apdu[0] == 0xC3u) {
        n = run_apdu(SLOT085_CRYPTO, KIND085_ACTION, apdu, alen,
                     resp, cap);
        return n > 0 ? (uint16_t)frame_apdu085((uint16_t)n) : 0u;
    }
    if (apdu[0] == 0xC8u) {
        n = run_apdu(SLOT085_CRYPTO, KIND085_GLO_DEC, apdu, alen,
                     resp, cap);
        if (n <= 0) return 0;
        int rn = run_get085(h, g_ctx085.stage, (uint16_t)n,
                            resp,
                            (uint16_t)(DLMS_MAX_FRAME - 48u));
        if (rn <= 0) return 0;
        int clen = run_apdu(SLOT085_CRYPTO, KIND085_GLO_ENC,
                            resp, (uint16_t)rn, resp, cap);
        if (clen <= 0) return 0;
        g_ctx085.o.blk_arg = clen;
        n = res_overlay_run(SLOT085_FRAME, KIND085_FRAME_GLO);
        return n > 0 ? (uint16_t)n : 0u;
    }
    if (apdu[0] != 0xC0u && apdu[0] != 0xC1u) return 0;
    if (h->assoc && (h->assoc_state != 2 || h->assoc_ciphering))
        return 0;
    if (apdu[0] == 0xC0u) {
        n = run_get085(h, apdu, alen, resp, cap);
        return n > 0 ? (uint16_t)frame_apdu085((uint16_t)n) : 0u;
    }
    g_ctx085.o.profile = (dlms_profile_t *)h->profile;
    n = run_apdu(SLOT085_SET, OVERLAY_KIND_SET, apdu, alen,
                 resp, cap);
    if (n > 0) return (uint16_t)frame_apdu085((uint16_t)n);
    if (n == 0) return 0;
    if (cap < 4u || alen < 3u) return 0;
    resp[0] = 0xC5u; resp[1] = 0x01u; resp[2] = apdu[2];
    resp[3] = 2u;
    return (uint16_t)frame_apdu085(4u);
}

/* Production dlms_hdlc_feed collector (1079-1101), handle
 * target replaced by handle085. */
uint16_t dlms_hdlc_feed(dlms_hdlc_t *h, const dlms_objects_t *o,
                        uint8_t byte, uint8_t *tx)
{
    if (!h->in_frame) {
        if (byte == 0x7Eu) { h->in_frame = 1; h->len = 0;
                             h->want = 0; }
        return 0;
    }
    if (h->want && h->len == h->want) {
        h->in_frame = 0;
        if (byte != 0x7Eu) return 0;
        return handle085(h, o, tx);
    }
    if (byte == 0x7Eu && h->len == 0u) return 0;
    if (h->len >= DLMS_MAX_FRAME) { h->in_frame = 0; return 0; }
    h->buf[h->len++] = byte;
    if (h->len == 2u) {
        h->want = (uint16_t)(((h->buf[0] & 0x07u) << 8)
                             | h->buf[1]);
        if (h->want < 7u || h->want > DLMS_MAX_FRAME)
            h->in_frame = 0;
    }
    return 0;
}
"""
w("hdlc_res085.c", hdlc_res)

# ---------------- GET slot ----------------
get = """/* M085 GET leaf slot: production process_get/get_one/
 * get_profile/block orchestration (dlms_hdlc.c:63-436,
 * 525-547, 788-836 verbatim) with blk phases linked in-slot
 * (dlms_block.c direct hook) instead of per-phase overlay
 * loads. Cross-slot calls: none. Resident services reached
 * via pointers in h: clock_fn, profile_flash ops (SPI). */
#include "dlms_hdlc.h"
#include "dlms_block.h"
#include "ctx085.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#include "profile_flash.c"  /* pf_iter/pf_count for block */
#include "dlms_profile.c"   /* entry_datetime for block */
#include "dlms_block.c"
#include "lib.c"
"""
get += "#define put_u32 hdlc_put_u32\n#define put_axdr_len hdlc_put_axdr_len\n"
get += lines("dlms_hdlc.c", 63, 430)
get += lines("dlms_hdlc.c", 432, 547)
get += "#undef put_u32\n#undef put_axdr_len\n"
get += lines("dlms_hdlc.c", 788, 836)
get += r"""
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind != KIND085_GET) return -1;
    c->o.hdlc->blk_hook = dlms_blk_hook_direct;
    c->o.hdlc->blk_hook_ctx = 0;
    return (int)process_get(c->o.hdlc, c->o.dlms, c->o.apdu,
                            c->o.alen, c->o.resp, c->o.cap);
}
"""
w("slot_get085.c", get)

# ---------------- ASSOC slot ----------------
assoc = """/* M085 ASSOC leaf slot: AARQ/ACTION/glo cipher stages.
 * Production dlms_hdlc.c:548-564 assoc_clear, 566-591 IC,
 * 592-696 BER/AARQ parse, 697-787 handle_aarq verbatim except
 * build_aare -> dlms_build_aare direct (was aare_hook overlay)
 * and cfg->rng -> sec_rng_ctx(c->o.sec) (was resident sec_rng
 * via g_rng_store; explicit store, no slot .bss).
 * handle_action/glo are APDU-staged adaptations of
 * 855-981: framing stays resident, crypto order unchanged. */
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "ctx085.h"
#include "dlms_crypto.c"
#include "dlms_aare.c"
#include "lib.c"
static ctx085_t *g_c;  /* NOTE: would be .bss - replaced below */
"""
# avoid .bss: pass sec store via a file-scope-free approach:
# handle_aarq needs rng; use a static-inline wrapper reading
# a ctx pointer stored in hdlc blk_hook_ctx (unused in ASSOC).
assoc = assoc.replace(
    "static ctx085_t *g_c;  /* NOTE: would be .bss - replaced below */\n",
    """/* sec_rng with explicit store (production sec_store.c
 * sec_rng body, g_rng_store replaced by parameter). */
static void sec_rng_ctx(sec_store_t *s, uint8_t *out, uint8_t len)
{
    if (!s || !s->ready) { memset(out, 0, len); return; }
    while (len) {
        if (s->drbg_used >= 16u) {
            uint32_t ctr[4];
            ctr[0] = s->boot_count;
            ctr[1] = s->drbg_block++;
            ctr[2] = 0x54454D53u;
            ctr[3] = 0x31305245u;
            dlms_aes128_encrypt(s->drbg_rk,
                                (const uint8_t *)ctr,
                                s->drbg_buf);
            s->drbg_used = 0;
        }
        uint8_t take = (uint8_t)(16u - s->drbg_used);
        if (take > len) take = len;
        memcpy(out, s->drbg_buf + s->drbg_used, take);
        s->drbg_used = (uint8_t)(s->drbg_used + take);
        out += take; len = (uint8_t)(len - take);
    }
}
""")
assoc += lines("dlms_hdlc.c", 548, 696)
# build_aare hook -> direct
assoc = assoc.replace(
    """    return h->aare_hook ? h->aare_hook(h->aare_hook_ctx, h, resp,
                                       accepted, diag, context_id,
                                       include_stoc)
                        : 0u;""",
    """    return dlms_build_aare(h, resp, accepted, diag, context_id,
                           include_stoc);""")
aarq = lines("dlms_hdlc.c", 697, 787)
aarq = aarq.replace("!cfg->rng || ", "")
aarq = aarq.replace("cfg->rng(h->stoc, h->stoc_len);",
                    "sec_rng_ctx((sec_store_t *)h->blk_hook_ctx,\n"
                    "                    h->stoc, h->stoc_len);")
assoc += aarq
assoc += r"""
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    if (c->o.kind != KIND085_AARQ) return -1;
    c->o.hdlc->blk_hook_ctx = c->o.sec;  /* HLS rng store */
    return (int)handle_aarq(c->o.hdlc, c->o.apdu, c->o.alen,
                            c->o.resp);
}
"""
w("slot_assoc085.c", assoc)

# ---------------- CRYPTO slot (ACTION + glo stages) ----------------
crypto = """/* M085 CRYPTO leaf slot: ACTION HLS + glo decipher/cipher
 * stages. Split from ASSOC because AARQ+AARE+ACTION+glo+
 * crypto exceeded 3 KB (measured, evidence). Production
 * dlms_hdlc.c:548-605 assoc_clear/IC/ber_len verbatim;
 * action/glo are APDU-staged adaptations of 855-981. */
#include "dlms_hdlc.h"
#include "dlms_crypto.h"
#include "ctx085.h"
#include "dlms_crypto.c"
#include "lib.c"
"""
crypto += lines("dlms_hdlc.c", 548, 605)
crypto += r"""
/* ACTION APDU stage (production handle_action 855-927,
 * framing removed: resp is the APDU buffer). */
static uint16_t action_apdu(dlms_hdlc_t *h, const uint8_t *apdu,
                            uint16_t alen, uint8_t *resp,
                            uint16_t cap)
{
    uint16_t n = 0;
    if (alen < 13u || apdu[1] != 0x01u || cap < 16u) return 0;
    resp[n++] = 0xC7u; resp[n++] = 0x01u; resp[n++] = apdu[2];
    if (h->assoc_state != 1 || !h->assoc ||
        apdu[3] != 0x00u || apdu[4] != 0x0Fu ||
        apdu[5] != 0x00u || apdu[6] != 0x00u || apdu[7] != 0x28u ||
        apdu[8] != 0x00u || apdu[9] != 0x00u || apdu[10] != 0xFFu ||
        apdu[11] != 0x01u || apdu[12] != 0x01u || alen < 15u ||
        apdu[13] != 0x09u)
        goto fail;
    {
        uint16_t hdr;
        int flen = ber_len(apdu + 14, (uint16_t)(alen - 14u),
                           &hdr);
        const uint8_t *f;
        uint32_t ic = 0;
        int plen;
        if (flen < 0 || 14u + hdr + (uint16_t)flen > alen)
            goto fail;
        f = apdu + 14u + hdr;
        if (f[0] != DLMS_SC_AUTH) goto fail;
        plen = dlms_decipher(h->assoc->enc_key,
                             h->assoc->auth_key,
                             h->client_title, f, (uint16_t)flen,
                             (uint8_t *)f + 5,
                             (uint16_t)(flen - 5), &ic);
        if (plen < 0) goto fail;
        if (!ic_rx_accept(h, ic)) goto fail;
        if (plen != h->stoc_len) goto fail;
        uint8_t diff = 0;
        for (int i = 0; i < plen; i++)
            diff |= (uint8_t)(f[5 + i] ^ h->stoc[i]);
        if (diff) goto fail;
    }
    {
        /* cipher body straight after APDU header in resp;
         * ctos is in h, no aliasing with resp. */
        uint16_t blen = dlms_cipher(h->assoc->enc_key,
                                    h->assoc->auth_key,
                                    h->assoc->server_sys_title,
                                    ic_tx_next(h), DLMS_SC_AUTH,
                                    h->ctos, h->ctos_len,
                                    resp + 7,
                                    (uint16_t)(cap - 7u));
        if (!blen) goto fail;
        h->assoc_state = 2;
        resp[n++] = 0x00u; resp[n++] = 0x01u;
        resp[n++] = 0x09u; resp[n++] = (uint8_t)blen;
        return (uint16_t)(7u + blen);
    }
fail:
    assoc_clear(h);
    resp[n++] = 250u; resp[n++] = 0x00u;
    return n;
}

/* glo decipher stage (production handle_glo_get head,
 * 929-957): plaintext GET APDU copied to stage[]. */
static int glo_dec(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    const uint8_t *apdu = c->o.apdu;
    uint16_t alen = c->o.alen, hdr;
    int blen = ber_len(apdu + 1, (uint16_t)(alen - 1u), &hdr);
    const uint8_t *body;
    uint32_t ic = 0;
    int plen;
    if (h->assoc_state != 2 || !h->assoc_ciphering || !h->assoc ||
        !h->assoc->enc_key || !h->assoc->auth_key ||
        !h->assoc->server_sys_title)
        return 0;
    if (blen < 0 || 1u + hdr + (uint16_t)blen > alen) return 0;
    body = apdu + 1u + hdr;
    if (body[0] != (DLMS_SC_AUTH | DLMS_SC_ENC)) return 0;
    plen = dlms_decipher(h->assoc->enc_key, h->assoc->auth_key,
                         h->client_title, body, (uint16_t)blen,
                         (uint8_t *)body + 5,
                         (uint16_t)(blen - 5), &ic);
    if (plen < 0) return 0;
    if (!ic_rx_accept(h, ic)) return 0;
    if (plen > DLMS_MAX_FRAME) return 0;
    memcpy(c->stage, body + 5, (uint16_t)plen);
    c->stage_len = (uint16_t)plen;
    return plen;
}

/* glo cipher stage (production handle_glo_get tail):
 * GET-response APDU in o.apdu -> cipher body in stage[]. */
static int glo_enc(ctx085_t *c)
{
    dlms_hdlc_t *h = c->o.hdlc;
    uint16_t clen = dlms_cipher(h->assoc->enc_key,
                                h->assoc->auth_key,
                                h->assoc->server_sys_title,
                                ic_tx_next(h),
                                DLMS_SC_AUTH | DLMS_SC_ENC,
                                c->o.apdu, c->o.alen,
                                c->stage, DLMS_MAX_FRAME);
    c->stage_len = clen;
    return (int)clen;
}


__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    switch (c->o.kind) {
    case KIND085_ACTION:
        return (int)action_apdu(c->o.hdlc, c->o.apdu, c->o.alen,
                                c->o.resp, c->o.cap);
    case KIND085_GLO_DEC: return glo_dec(c);
    case KIND085_GLO_ENC: return glo_enc(c);
    default: return -1;
    }
}
"""
w("slot_crypto085.c", crypto)


# check dlms_build_aare signature
aare_h = (FW / "dlms_aare.h").read_text() if (FW / "dlms_aare.h").exists() else ""
print("dlms_aare.h:", aare_h[:600])
print("overlay_aare.c:", (FW / "overlay_aare.c").read_text())
