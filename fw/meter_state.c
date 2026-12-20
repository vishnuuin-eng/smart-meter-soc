/* Meter state persistence core (CP003-05): see meter_state.h.
 * Overlay-resident on target (fw/overlay_state_load.c /
 * overlay_state_save.c); host-tested directly
 * (fw/meter_state_test.c). No const tables.
 * Stack discipline (CP003-06): one 96 B scratch buffer per call,
 * reused for scan/record/readback; validation reads the persisted
 * block in place. The dmem stack below the overlay window is
 * ~736 B and main+ISR frames already consume most of it -- see
 * CP003_FW_REPORT.md stack analysis. */
#include "meter_state.h"
#include <stddef.h>   /* offsetof for the persisted-block asserts */
/* Persisted block layout must match dlms_model.h exactly. */
typedef char ms_assert_block[(offsetof(dlms_objects_t, vrms_mv) == 72 &&
    offsetof(dlms_objects_t, phase_cal_urad) == 64 &&
    offsetof(dlms_objects_t, gain_q14) == 68) ? 1 : -1];

typedef __SIZE_TYPE__ ms_size_t;
void *memcpy(void *dst, const void *src, ms_size_t n);
void *memset(void *dst, int v, ms_size_t n);

#define MS_CRC_OFF    88u
#define MS_COMMIT_OFF 90u
#define MS_VERSION    1u

/* Validate a persisted block (72 B at blk, LE fields) + creep.
 * Also used for a live dlms_objects_t, whose block is at offset 0. */
static bool ms_block_valid(const uint8_t *blk, uint64_t creep)
{
    uint16_t gain; int32_t phase;
    memcpy(&gain, blk + 68, 2);
    memcpy(&phase, blk + 64, 4);
    if (gain < DLMS_GAIN_Q14_MIN || gain > DLMS_GAIN_Q14_MAX)
        return false;
    if (phase > 35000 || phase < -35000) return false;
    if (creep > (1ULL << 48)) return false;
    /* registers (0..3) then remainders (4..7), unsigned compares
     * catch negative values too */
    for (int i = 0; i < 8; i++) {
        uint64_t v; memcpy(&v, blk + i * 8, 8);
        if (i < 4 ? (v >> 63) : (v >= (1ULL << 56))) return false;
    }
    return true;
}

/* Parse + validate one record. o may be NULL (validate only);
 * otherwise the state is written into o (clobbered even on a
 * validation failure after the CRC check -- callers handle it:
 * ms_load defaults, ms_scan only parses improving candidates). */
static bool ms_rec_parse(const uint8_t *r, dlms_objects_t *o,
                         uint64_t *creep, uint32_t *seq)
{
    if (r[0]!='M' || r[1]!='S' || r[2]!='T' || r[3]!='1') return false;
    if (r[91] != MS_VERSION) return false;
    if (r[MS_COMMIT_OFF] != 0x00u) return false;      /* torn write */
    if ((r[MS_CRC_OFF] | (r[MS_CRC_OFF+1]<<8)) != pf_crc16(r, MS_CRC_OFF))
        return false;
    memcpy(creep, r + 8, 8);
    if (!ms_block_valid(r + 16, *creep)) return false;
    if (o) {
        dlms_init(o);
        memcpy(o, r + 16, 72);     /* persisted block, LE fields */
        o->cal_valid = true;
        o->state_dirty = false;
    }
    memcpy(seq, r + 4, 4);
    return true;
}

static uint32_t ms_rec_addr(uint16_t sector, uint16_t slot)
{
    return MS_BASE_ADDR + (uint32_t)sector * 4096u
         + (uint32_t)slot * MS_RECORD_SIZE;
}

/* Scan both sectors using caller scratch buf[MS_RECORD_SIZE].
 * Returns newest valid record's seq (0 = none) and, when o is
 * non-NULL, its parsed state; also reports the append point
 * (first erased slot after the last used slot in the sector
 * holding the newest valid record) and the highest seq seen in
 * any magic-bearing record, so a torn/corrupt newest seq is
 * never reused. */
