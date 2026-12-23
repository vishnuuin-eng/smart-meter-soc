/* Host test for the load-profile flash log (5ae) against a
 * simulated NOR flash with true program semantics (bits only
 * go 1->0; erase resets a 4 KB sector to 0xFF).
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/pf_test \
 *       fw/profile_flash_test.c fw/profile_flash.c fw/dlms_profile.c \
 *       fw/dlms_model.c && /tmp/pf_test */
#include <stdio.h>
#include <string.h>
#include "profile_flash.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

#define SIM_SECTORS 4u
static uint8_t sim[SIM_SECTORS * PF_SECTOR_SIZE];
static unsigned sim_erases[SIM_SECTORS];

static bool sim_read(void *ctx, uint32_t addr, uint8_t *buf, uint32_t len)
{ (void)ctx; memcpy(buf, sim + addr, len); return true; }
static bool sim_program(void *ctx, uint32_t addr, const uint8_t *buf,
                        uint32_t len)
{   /* NOR: programming can only clear bits */
    (void)ctx;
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

static dlms_profile_entry_t entry(uint32_t n)
{
    dlms_profile_entry_t e;
    e.packed_ts = 0x10000000u + n;
    e.energy = 10000u + n;
    e.vrms_dv = 2300; e.irms_ma = 10000; e.freq_chz = 5000;
    e.reserved = 0;
    return e;
}

int main(void)
{
    profile_flash_t pf;
    dlms_profile_entry_t out; uint32_t seq;
    memset(sim, 0xFF, sizeof sim);

    CHECK(pf_init(&pf, &sim_ops, 0, SIM_SECTORS), "blank flash formats");
    CHECK(pf_count(&pf) == 0, "count 0 after format");
    for (uint32_t i = 0; i < 5; i++) {
        dlms_profile_entry_t e = entry(i);
        if (!pf_append(&pf, &e)) CHECK(0, "append");
    }
    CHECK(pf_count(&pf) == 5, "count 5 after 5 appends");
    CHECK(pf_get(&pf, 0, &out, &seq) && seq == 0 && out.energy == 10000,
          "get(0) oldest");
    CHECK(pf_get(&pf, 4, &out, &seq) && seq == 4 && out.energy == 10004
          && out.vrms_dv == 2300 && out.freq_chz == 5000, "get(4) newest");
    CHECK(!pf_get(&pf, 5, &out, &seq), "get(5) out of range");

    /* Reboot: recovery finds head + count without reformatting. */
    profile_flash_t pf2;
    CHECK(pf_init(&pf2, &sim_ops, 0, SIM_SECTORS), "reboot recovery");
    CHECK(pf_count(&pf2) == 5 && pf2.head_slot == 5, "recovered head/count");
    dlms_profile_entry_t e5 = entry(5);
    CHECK(pf_append(&pf2, &e5) && pf_count(&pf2) == 6, "append after reboot");

    /* Power cut mid-record: program a record body, never commit.
     * Recovery must skip the burned slot and not return it. */
    uint8_t torn[PF_RECORD_SIZE];
    memset(torn, 0x5A, sizeof torn);
    sim_program(0, 16u + 6u * PF_RECORD_SIZE, torn, sizeof torn);
    profile_flash_t pf3;
    CHECK(pf_init(&pf3, &sim_ops, 0, SIM_SECTORS), "recovery after torn write");
    CHECK(pf3.head_slot == 7, "torn slot burned, append point past it");
    dlms_profile_entry_t e6 = entry(6);
    CHECK(pf_append(&pf3, &e6), "append after torn slot");
    CHECK(pf_get(&pf3, 6, &out, &seq) && out.energy == 10006,
          "get skips torn record, returns real entry");

    /* Corrupt a committed record's CRC-covered byte (clear bits):
     * it must drop out of pf_get, others stay readable. */
    sim[16u + 1u * PF_RECORD_SIZE + 8u] &= 0x00u;   /* energy byte */
    CHECK(pf_get(&pf3, 1, &out, &seq) && out.energy == 10002,
          "CRC-corrupt record skipped by get");

    /* Wrap: fill past capacity (4*170=680); oldest sectors are
     * erased round the circle, newest retained in order. */
    uint32_t total = pf3.next_seq;
    for (uint32_t i = total; i < 720; i++) {
        dlms_profile_entry_t e = entry(i);
        if (!pf_append(&pf3, &e)) { CHECK(0, "wrap append"); break; }
    }
    printf("info: erases per sector %u %u %u %u, count %u\n",
           sim_erases[0], sim_erases[1], sim_erases[2], sim_erases[3],
           pf_count(&pf3));
    CHECK(sim_erases[0] >= 2 && sim_erases[1] >= 1,
          "wrap erases oldest sectors (wear spread)");
    CHECK(pf_count(&pf3) <= SIM_SECTORS * PF_RECS_PER_SECTOR,
          "count bounded by capacity");
    uint32_t n = pf_count(&pf3);
    CHECK(pf_get(&pf3, n - 1, &out, &seq) && out.energy == 10000u + 719u,
          "newest entry retained after wrap");
    CHECK(pf_get(&pf3, 0, &out, &seq) && seq == pf3.oldest_seq
          && out.energy == 10000u + seq, "oldest retained is consistent");

    /* Reboot after wrap. */
    profile_flash_t pf4;
    CHECK(pf_init(&pf4, &sim_ops, 0, SIM_SECTORS)
          && pf_count(&pf4) == pf_count(&pf3), "recovery after wrap");

    /* Iterator (5af): one pass, chronological, agrees with pf_get
     * indexing and ends at the newest record. */
    {
        pf_iter_t it;
        uint32_t seen = 0, prev_seq = 0;
        int ordered = 1, agree = 1;
        CHECK(pf_iter_init(&it, &pf4), "iter init after wrap");
        while (pf_iter_next(&it, &out, &seq)) {
            if (seen && seq <= prev_seq) ordered = 0;
            if (out.energy != 10000u + seq) agree = 0;
            prev_seq = seq;
            seen++;
        }
        printf("  iter: %u valid records, pf_count %u\n", seen,
               pf_count(&pf4));
        CHECK(ordered && agree && seen >= pf_count(&pf4) - 2
              && prev_seq == 719u,
              "iter chronological, energies match seq, ends at newest");
    }

    printf(errors ? "FAILURES: %d\n" : "ALL PASS\n", errors);
    return errors != 0;
}
