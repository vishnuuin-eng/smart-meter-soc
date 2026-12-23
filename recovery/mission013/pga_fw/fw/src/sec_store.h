/* DLMS security provisioning + invocation-counter persistence +
 * HLS challenge DRBG (milestone 5ak). Wires the 5aj association
 * layer into main.c: keys/titles/password, reboot-safe suite-0
 * invocation counters and the StoC challenge source.
 *
 * Flash partition (same CS0 NOR as boot/profile, 5ae map):
 *   0x0C0000  provisioning A (4 KB sector)
 *   0x0C1000  provisioning B (4 KB, ping-pong; superseded record
 *             erased after the new one verifies -- anti-rollback,
 *             a corrupt newest record fails closed)
 *   0x0C2000  invocation-counter log sector 0 (4 KB)
 *   0x0C3000  invocation-counter log sector 1 (4 KB, circular)
 * Ends 0x0C4000, inside the >= 1 MB part main.c already gates on.
 * Meter-state sectors 0x0CA000-0x0CC000 (CP003-05); event/billing logs above 0x0CC000.
 *
 * Provisioning record (128 B at sector start, commit byte last,
 * CRC-16 over the body -- integrity/anti-tear, NOT secrecy):
 * magic SECP, version, flags (allow_no_auth / allow_hls / has_lls),
 * seq, server+client system titles, suite-0 enc/auth keys, DRBG
 * seed, LLS password. Factory writes it with fw/pack_sec_image.py
 * (or sec_provision() for a future key-change SET); firmware only
 * reads it. No record / corrupt record = not provisioned, and
 * main.c then fails CLOSED (association config present but no
 * mechanism offered, plain GET gated) instead of falling back to
 * the legacy public client.
 *
 * HONEST LIMIT: keys sit in external NOR, readable by anyone with
 * board access -- exactly like the boot firmware. This store
 * protects against network attackers and torn writes, not physical
 * extraction. Production needs the keys in a readout-protected
 * on-chip slot / OTP or a secure element, with this record holding
 * only wrapped keys (dlms_key_wrap, 5ah) -- a board/SoC decision,
 * flagged in fw/SEC_STORE_RESULTS.md. No dummy keys anywhere.
 *
 * Invocation counters (suite 0 breaks if a (key, IV) repeats or a
 * replayed client counter is accepted after reboot):
 *  - TX (server): reserve-ahead. At boot the persisted ceiling is
 *    read, ceiling+SEC_TX_RESERVE is appended to the IC log, and
 *    only then is association enabled with tx_ic starting at the
 *    old ceiling. A crash wastes the unused reservation, never
 *    reuses a value. main.c extends the reservation before the
 *    RAM counter reaches the ceiling (sec_persist()).
 *  - RX (client): persist-before-reply. main.c calls
 *    sec_persist() after dlms_hdlc_feed() accepts a counter and
 *    before transmitting the response; on failure the response
 *    is dropped. A crash can therefore not resurrect an accepted
 *    counter. Only tag-valid frames consume a record, so an
 *    unauthenticated flood cannot wear the flash.
 *  - IC records carry the provisioning seq: re-provisioning (new
 *    keys) legitimately restarts both counters at 0/none.
 *  - 32 B records, 128/sector, 2 sectors circular: one erase per
 *    256 persisted frames; at 100k erase cycles that is ~51M
 *    ciphered frames, far beyond meter read rates. TX reserve
 *    adds one record per boot.
 *  - Ceiling overflow (within SEC_TX_RESERVE of 2^32) refuses to
 *    enable association: rekey, never wrap.
 *
 * StoC challenge DRBG: AES-128-CTR (HW accelerator on target via
 * dlms_crypto) keyed by the provisioned seed, nonce =
 * boot_count || block_counter || domain. boot_count is persisted
 * in the IC log and incremented before association is enabled, so
 * challenges never repeat across reboots; within a boot the block
 * counter separates them. Unpredictability rests on seed secrecy
 * (same physical-extraction limit as the keys). This is NOT a
 * TRNG (5al): rtl/trng.v + rtl/ro_entropy.v now provide a
 * ring-oscillator entropy source with continuous health tests;
 * main.c reseeds this DRBG from it at boot via sec_rng_reseed().
 * Entropy per sample is still a silicon characterisation item --
 * the mix below is safe at any entropy >= 0 because the
 * provisioned seed stays in the key schedule.
 *
 * Transport-agnostic (pf_ops_t) so the host test drives simulated
 * NOR with real 1->0 program semantics. No const tables (ROM is
 * not data-readable, 5t). */
