/* Host test for the security store (5ak) against simulated NOR
 * with true 1->0 program semantics.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/sec_test \
 *       fw/sec_store_test.c fw/sec_store.c fw/dlms_crypto.c fw/profile_flash.c fw/dlms_profile.c fw/dlms_model.c \
 *       && /tmp/sec_test
 * Test keys below are test vectors only, never production keys. */
#include <stdio.h>
#include <string.h>
#include "sec_store.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

static uint8_t sim[SEC_SECTORS * PF_SECTOR_SIZE];
static unsigned sim_erases[SEC_SECTORS];
static int sim_fail_program;

static bool sim_read(void *ctx, uint32_t addr, uint8_t *buf, uint32_t len)
{ (void)ctx; memcpy(buf, sim + addr, len); return true; }
static bool sim_program(void *ctx, uint32_t addr, const uint8_t *buf,
                        uint32_t len)
{
    (void)ctx;
    if (sim_fail_program) return false;
    for (uint32_t i = 0; i < len; i++) sim[addr + i] &= buf[i];
    return true;
}
static bool sim_erase(void *ctx, uint32_t addr)
{
    (void)ctx;
    memset(sim + addr, 0xFF, PF_SECTOR_SIZE);
    sim_erases[addr / PF_SECTOR_SIZE]++;
    return true;
}
static const pf_ops_t sim_ops = { sim_read, sim_program, sim_erase, 0 };

static const uint8_t srv[8] = { 'S','M','E','T','E','R','0','1' };
static const uint8_t cli[8] = { 'U','T','I','L','I','T','Y','1' };
static const uint8_t enc_k[16] = { 0x00,0x01,0x02,0x03,0x04,0x05,0x06,0x07,
                                   0x08,0x09,0x0a,0x0b,0x0c,0x0d,0x0e,0x0f };
static const uint8_t auth_k[16] = { 0x10,0x11,0x12,0x13,0x14,0x15,0x16,0x17,
                                    0x18,0x19,0x1a,0x1b,0x1c,0x1d,0x1e,0x1f };
static const uint8_t seed[16] = { 0x20,0x21,0x22,0x23,0x24,0x25,0x26,0x27,
                                  0x28,0x29,0x2a,0x2b,0x2c,0x2d,0x2e,0x2f };

