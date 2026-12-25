/* M085 SEC leaf slot: sec_init/persist/reseed.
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
/* Security store core (milestone 5ak): see sec_store.h. */
#include "sec_store.h"
#include "dlms_crypto.h"
/* memcpy/memset from fw/lib.c on target (freestanding, no
 * string.h); host builds link the libc versions. Declared here
 * rather than via <string.h> so both builds share the source. */
typedef __SIZE_TYPE__ sec_size_t;
void *memcpy(void *dst, const void *src, sec_size_t n);
void *memset(void *dst, int v, sec_size_t n);

#define PROV_SIZE   128u
#define PROV_CRC_OFF 124u
#define PROV_COMMIT_OFF 126u
#define IC_REC_SIZE 32u
#define IC_CRC_OFF  28u
#define IC_COMMIT_OFF 30u
#define IC_SLOTS    (PF_SECTOR_SIZE / IC_REC_SIZE)   /* 128 */

/* M085: no g_rng_store (slot .bss forbidden) */

/* noinline: byte-access helpers are called from many sites;
 * outlining them saves ~200 B of firmware text (5ak, 16 KB
 * imem budget). Cold paths only (boot / per-frame persist). */
__attribute__((noinline)) static void put32(uint8_t *p, uint32_t v)
{ p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24; }
__attribute__((noinline)) static uint32_t get32(const uint8_t *p)
{ return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24); }
__attribute__((noinline)) static void put16(uint8_t *p, uint16_t v) { p[0]=v; p[1]=v>>8; }
__attribute__((noinline)) static uint16_t get16(const uint8_t *p) { return p[0] | ((uint16_t)p[1]<<8); }

static uint32_t sector_addr(uint32_t base, uint16_t s)
{ return base + (uint32_t)s * PF_SECTOR_SIZE; }

/* ---- provisioning record ------------------------------------ */
/* Layout: 0 magic SECP | 4 version u16 | 6 flags | 7 lls_len |
 * 8 seq | 12 server_title[8] | 20 client_title[8] |
 * 28 enc_key[16] | 44 auth_key[16] | 60 drbg_seed[16] |
 * 76 lls[16] | 92 reserved 0xFF.. | 124 crc16 | 126 commit | 127 pad */
static bool read_prov(const pf_ops_t *ops, uint32_t base, uint16_t sector,
                      uint8_t rec[PROV_SIZE])
{
    if (!ops->read(ops->ctx, sector_addr(base, sector), rec, PROV_SIZE))
        return false;
    if (rec[0]!='S' || rec[1]!='E' || rec[2]!='C' || rec[3]!='P')
        return false;
    if (get16(rec+4) != 1u) return false;
    if (rec[PROV_COMMIT_OFF] != 0x00u) return false;   /* torn write */
    if (get16(rec+PROV_CRC_OFF) != pf_crc16(rec, PROV_CRC_OFF)) return false;
    if (rec[7] > SEC_LLS_MAX) return false;
    if (rec[6] & SEC_FLAG_HLS) {
        /* HLS needs keys: all-zero enc/auth = unprovisioned keys */
        uint8_t any = 0;
        for (int i = 0; i < 32; i++) any |= rec[28+i];
        if (!any) return false;
    }
    return true;
}

bool sec_provision(const pf_ops_t *ops, uint32_t base,
                   uint8_t flags,
                   const uint8_t server_title[8],
                   const uint8_t client_title[8],
                   const uint8_t enc_key[16],
                   const uint8_t auth_key[16],
                   const uint8_t drbg_seed[16],
                   const uint8_t *lls_password, uint8_t lls_len)
{
    uint8_t a[PROV_SIZE], b[PROV_SIZE];
    bool va = read_prov(ops, base, 0, a);
    bool vb = read_prov(ops, base, 1, b);
    uint32_t seq = 1;
    uint16_t target = 0;
    if (va && (!vb || get32(a+8) >= get32(b+8))) {
        seq = get32(a+8) + 1u; target = 1;
    } else if (vb) {
        seq = get32(b+8) + 1u; target = 0;
    }
    if (lls_len > SEC_LLS_MAX) return false;

    uint8_t rec[PROV_SIZE];
    for (uint32_t i = 0; i < PROV_SIZE; i++) rec[i] = 0xFFu;
    rec[0]='S'; rec[1]='E'; rec[2]='C'; rec[3]='P';
    put16(rec+4, 1u);
    rec[6] = flags;
    rec[7] = (flags & SEC_FLAG_LLS) ? lls_len : 0u;
    put32(rec+8, seq);
    memcpy(rec+12, server_title, 8);
    memcpy(rec+20, client_title, 8);
    memcpy(rec+28, enc_key, 16);
    memcpy(rec+44, auth_key, 16);
    memcpy(rec+60, drbg_seed, 16);
    if (flags & SEC_FLAG_LLS) memcpy(rec+76, lls_password, lls_len);
    put16(rec+PROV_CRC_OFF, pf_crc16(rec, PROV_CRC_OFF));

    uint32_t addr = sector_addr(base, target);
    if (!ops->erase_sector(ops->ctx, addr)) return false;
    if (!ops->program(ops->ctx, addr, rec, PROV_SIZE)) return false;
    uint8_t commit = 0x00u;                    /* commit last */
    if (!ops->program(ops->ctx, addr + PROV_COMMIT_OFF, &commit, 1))
        return false;
    /* Read back: a record we cannot verify must not be trusted. */
    uint8_t chk[PROV_SIZE];
    if (!read_prov(ops, base, target, chk) || get32(chk+8) != seq)
        return false;
    /* Anti-rollback: erase the superseded record. Keeping it as a
     * fallback would let corruption of the new record resurrect
     * old keys with reset invocation counters -- (key, IV) reuse.
     * A torn write before commit still leaves the old record as
     * the only valid one, with its IC state intact. */
    return ops->erase_sector(ops->ctx,
                             sector_addr(base, target ^ 1u));
}

