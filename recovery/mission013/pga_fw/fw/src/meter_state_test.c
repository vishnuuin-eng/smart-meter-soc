/* CP003-05 host test: calibration + energy persistence
 * (fw/meter_state.c) on simulated NOR with 1->0 program semantics,
 * plus Q gain-scaling consistency in dlms_model.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -g \
 *     -fsanitize=signed-integer-overflow,undefined \
 *     -fno-sanitize-recover=all -o /tmp/meter_state_test \
 *     fw/meter_state_test.c fw/meter_state.c fw/dlms_model.c \
 *     fw/profile_flash.c && /tmp/meter_state_test */
#include <stdio.h>
#include <string.h>
#include "meter_state.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s (line %d)\n", msg, __LINE__); errors++; } } while (0)

/* Simulated NOR: 2 sectors at MS_BASE_ADDR, program only clears bits */
static uint8_t nor[2 * 4096];
static int pf_cut_after;   /* >=0: fail program after N bytes (torn) */
static bool nor_read(void *ctx, uint32_t addr, uint8_t *buf, uint32_t len)
{
    (void)ctx;
    if (addr < MS_BASE_ADDR || addr + len > MS_BASE_ADDR + sizeof nor)
        return false;
    memcpy(buf, nor + (addr - MS_BASE_ADDR), len);
    return true;
}
static bool nor_program(void *ctx, uint32_t addr, const uint8_t *buf,
                        uint32_t len)
{
    (void)ctx;
    if (addr < MS_BASE_ADDR || addr + len > MS_BASE_ADDR + sizeof nor)
        return false;
    for (uint32_t i = 0; i < len; i++) {
        if (pf_cut_after == 0) return false;      /* power cut */
        if (pf_cut_after > 0) pf_cut_after--;
        nor[addr - MS_BASE_ADDR + i] &= buf[i];   /* NOR 1->0 only */
    }
    return true;
}
static bool nor_erase(void *ctx, uint32_t addr)
{
    (void)ctx;
    if (addr < MS_BASE_ADDR || addr >= MS_BASE_ADDR + sizeof nor)
        return false;
    memset(nor + (addr - MS_BASE_ADDR), 0xFF, 4096);
    return true;
}
static pf_ops_t ops = { nor_read, nor_program, nor_erase, 0 };
static void nor_blank(void) { memset(nor, 0xFF, sizeof nor); pf_cut_after = -1; }

