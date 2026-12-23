/* Overlay payload, SEC slot (CP004): sec_persist (DLMS IC
 * persistence, fw/sec_store.c) out of imem to fund the
 * FW-01/FW-02 meter-state logic within the 10% reserve.
 * Flash 0x0CC000 (above meter-state sectors; event/billing
 * logs move above 0x0CD000). Called from service_dlms only
 * when an invocation counter must persist before reply.
 * Without this image persist fails and the response is
 * dropped -- fail closed, never reply with an unpersisted
 * counter. CRC-only overlay integrity applies as to all
 * slots: authenticated-overlay programme must include it. */
#include "overlay_dlms.h"
#ifndef OVERLAY_PAYLOAD_HOST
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
#define DLMS_CRYPTO_HW_AES
#include "dlms_crypto.c"     /* HW aes encrypt/expand only */
#include "sec_store.c"
#include "trng_regs.h"
#include "lib.c"
#endif

__attribute__((section(".text.entry")))
int overlay_sec_entry(void *ctx_)
{
    overlay_ctx_t *c = (overlay_ctx_t *)ctx_;
#ifndef OVERLAY_PAYLOAD_HOST
    if (c->kind == OVERLAY_KIND_SEC_PERSIST)
        return sec_persist(c->sec) ? 1 : 0;
    if (c->kind == OVERLAY_KIND_SEC_RESEED) {
        /* TRNG collect + DRBG reseed (was DLMS slot + resident
         * sec_rng_reseed; CP004 funds meter-state logic). */
        sec_store_t *s = c->sec;
        uint8_t entropy[16], new_key[16];
        if (!s || !s->ready || !trng_collect(entropy, 16))
            return 0;
        dlms_aes128_encrypt(s->drbg_rk, entropy, new_key);
        dlms_aes128_expand(new_key, s->drbg_rk);
        for (int i = 0; i < 16; i++) entropy[i] = new_key[i] = 0;
        s->drbg_block = 0;
        s->drbg_used = 16;
        return 1;
    }
#endif
    (void)c;
    return -1;
}