#ifndef SEC_STORE_H
#define SEC_STORE_H
#include <stdint.h>
#include <stdbool.h>
#include "profile_flash.h"   /* pf_ops_t, PF_SECTOR_SIZE */

#define SEC_BASE_ADDR   0x0C0000u
#define SEC_SECTORS     4u
#define SEC_TX_RESERVE  1024u
#define SEC_LLS_MAX     16u

#define SEC_FLAG_NO_AUTH 0x01u
#define SEC_FLAG_HLS     0x02u
#define SEC_FLAG_LLS     0x04u

typedef struct {
    const pf_ops_t *ops;
    uint32_t base;
    bool provisioned;        /* valid provisioning record found */
    bool ready;              /* IC reservation persisted: assoc may run */
    uint8_t  flags;
    uint8_t  lls_len;
    uint32_t prov_seq;
    uint8_t  server_title[8];
    uint8_t  client_title[8];
    uint8_t  enc_key[16];
    uint8_t  auth_key[16];
    uint8_t  drbg_seed[16];    /* wiped after DRBG expand at boot */
    uint8_t  lls_password[SEC_LLS_MAX];
    /* RAM counters handed to dlms_assoc_cfg_t by pointer. */
    uint32_t tx_ic;          /* next server IC to use */
    uint32_t rx_ic_last;     /* last accepted client IC, ~0 = none */
    uint32_t tx_ceiling;     /* persisted exclusive TX bound */
    uint32_t rx_persisted;   /* rx_ic_last as last written to flash */
    uint32_t boot_count;
    /* IC log append state. */
    uint16_t ic_sector;      /* 2 or 3 (offset within partition) */
    uint16_t ic_slot;        /* next 32 B slot in ic_sector */
    uint32_t ic_rec_seq;
    /* DRBG state (seed itself is wiped after expand). */
#ifdef DLMS_CRYPTO_HW_AES
    uint8_t  drbg_rk[16];   /* CP004: HW AES stores key only */
#else
    uint8_t  drbg_rk[176];
#endif
    uint32_t drbg_block;
    uint8_t  drbg_buf[16];
    uint8_t  drbg_used;      /* bytes of drbg_buf already served */
} sec_store_t;

/* Load provisioning + IC state, persist the TX reservation and
 * boot_count increment. Returns true only if provisioned AND the
 * reservation was persisted (ready). On false, provisioned tells
 * main.c whether a record existed; either way association must
 * stay fail-closed. Call once at boot, main-loop context. */
bool sec_init(sec_store_t *s, const pf_ops_t *ops, uint32_t base);

/* True if rx_ic_last moved since the last persisted record or
 * tx_ic is within 64 of the ceiling. main.c checks this after a
 * response is built and before transmitting it. */
bool sec_needs_persist(const sec_store_t *s);

/* Append an IC record (extending the TX ceiling first if needed).
 * False = transport failure: caller must drop the pending
 * response and treat the store as not ready. */
bool sec_persist(sec_store_t *s);

/* HLS challenge source for dlms_assoc_cfg_t.rng (no ctx in that
 * callback, so this uses the store registered by sec_init; only
 * one meter per SoC). Serves zeroes if not ready -- association
 * is fail-closed then, so no challenge is ever issued from it. */
void sec_rng(uint8_t *out, uint8_t len);

/* Mix 16 B of fresh entropy (TRNG, 5al) into the DRBG: the new
 * key is AES-128 under the current key of the entropy block,
 * expanded in place; block counter restarts under the new key
 * (boot_count nonce unchanged, key changed, so no (key, nonce)
 * reuse). No-op if the store is not ready. Call at boot after
 * sec_init and optionally before each association; a failed TRNG
 * collection simply skips the reseed. */
void sec_rng_reseed(const uint8_t entropy[16]);

/* Write a new provisioning record to the inactive sector with
 * seq+1 (factory / future key-change path; gc'd out of main
 * firmware until a SET handler calls it). Keys/titles/seed are
 * copied from the arguments; IC state resets on next sec_init
 * because the seq changes. */
bool sec_provision(const pf_ops_t *ops, uint32_t base,
                   uint8_t flags,
                   const uint8_t server_title[8],
                   const uint8_t client_title[8],
                   const uint8_t enc_key[16],
                   const uint8_t auth_key[16],
                   const uint8_t drbg_seed[16],
                   const uint8_t *lls_password, uint8_t lls_len);

#endif /* SEC_STORE_H */