int main(void)
{
    dlms_objects_t o;
    uint64_t creep;

    /* 1. Missing record: defined defaults, cal_valid=false */
    nor_blank();
    dlms_init(&o); o.active_import = 999; creep = 123;
    CHECK(!ms_load(&ops, &o, &creep), "missing record: load fails");
    CHECK(o.gain_q14 == 16384 && o.phase_cal_urad == 3100 &&
          !o.cal_valid && creep == 0 && o.active_import == 0,
          "missing record: defaults gain1.0 phase3100 creep0 energy0");

    /* 2. Factory write + load round-trip (gain/phase/creep/energy) */
    nor_blank();
    dlms_init(&o);
    CHECK(dlms_set_gain_q14(&o, 17000), "gain 17000 accepted");
    CHECK(!dlms_set_gain_q14(&o, 1000), "gain 1000 rejected (range)");
    CHECK(!dlms_set_gain_q14(&o, 40000), "gain 40000 rejected (range)");
    CHECK(o.gain_q14 == 17000, "rejected gain leaves old value");
    dlms_set_phase_cal(&o, -391);
    o.active_import = 123456; o.active_export = 78;
    o.reactive_import = 9012; o.reactive_export = 34;
    o.p_acc_imp = (1LL << 55) + 7; o.q_acc_exp = 999;
    /* engineering test creep value only (not a regulatory
     * threshold): ~5 W at 1840 W = 2.304e13 sum scale */
    creep = 62600000000ULL;
    /* CP004 FW-01: cal activation only via explicit provisioning;
     * a plain save of this state would load uncalibrated. */
    CHECK(ms_provision_cal(&ops, &o, creep, MS_PROVISION_MAGIC)
          == MS_OK, "factory provisioning save");
    CHECK(o.cal_valid, "provisioning activates cal");
    {
        dlms_objects_t r; dlms_init(&r); uint64_t rc = 0;
        CHECK(ms_load(&ops, &r, &rc), "load after save");
        CHECK(r.cal_valid && r.gain_q14 == 17000 &&
              r.phase_cal_urad == -391 && rc == creep,
              "cal round-trip exact");
        CHECK(r.active_import == 123456 && r.active_export == 78 &&
              r.reactive_import == 9012 && r.reactive_export == 34 &&
              r.p_acc_imp == (1LL << 55) + 7 && r.q_acc_exp == 999,
              "energy+remainder round-trip exact");
    }

    /* 3. Periodic save appends; newest wins; torn save falls back */
    o.active_import = 123500;
    CHECK(ms_save(&ops, &o, creep), "second save appends");
    o.active_import = 123999;
    pf_cut_after = 40;                       /* torn mid-record */
    CHECK(!ms_save(&ops, &o, creep), "torn save reports failure");
    pf_cut_after = -1;
    {
        dlms_objects_t r; dlms_init(&r); uint64_t rc;
        uint8_t st = ms_load2(&ops, &r, &rc);
        CHECK((st & 7u) == MS_ROLLBACK && (st & MS_F_TORN)
              && r.active_import == 123500,
              "torn newest: rollback flagged, previous record");
    }
    /* save after torn slot: burned slot skipped, succeeds */
    CHECK(ms_save(&ops, &o, creep), "save after torn slot");
    {
        dlms_objects_t r; dlms_init(&r); uint64_t rc;
        CHECK(ms_load(&ops, &r, &rc) && r.active_import == 123999,
              "post-torn save is newest");
    }

    /* 4. Corrupt newest (bit flip in CRC-covered area): fallback;
     * corrupt everything: defined defaults */
    {
        /* find newest record: scan for magic, corrupt last found */
        int last = -1;
        for (int i = 0; i + 4 <= (int)sizeof nor; i += MS_RECORD_SIZE)
            if (!memcmp(nor + i, "MST1", 4)) last = i;
        CHECK(last >= 0, "records present in NOR");
        nor[last + 20] ^= 0x01;              /* bit flip: CRC fails */
        dlms_objects_t r; dlms_init(&r); uint64_t rc;
        uint8_t st = ms_load2(&ops, &r, &rc);
        CHECK((st & 7u) == MS_ROLLBACK && (st & MS_F_CORRUPT)
              && r.active_import == 123500,
              "corrupt newest: rollback flagged");
        memset(nor, 0x00, sizeof nor);       /* total corruption */
        CHECK(!ms_load(&ops, &r, &rc) && !r.cal_valid &&
              r.gain_q14 == 16384 && r.active_import == 0,
              "all corrupt: defined defaults, cal_valid=false");
    }

    /* 5. Out-of-range cal in a CRC-valid record is rejected
     * (crafted via save of a struct the setter would refuse:
     * save must refuse too, so craft by direct field write and
     * expect ms_save validation to reject) */
    nor_blank();
    /* CP004: out-of-range cal is rejected at provisioning; an
     * uncalibrated periodic save stores defaults instead. */
    dlms_init(&o); o.gain_q14 = 1000;
    CHECK((ms_provision_cal(&ops, &o, 0, MS_PROVISION_MAGIC) & 7u)
          == MS_REFUSED && !o.cal_valid,
          "provision rejects out-of-range gain");
    dlms_init(&o); o.phase_cal_urad = 100000;
    CHECK((ms_provision_cal(&ops, &o, 0, MS_PROVISION_MAGIC) & 7u)
          == MS_REFUSED, "provision rejects out-of-range phase");
    dlms_init(&o); o.p_acc_imp = (1LL << 56);
    CHECK(!ms_save(&ops, &o, 0), "save rejects remainder >= 2^56");
    dlms_init(&o); o.active_import = -5;
    CHECK(!ms_save(&ops, &o, 0), "save rejects negative register");

    /* 6. Sector rollover: fill sector 0 (42 records of 96 B),
     * next save erases sector 1 and continues; load newest.
     * Then fill again to force erase of sector 0. */
    nor_blank();
    dlms_init(&o);
    int saves_ok = 1;
    for (int i = 1; i <= 100; i++) {
        o.active_import = i;
        if (!ms_save(&ops, &o, 0)) saves_ok = 0;
    }
    CHECK(saves_ok, "100 saves across sector rollovers");
    {
        dlms_objects_t r; dlms_init(&r); uint64_t rc;
        CHECK(ms_load(&ops, &r, &rc) && r.active_import == 100,
              "newest after rollovers");
    }

    /* 7. Q gain scaling consistency: gain 1.25x (20480) scales Q
     * the way meter_post_serial scales P. Phase cal 0, period 128
     * (identity rotation). P is fed pre-scaled (as RTL does);
     * Q raw must be scaled by firmware. */
    {
        dlms_objects_t g; dlms_init(&g);
        dlms_set_phase_cal(&g, 0);
        CHECK(dlms_set_gain_q14(&g, 20480), "gain 1.25x accepted");
        int64_t S = 23040000000000LL;
        for (int i = 0; i < 100; i++)
            dlms_on_window(&g, S * 5 / 4, S, 12800, 0, 0, 128,
                           false, false);
        __int128 ptot = (__int128)g.active_import * ((__int128)1 << 56)
                      + g.p_acc_imp;
        __int128 qtot = (__int128)g.reactive_import * ((__int128)1 << 56)
                      + g.q_acc_imp;
        double ratio = (double)qtot / (double)ptot;
        printf("  Q/P ratio at gain1.25: %.6f (expect ~1.0)\n", ratio);
        CHECK(ratio > 0.999 && ratio < 1.001,
              "Q gain-scaled consistently with P");
        /* gain 1.0: Q unscaled (existing behaviour preserved) */
        dlms_objects_t g1; dlms_init(&g1); dlms_set_phase_cal(&g1, 0);
        for (int i = 0; i < 100; i++)
            dlms_on_window(&g1, S, S, 12800, 0, 0, 128, false, false);
        CHECK(g1.active_import == g1.reactive_import &&
              g1.p_acc_imp == g1.q_acc_imp, "gain1.0 P==Q exact");
    }

    printf(errors ? "METER STATE FAILURES: %d\n" : "METER STATE ALL PASS\n",
           errors);
    return errors != 0;
}