static uint32_t ms_scan(const pf_ops_t *ops, dlms_objects_t *o,
                        uint64_t *creep, uint16_t *app_sector,
                        uint16_t *app_slot, uint32_t *max_seq,
                        uint8_t *buf)
{
    uint32_t best_seq = 0, seen_seq = 0;
    uint16_t best_sector = 0;
    uint16_t used_max[MS_SECTORS] = { 0, 0 };
    for (uint16_t sector = 0; sector < MS_SECTORS; sector++) {
        for (uint16_t slot = 0; slot < MS_RECS_PER_SECTOR; slot++) {
            if (!ops->read(ops->ctx, ms_rec_addr(sector, slot), buf,
                           MS_RECORD_SIZE))
                continue;
            bool erased = true;
            for (uint32_t i = 0; i < MS_RECORD_SIZE; i++)
                if (buf[i] != 0xFFu) { erased = false; break; }
            if (erased) continue;
            used_max[sector] = slot + 1;
            if (buf[0]=='M' && buf[1]=='S' && buf[2]=='T' && buf[3]=='1') {
                uint32_t seq; memcpy(&seq, buf + 4, 4);
                if (seq > seen_seq && seq < 0xFFFFFF00u) seen_seq = seq;
                if (seq > best_seq) {
                    uint64_t tc; uint32_t pseq;
                    if (ms_rec_parse(buf, o, &tc, &pseq)) {
                        best_seq = seq;
                        best_sector = sector;
                        if (o) *creep = tc;
                    }
                }
            }
        }
    }
    if (app_sector) {
        *app_sector = best_sector;
        *app_slot = used_max[best_sector];
    }
    if (max_seq) *max_seq = seen_seq > best_seq ? seen_seq : best_seq;
    return best_seq;
}

#ifndef MS_SAVE_ONLY
bool ms_load(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t *creep_thresh)
{
    uint8_t buf[MS_RECORD_SIZE];
    if (ms_scan(ops, o, creep_thresh, 0, 0, 0, buf) == 0) {
        dlms_init(o);              /* defined uncalibrated state */
        *creep_thresh = 0;
        return false;
    }
    return true;
}
#endif /* MS_SAVE_ONLY */

#ifndef MS_LOAD_ONLY
bool ms_save(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t creep_thresh)
{
    if (!ms_block_valid((const uint8_t *)o, creep_thresh))
        return false;
    uint8_t buf[MS_RECORD_SIZE];
    uint16_t sector, slot;
    uint32_t max_seq;
    (void)ms_scan(ops, 0, 0, &sector, &slot, &max_seq, buf);
    if (slot >= MS_RECS_PER_SECTOR) {
        /* Sector full: erase the other (holds only older records;
         * newest valid is in the current sector) and continue. */
        sector ^= 1u;
        if (!ops->erase_sector(ops->ctx, ms_rec_addr(sector, 0)))
            return false;
        slot = 0;
    }
    memset(buf, 0xFF, MS_RECORD_SIZE);
    buf[0]='M'; buf[1]='S'; buf[2]='T'; buf[3]='1';
    uint32_t new_seq = max_seq + 1u;
    memcpy(buf + 4, &new_seq, 4);
    memcpy(buf + 8, &creep_thresh, 8);
#ifdef MS_MASK_IRQ
    /* Target: o is live g_dlms; copy the persisted block and
     * clear state_dirty with interrupts masked (microseconds) so
     * the record cannot tear across a metrology window and a
     * whole-unit increment after the copy re-dirties correctly.
     * Scan/program/erase run with interrupts on. */
    __asm__ volatile("csrci mstatus, 8");
#endif
    memcpy(buf + 16, o, 72);       /* persisted block, LE fields */
    o->state_dirty = false;
#ifdef MS_MASK_IRQ
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
#endif
    buf[91] = MS_VERSION;
    uint16_t crc = pf_crc16(buf, MS_CRC_OFF);
    buf[MS_CRC_OFF] = (uint8_t)crc;
    buf[MS_CRC_OFF+1] = (uint8_t)(crc >> 8);
    uint32_t addr = ms_rec_addr(sector, slot);
    if (!ops->program(ops->ctx, addr, buf, MS_RECORD_SIZE)) {
        o->state_dirty = true;
        return false;
    }
    uint8_t commit = 0x00u;                    /* commit last */
    if (!ops->program(ops->ctx, addr + MS_COMMIT_OFF, &commit, 1)) {
        o->state_dirty = true;
        return false;
    }
    /* Read back into the same buffer: a record we cannot verify
     * must not be trusted as newest (next load falls back). */
    uint64_t tc; uint32_t seq;
    if (!ops->read(ops->ctx, addr, buf, MS_RECORD_SIZE) ||
        !ms_rec_parse(buf, 0, &tc, &seq) || seq != new_seq) {
        o->state_dirty = true;
        return false;
    }
    return true;
}
#endif /* MS_LOAD_ONLY */