int main(void)
{
    sec_store_t s;
    memset(sim, 0xFF, sizeof sim);

    /* Blank flash: not provisioned, not ready (fail closed). */
    CHECK(!sec_init(&s, &sim_ops, 0) && !s.provisioned && !s.ready,
          "blank flash not provisioned");

    /* Provision (HLS + LLS, no no-auth) then boot. */
    CHECK(sec_provision(&sim_ops, 0, SEC_FLAG_HLS | SEC_FLAG_LLS,
                        srv, cli, enc_k, auth_k, seed,
                        (const uint8_t *)"hunter2!", 8),
          "provision A");
    CHECK(sec_init(&s, &sim_ops, 0) && s.ready && s.provisioned,
          "boot 1 ready");
    CHECK(s.prov_seq == 1 && s.boot_count == 1, "seq/boot 1");
    CHECK(s.tx_ic == 0 && s.tx_ceiling == SEC_TX_RESERVE,
          "tx reserve [0,1024)");
    CHECK(s.rx_ic_last == 0xFFFFFFFFu, "rx none initially");
    CHECK(memcmp(s.enc_key, enc_k, 16) == 0
          && memcmp(s.server_title, srv, 8) == 0
          && s.lls_len == 8
          && memcmp(s.lls_password, "hunter2!", 8) == 0,
          "provisioned fields loaded");

    /* DRBG: two challenges differ; record first for reboot test. */
    uint8_t stoc1[16], stoc2[16];
    sec_rng(stoc1, 16);
    sec_rng(stoc2, 16);
    CHECK(memcmp(stoc1, stoc2, 16) != 0, "DRBG blocks differ");

    /* Simulate traffic: use 3 TX ICs, accept client IC 41. */
    s.tx_ic += 3;
    s.rx_ic_last = 41;
    CHECK(sec_needs_persist(&s), "rx move needs persist");
    CHECK(sec_persist(&s) && !sec_needs_persist(&s), "persist rx");

    /* Reboot: TX must skip the whole reserved block (never reuse
     * 0..1023 even though only 0..2 were used), rx 41 survives
     * (replay of <=41 rejected by 5aj logic), boot_count bumps,
     * DRBG challenge differs from boot 1. */
    sec_store_t s2;
    CHECK(sec_init(&s2, &sim_ops, 0) && s2.ready, "boot 2 ready");
    CHECK(s2.tx_ic == SEC_TX_RESERVE
          && s2.tx_ceiling == 2u * SEC_TX_RESERVE,
          "tx reservation skipped after reboot");
    CHECK(s2.rx_ic_last == 41, "rx counter survives reboot");
    CHECK(s2.boot_count == 2, "boot_count 2");
    uint8_t stoc3[16];
    sec_rng(stoc3, 16);
    CHECK(memcmp(stoc3, stoc1, 16) != 0
          && memcmp(stoc3, stoc2, 16) != 0,
          "DRBG challenge fresh after reboot");

    /* TRNG reseed (5al): same boot, fresh entropy must change the
     * challenge stream; reseed is a no-op without a ready store
     * is covered by the ready check in the implementation. */
    {
        static const uint8_t entropy[16] = {
            0x9e,0x37,0x79,0xb9,0x7f,0x4a,0x7c,0x15,
            0xf3,0x9c,0xc0,0x60,0x5c,0xed,0xc8,0x34 };
        uint8_t stoc4[16], stoc5[16];
        sec_rng_reseed(entropy);
        sec_rng(stoc4, 16);
        CHECK(memcmp(stoc4, stoc3, 16) != 0,
              "reseed changes DRBG stream");
        sec_rng_reseed(entropy);
        sec_rng(stoc5, 16);
        CHECK(memcmp(stoc5, stoc4, 16) != 0,
              "second reseed changes stream again");
    }

    /* Torn IC record (body programmed, never committed) at the
     * append point: recovery burns the slot and keeps counters. */
    {
        uint32_t addr = (uint32_t)s2.ic_sector * PF_SECTOR_SIZE
                      + (uint32_t)s2.ic_slot * 32u;
        uint8_t torn[32];
        memset(torn, 0x5A, sizeof torn);
        sim_program(0, addr, torn, sizeof torn);
    }
    sec_store_t s3;
    CHECK(sec_init(&s3, &sim_ops, 0) && s3.ready, "boot 3 after torn IC");
    CHECK(s3.rx_ic_last == 41 && s3.boot_count == 3,
          "counters intact after torn IC record");
    CHECK(s3.tx_ic == 2u * SEC_TX_RESERVE, "tx reserve advanced again");

    /* Persist failure: sec_persist reports false and drops ready
     * (main.c drops the response rather than reply unpersisted). */
    s3.rx_ic_last = 42;
    sim_fail_program = 1;
    CHECK(!sec_persist(&s3) && !s3.ready, "persist failure fail-closed");
    sim_fail_program = 0;

    /* TX ceiling extension near the bound. */
    sec_store_t s4;
    CHECK(sec_init(&s4, &sim_ops, 0) && s4.ready, "boot 4 ready");
    s4.tx_ic = s4.tx_ceiling - 10;
    CHECK(sec_needs_persist(&s4), "near ceiling needs persist");
    uint32_t old_ceiling = s4.tx_ceiling;
    CHECK(sec_persist(&s4)
          && s4.tx_ceiling == old_ceiling + SEC_TX_RESERVE,
          "ceiling extended by one reserve");

    /* IC log sector wrap: fill past 128 records/sector. */
    for (int i = 0; i < 300; i++) {
        s4.rx_ic_last = 100u + (uint32_t)i;
        if (!sec_persist(&s4)) { CHECK(0, "wrap persist"); break; }
    }
    CHECK(sim_erases[2] + sim_erases[3] >= 1, "IC log erased on wrap");
    sec_store_t s5;
    CHECK(sec_init(&s5, &sim_ops, 0) && s5.ready, "boot after wrap");
    CHECK(s5.rx_ic_last == 399, "rx survives IC sector wrap");

    /* Re-provision with new keys (seq 2, sector B): counters
     * reset legitimately, old IC records ignored. */
    uint8_t enc2[16], seed2[16];
    memcpy(enc2, enc_k, 16); enc2[0] ^= 0xFF;
    memcpy(seed2, seed, 16); seed2[0] ^= 0xFF;
    CHECK(sec_provision(&sim_ops, 0, SEC_FLAG_HLS,
                        srv, cli, enc2, auth_k, seed2, NULL, 0),
          "re-provision B (seq 2)");
    sec_store_t s6;
    CHECK(sec_init(&s6, &sim_ops, 0) && s6.ready, "boot after rekey");
    CHECK(s6.prov_seq == 2 && s6.tx_ic == 0
          && s6.rx_ic_last == 0xFFFFFFFFu && s6.boot_count == 1,
          "counters reset on rekey");
    CHECK(memcmp(s6.enc_key, enc2, 16) == 0, "new key loaded");

    /* Anti-rollback: re-provisioning erased the seq-1 record, so
     * corrupting the seq-2 record (clear a key byte) must fail
     * closed, never resurrect old keys with reset counters. */
    sim[1u * PF_SECTOR_SIZE + 28u] &= 0x00u;
    sec_store_t s7;
    CHECK(!sec_init(&s7, &sim_ops, 0) && !s7.ready,
          "corrupt newest provisioning fails closed");

    printf(errors ? "SEC_STORE TEST FAIL (%d)\n" : "SEC_STORE TEST PASS\n",
           errors);
    return errors ? 1 : 0;
}
