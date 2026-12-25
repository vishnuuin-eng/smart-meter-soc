#!/usr/bin/env python3
"""src/slot_sec085.c from production sec_store.c: remove
g_rng_store (.bss forbidden in overlay window), sec_rng/
sec_rng_reseed take explicit store. All other logic verbatim.
sec_provision remains gc'd exactly as production resident."""
import pathlib
B=pathlib.Path(__file__).resolve().parents[3]; D=pathlib.Path(__file__).resolve().parents[1]
s=(B/"fw/sec_store.c").read_text()
def rep(o,n,c=1):
    global s; assert s.count(o)==c,(c,s.count(o),o[:60]); s=s.replace(o,n)
rep("static sec_store_t *g_rng_store;\n","/* M085: no g_rng_store (slot .bss forbidden) */\n")
rep("""void sec_rng(uint8_t *out, uint8_t len)
{
    sec_store_t *s = g_rng_store;""",
"""void sec_rng_ctx(sec_store_t *s, uint8_t *out, uint8_t len)
{""")
rep("""void sec_rng_reseed(const uint8_t entropy[16])
{
    sec_store_t *s = g_rng_store;""",
"""void sec_rng_reseed_ctx(sec_store_t *s, const uint8_t entropy[16])
{""")
rep("    g_rng_store = s;\n","")
hdr='''/* M085 SEC leaf slot: sec_init/persist/reseed.
 * Production sec_store.c verbatim except explicit-store RNG
 * (scripts/gen_sec.py). Auth/IC/DRBG logic unchanged. */
#include "ctx085.h"
#define PF_INIT_IN_OVERLAY
#define PF_APPEND_IN_OVERLAY
#define put32 pf_put32
#define get32 pf_get32
#define put16 pf_put16
#define get16 pf_get16
#define sector_addr pf_sector_addr
#include "profile_flash.c"   /* pf_crc16 only survives gc */
#undef put32
#undef get32
#undef put16
#undef get16
#undef sector_addr
#include "dlms_crypto.c"
#include "trng_regs.h"
#include "spi_flash.c"
#include "lib.c"
'''
tail='''
__attribute__((section(".text.entry")))
int overlay_entry(void *ctx_)
{
    ctx085_t *c = (ctx085_t *)ctx_;
    spi_flash_ops_init((pf_ops_t *)c->o.ops);
    if (c->o.kind == KIND085_SEC_INIT) {
        /* sec_init + assoc fill + mailbox, production
         * main.c boot branch verbatim semantics. */
        volatile uint32_t *mb = (volatile uint32_t *)0x4000u;
        int ok = sec_init(c->o.sec, c->o.ops, SEC_BASE_ADDR);
        if (ok) {
            dlms_assoc_cfg_t *a = c->assoc_cfg;
            sec_store_t *sec = c->o.sec;
            a->lls_password = (sec->flags & SEC_FLAG_LLS)
                ? sec->lls_password : (const uint8_t *)0;
            a->lls_len = sec->lls_len;
            a->allow_no_auth =
                (sec->flags & SEC_FLAG_NO_AUTH) ? 1u : 0u;
            a->allow_hls_gmac =
                (sec->flags & SEC_FLAG_HLS) ? 1u : 0u;
            a->enc_key = sec->enc_key;
            a->auth_key = sec->auth_key;
            a->server_sys_title = sec->server_title;
            a->client_sys_title = sec->client_title;
            a->rng = 0; /* ASSOC slot sec_rng_ctx */
            a->tx_ic = &sec->tx_ic;
            a->rx_ic_last = &sec->rx_ic_last;
            c->o.hdlc->assoc = a;
            mb[28] = 1u;              /* MB_SEC_STAT */
        } else {
            c->o.hdlc->assoc = c->assoc_cfg; /* zeroed: fail closed */
            mb[28] = c->o.sec->provisioned ? 3u : 2u;
        }
        mb[29] = c->o.sec->tx_ic;     /* MB_SEC_TX_IC */
        mb[30] = c->o.sec->rx_ic_last;/* MB_SEC_RX_IC */
        return ok ? 1 : 0;
    }
    if (c->o.kind == OVERLAY_KIND_SEC_PERSIST) {
        volatile uint32_t *mb = (volatile uint32_t *)0x4000u;
        int ok = sec_persist(c->o.sec);
        if (!ok) mb[28] = 3u;         /* MB_SEC_STAT */
        mb[29] = c->o.sec->tx_ic;
        mb[30] = c->o.sec->rx_ic_last;
        return ok ? 1 : 0;
    }
    if (c->o.kind == OVERLAY_KIND_SEC_RESEED) {
        /* Production overlay_sec.c reseed body. */
        sec_store_t *sec = c->o.sec;
        uint8_t entropy[16];
        if (!sec || !sec->ready ||
            !trng_collect(entropy, 16))
            return 0;
        sec_rng_reseed_ctx(sec, entropy);
        for (int i = 0; i < 16; i++) entropy[i] = 0;
        return 1;
    }
    return -1;
}
'''
(D/"src/slot_sec085.c").write_text(hdr+s+tail)
print("wrote slot_sec085.c")