/* ---- invocation-counter log --------------------------------- */
/* Record: 0 magic IC | 2 version u16 | 4 rec_seq | 8 prov_seq |
 * 12 boot_count | 16 tx_ceiling | 20 rx_last | 24 rx_valid |
 * 25..27 pad | 28 crc16 | 30 commit | 31 pad */
static bool ic_rec_valid(const uint8_t *r)
{
    if (r[0]!='I' || r[1]!='C' || get16(r+2) != 1u) return false;
    if (r[IC_COMMIT_OFF] != 0x00u) return false;
    return get16(r+IC_CRC_OFF) == pf_crc16(r, IC_CRC_OFF);
}
static bool ic_slot_erased(const uint8_t *r)
{
    for (uint32_t i = 0; i < IC_REC_SIZE; i++)
        if (r[i] != 0xFFu) return false;
    return true;
}

static bool ic_append(sec_store_t *s)
{
    if (s->ic_slot >= IC_SLOTS) {
        /* Switch sectors: erase the older one (holds only
         * superseded records; the newest is in the current). */
        uint16_t next = (s->ic_sector == 2u) ? 3u : 2u;
        if (!s->ops->erase_sector(s->ops->ctx,
                                  sector_addr(s->base, next)))
            return false;
        s->ic_sector = next;
        s->ic_slot = 0;
    }
    uint8_t r[IC_REC_SIZE];
    memset(r, 0xFF, sizeof r);
    r[0]='I'; r[1]='C'; put16(r+2, 1u);
    put32(r+4, s->ic_rec_seq + 1u);
    put32(r+8, s->prov_seq);
    put32(r+12, s->boot_count);
    put32(r+16, s->tx_ceiling);
    put32(r+20, s->rx_ic_last);
    r[24] = (s->rx_ic_last != 0xFFFFFFFFu) ? 1u : 0u;
    put16(r+IC_CRC_OFF, pf_crc16(r, IC_CRC_OFF));
    uint32_t addr = sector_addr(s->base, s->ic_sector)
                  + (uint32_t)s->ic_slot * IC_REC_SIZE;
    if (!s->ops->program(s->ops->ctx, addr, r, IC_REC_SIZE))
        return false;
    uint8_t commit = 0x00u;
    if (!s->ops->program(s->ops->ctx, addr + IC_COMMIT_OFF, &commit, 1))
        return false;
    s->ic_rec_seq++;
    s->ic_slot++;
    s->rx_persisted = s->rx_ic_last;
    return true;
}

bool sec_needs_persist(const sec_store_t *s)
{
    if (!s->ready) return false;
    if (s->rx_ic_last != s->rx_persisted) return true;
    return s->tx_ceiling - s->tx_ic < 64u;
}

bool sec_persist(sec_store_t *s)
{
    if (!s->ready) return false;
    if (s->tx_ceiling - s->tx_ic < 64u) {
        if (s->tx_ceiling > 0xFFFFFFFFu - SEC_TX_RESERVE) {
            s->ready = false;      /* rekey required, never wrap */
            return false;
        }
        s->tx_ceiling += SEC_TX_RESERVE;
    }
    if (!ic_append(s)) { s->ready = false; return false; }
    return true;
}

