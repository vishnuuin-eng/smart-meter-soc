/* M085 resident HDLC: byte collector + frame dispatch only.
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