/* ---- DRBG ---------------------------------------------------- */
void sec_rng_ctx(sec_store_t *s, uint8_t *out, uint8_t len)
{
    if (!s || !s->ready) { memset(out, 0, len); return; }
    while (len) {
        if (s->drbg_used >= 16u) {
            uint32_t ctr[4];
            ctr[0] = s->boot_count;    /* LE in-block is fine: */
            ctr[1] = s->drbg_block++;  /* internal nonce only */
            ctr[2] = 0x54454D53u;      /* "SMET" domain sep. */
            ctr[3] = 0x31305245u;      /* "ER01" */
            dlms_aes128_encrypt(s->drbg_rk, (const uint8_t *)ctr,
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

void sec_rng_reseed_ctx(sec_store_t *s, const uint8_t entropy[16])
{
    if (!s || !s->ready) return;
    uint8_t new_key[16];
    dlms_aes128_encrypt(s->drbg_rk, entropy, new_key);
    dlms_aes128_expand(new_key, s->drbg_rk);
    memset(new_key, 0, sizeof new_key);
    s->drbg_block = 0;
    s->drbg_used = 16;   /* force fresh block under the new key */
}

/* ---- boot ---------------------------------------------------- */
bool sec_init(sec_store_t *s, const pf_ops_t *ops, uint32_t base)
{
    memset(s, 0, sizeof(*s));
    s->ops = ops; s->base = base;
    s->rx_ic_last = 0xFFFFFFFFu;
    s->rx_persisted = 0xFFFFFFFFu;
    s->ic_sector = 2; s->ic_slot = 0;
    s->drbg_used = 16;

    uint8_t a[PROV_SIZE], b[PROV_SIZE];
    bool va = read_prov(ops, base, 0, a);
    bool vb = read_prov(ops, base, 1, b);
    if (!va && !vb) return false;              /* not provisioned */
    const uint8_t *rec = (va && (!vb || get32(a+8) >= get32(b+8)))
                         ? a : b;
    s->provisioned = true;
    s->flags = rec[6];
    s->lls_len = rec[7];
    s->prov_seq = get32(rec+8);
    /* server_title..lls_password in sec_store_t is laid out to
     * match record bytes 12..92: one copy (firmware size, 5ak). */
    memcpy(s->server_title, rec+12, 80);
    memset(a, 0, sizeof a); memset(b, 0, sizeof b);

    /* Recover newest IC record for this provisioning seq; find
     * the append point (first erased slot after the last used
     * slot in the newest record's sector; torn slots are burned
     * and skipped). Records from an older prov_seq are ignored
     * for counter values but still mark slots used. */
    uint32_t best_seq = 0;
    uint16_t used_max[2] = { 0, 0 };  /* last non-erased slot+1 */
    for (uint16_t sector = 2; sector <= 3; sector++) {
        for (uint16_t slot = 0; slot < IC_SLOTS; slot++) {
            uint8_t r[IC_REC_SIZE];
            uint32_t addr = sector_addr(base, sector)
                          + (uint32_t)slot * IC_REC_SIZE;
            if (!ops->read(ops->ctx, addr, r, IC_REC_SIZE))
                return false;
            if (ic_slot_erased(r)) continue;
            used_max[sector-2] = (uint16_t)(slot + 1u);
            if (!ic_rec_valid(r)) continue;    /* torn: burned */
            if (get32(r+4) > best_seq) {
                best_seq = get32(r+4);
                s->ic_sector = sector;
                if (get32(r+8) == s->prov_seq) {
                    s->boot_count = get32(r+12);
                    s->tx_ceiling = get32(r+16);
                    s->rx_ic_last = r[24] ? get32(r+20)
                                          : 0xFFFFFFFFu;
                } else {               /* re-provisioned: reset */
                    s->boot_count = 0;
                    s->tx_ceiling = 0;
                    s->rx_ic_last = 0xFFFFFFFFu;
                }
            }
        }
    }
    s->ic_rec_seq = best_seq;
    /* Append past every used slot in the newest record's sector
     * (torn slots are burned and cannot be reprogrammed). */
    s->ic_slot = used_max[s->ic_sector - 2];

    /* Reserve TX block + bump boot_count, persisted BEFORE
     * association is enabled. Overflow = rekey, never wrap. */
    if (s->tx_ceiling > 0xFFFFFFFFu - SEC_TX_RESERVE) return false;
    s->tx_ic = s->tx_ceiling;
    s->tx_ceiling += SEC_TX_RESERVE;
    s->boot_count++;
    s->rx_persisted = s->rx_ic_last;
    if (!ic_append(s)) return false;

    dlms_aes128_expand(s->drbg_seed, s->drbg_rk);
    memset(s->drbg_seed, 0, sizeof s->drbg_seed);
    s->drbg_block = 0;
    s->drbg_used = 16;
    s->ready = true;
    return true;
}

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
