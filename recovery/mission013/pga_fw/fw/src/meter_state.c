/* Meter state persistence core (CP003-05, CP004 FW-01/FW-02):
 * see meter_state.h. Overlay-resident on target in two phases
 * (prepare/scan in the STATE_LOAD slot, write in STATE_SAVE)
 * because the full logic exceeds one 1 KB overlay window;
 * host builds use ms_save2 = prepare + write. One 96 B scratch
 * buffer per call. */
#include "meter_state.h"
#include <stddef.h>
typedef char ms_assert_block[(offsetof(dlms_objects_t, vrms_mv) == 72 &&
    offsetof(dlms_objects_t, phase_cal_urad) == 64 &&
    offsetof(dlms_objects_t, gain_q14) == 68 &&
    offsetof(dlms_objects_t, cal_valid) == 70) ? 1 : -1];
typedef __SIZE_TYPE__ ms_size_t;
void *memcpy(void *dst, const void *src, ms_size_t n);
void *memset(void *dst, int v, ms_size_t n);

#define MS_CRC_OFF    88u
#define MS_COMMIT_OFF 90u
#define MS_VERSION    2u
#define MS_CAL_BYTE   0xA5u   /* provisioned-cal marker in block+70 */

/* Energy portion validity: registers >= 0, remainders < 2^56. */
static bool ms_energy_valid(const uint8_t *blk)
{
    for (int i = 0; i < 8; i++) {   /* high word only */
        uint32_t hi; memcpy(&hi, blk + i * 8 + 4, 4);
        if (i < 4 ? (hi >> 31) : (hi >> 24)) return false;
    }
    return true;
}
/* Calibration portion validity (only meaningful if claimed). */
static bool ms_cal_valid(const uint8_t *blk, uint64_t creep)
{
    uint16_t gain; int32_t phase;
    memcpy(&gain, blk + 68, 2);
    memcpy(&phase, blk + 64, 4);
    return gain >= DLMS_GAIN_Q14_MIN && gain <= DLMS_GAIN_Q14_MAX
        && phase <= 35000 && phase >= -35000
        && creep <= (1ULL << 48);
}
static uint32_t ms_rec_addr(uint32_t sector, uint32_t slot)
{
    return MS_BASE_ADDR + sector * 4096u + slot * MS_RECORD_SIZE;
}
static bool ms_newer(uint32_t a, uint32_t b)  /* wrap-safe */
{
    return (int32_t)(a - b) > 0;
}

#ifndef MS_SAVE_ONLY
/* Classify one slot: 0 blank, 1 valid, 2 torn, 3 corrupt.
 * *seq set for magic-bearing records, *cal for valid ones.
 * If o non-NULL and valid, state is applied: energy always;
 * cal only if provisioned+in-range, else defaults +
 * cal_valid=false (separation of validity). Caller must have
 * dlms_init'd o (non-persisted fields are left alone). */
static int ms_rec_parse(const uint8_t *r, dlms_objects_t *o,
                        uint64_t *creep, uint32_t *seq, bool *cal,
                        bool *cal_unproven)
{
    uint32_t w0; memcpy(&w0, r, 4);
    if (w0 == 0xFFFFFFFFu) {
        bool erased = true;
        for (uint32_t i = 4; i < MS_RECORD_SIZE; i++)
            if (r[i] != 0xFFu) { erased = false; break; }
        if (erased) return 0;
    }
    if (w0 != 0x3154534Du) return 3;          /* "MST1" LE */
    memcpy(seq, r + 4, 4);
    if (r[MS_COMMIT_OFF] != 0x00u) return 2;  /* torn */
    if (r[91] < 1u || r[91] > MS_VERSION) return 3;
    if ((r[MS_CRC_OFF] | (r[MS_CRC_OFF+1]<<8)) != pf_crc16(r, MS_CRC_OFF))
        return 3;
    uint64_t cr; memcpy(&cr, r + 8, 8);
    if (!ms_energy_valid(r + 16)) return 3;
    /* Cal claimed only by v2 + marker byte; v1 records (CP003
     * forced cal_valid) and any other byte are unproven. */
    bool claimed = (r[91] == MS_VERSION && r[16 + 70] == MS_CAL_BYTE);
    *cal_unproven = r[91] < MS_VERSION
        || (!claimed && r[16 + 70] != 0x00u);
    *cal = claimed && ms_cal_valid(r + 16, cr);
    if (claimed && !*cal) *cal_unproven = true;
    if (o) {
        memcpy(o, r + 16, 64);        /* registers + remainders */
        o->phase_cal_urad = 3100;
        o->gain_q14 = DLMS_GAIN_Q14_ONE;
        o->cal_valid = false;
        *creep = 0;
        if (*cal) {
            memcpy(&o->phase_cal_urad, r + 16 + 64, 4);
            memcpy(&o->gain_q14, r + 16 + 68, 2);
            o->cal_valid = true;
            *creep = cr;
        }
        o->state_dirty = false;
    } else if (creep) {
        *creep = *cal ? cr : 0;
    }
    return 1;
}

typedef struct {
    uint32_t best_seq, seen_seq;   /* 0 = none */
    uint16_t best_sector, seen_sector;
    uint16_t used_max[MS_SECTORS];
    int16_t last_valid_slot[MS_SECTORS], last_bad_slot[MS_SECTORS];
    uint8_t flags;                 /* MS_F_* evidence */
    bool best_cal, any_record, newer_bad;
} ms_scan_t;

/* Scan both sectors. When o non-NULL, improving valid records
 * are applied to o (final = newest valid). */
static void ms_scan(const pf_ops_t *ops, dlms_objects_t *o,
                    uint64_t *creep, ms_scan_t *s, uint8_t *buf)
{
    memset(s, 0, sizeof *s);
    s->last_valid_slot[0] = s->last_valid_slot[1] = -1;
    s->last_bad_slot[0] = s->last_bad_slot[1] = -1;
    for (uint32_t sector = 0; sector < MS_SECTORS; sector++) {
        for (uint32_t slot = 0; slot < MS_RECS_PER_SECTOR; slot++) {
            if (!ops->read(ops->ctx, ms_rec_addr(sector, slot), buf,
                           MS_RECORD_SIZE)) {
                s->flags |= MS_F_READERR;
                s->used_max[sector] = slot + 1;  /* unknown: burned */
                continue;
            }
            uint64_t tc = 0; uint32_t seq = 0, peek = 0;
            bool cal = false, unproven = false;
            uint32_t w0; memcpy(&w0, buf, 4);
            bool magic = (w0 == 0x3154534Du);
            if (magic) memcpy(&peek, buf + 4, 4);
            bool improve = magic && peek != 0
                && (s->best_seq == 0 || ms_newer(peek, s->best_seq));
            int cls = ms_rec_parse(buf, improve ? o : 0, &tc, &seq,
                                   &cal, &unproven);
            if (cls == 0) continue;
            s->any_record = true;
            s->used_max[sector] = slot + 1;
            if (cls == 2) s->flags |= MS_F_TORN;
            if (cls == 3) s->flags |= MS_F_CORRUPT;
            if (cls == 1) s->last_valid_slot[sector] = (int16_t)slot;
            else s->last_bad_slot[sector] = (int16_t)slot;
            if (magic && seq != 0
                && (s->seen_seq == 0 || ms_newer(seq, s->seen_seq))) {
                s->seen_seq = seq;
                s->seen_sector = (uint16_t)sector;
            }
            if (cls == 1 && improve) {
                s->best_seq = seq;
                s->best_sector = (uint16_t)sector;
                s->best_cal = cal;
                if (o) *creep = tc;
                if (unproven) s->flags |= MS_F_CAL_UNPROVEN;
                else s->flags &= ~MS_F_CAL_UNPROVEN;
            }
        }
    }
    /* A bad record is "newer" if its seq is newer than best, or
     * (position criterion) it sits after the last valid slot of
     * the best sector -- torn seq bytes such as 0xFFFFFF02
     * would defeat wrap comparison alone. */
    s->newer_bad = (s->seen_seq != 0 && s->seen_seq != s->best_seq
                    && (s->best_seq == 0
                        || ms_newer(s->seen_seq, s->best_seq)))
        || (s->best_seq == 0 && s->any_record)
        || (s->best_seq != 0
            && s->last_bad_slot[s->best_sector]
               > s->last_valid_slot[s->best_sector]);
}

uint8_t ms_load2(const pf_ops_t *ops, dlms_objects_t *o,
                 uint64_t *creep_thresh)
{
    uint8_t buf[MS_RECORD_SIZE];
    ms_scan_t s;
    uint64_t creep = 0;
    ms_scan(ops, o, &creep, &s, buf);
    uint8_t st;
    if (s.best_seq != 0) {
        *creep_thresh = creep;
        st = (s.newer_bad || (s.flags & MS_F_READERR))
           ? MS_ROLLBACK : MS_OK;
    } else {
        memset(o, 0, 64);          /* defined uncalibrated state */
        o->phase_cal_urad = 3100;
        o->gain_q14 = DLMS_GAIN_Q14_ONE;
        o->cal_valid = false;
        o->state_dirty = false;
        *creep_thresh = 0;
        st = (!s.any_record && !(s.flags & MS_F_READERR))
           ? MS_BLANK : MS_NO_VALID;
    }
    st |= s.flags;
    o->ms_status = st;
    return st;
}
bool ms_load(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t *creep_thresh)
{
    return (ms_load2(ops, o, creep_thresh) & 7u) == MS_OK;
}

/* Save phase 1 (scan/decide): validates state, scans the log,
 * decides cal activation and the append point. On MS_OK
 * outcome packed/seq describe the record for ms_write_record
 * (packed: sector | slot<<8 | write_cal<<16 | need_erase<<17).
 * Refuses with nothing written on any log read error. */
uint8_t ms_prepare_save(const pf_ops_t *ops, dlms_objects_t *o,
                        uint64_t creep_thresh, bool provision,
                        uint32_t *packed, uint32_t *seq)
{
    if (!ms_energy_valid((const uint8_t *)o))
        return MS_REFUSED | MS_F_CORRUPT;
    bool want_cal = o->cal_valid;
    if (want_cal && !ms_cal_valid((const uint8_t *)o, creep_thresh))
        return MS_REFUSED | MS_F_CAL_UNPROVEN;
    uint8_t buf[MS_RECORD_SIZE];
    ms_scan_t s;
    ms_scan(ops, 0, 0, &s, buf);
    if (s.flags & MS_F_READERR)
        return MS_REFUSED | s.flags;  /* ordering uncertain */
    uint8_t flags = s.flags;
    /* Periodic save cannot activate cal (FW-01): only a state
     * loaded from a provisioned record (flash best_cal) or an
     * explicit provision call may write the cal marker. */
    bool write_cal = want_cal && (provision || s.best_cal);
    if (want_cal && !write_cal) {
        flags |= MS_F_CAL_REFUSED;
        o->cal_valid = false;         /* fail closed in RAM too */
    }
    /* Append after the newest seen record (torn/corrupt slots
     * are preserved, never overwritten); blank log starts at 0. */
    uint32_t sector = s.seen_seq ? s.seen_sector
                    : s.best_seq ? s.best_sector : 0;
    uint32_t slot = s.used_max[sector];
    uint32_t need_erase = 0;
    if (slot >= MS_RECS_PER_SECTOR) {
        uint32_t other = sector ^ 1u;
        /* Never erase the sector holding the newest valid
         * record (FW-02). Non-magic garbage in the target is
         * partial-erase residue of the old sector. */
        if (s.best_seq != 0 && s.best_sector == other)
            return MS_REFUSED | flags;
        sector = other;
        slot = 0;
        need_erase = 1;
    }
    uint32_t base = s.best_seq;
    if (s.seen_seq && (base == 0 || ms_newer(s.seen_seq, base)))
        base = s.seen_seq;
    *seq = base + 1u;
    if (*seq == 0) *seq = 1;          /* wrap past 0xFFFFFFFF */
    *packed = sector | (slot << 8)
            | ((uint32_t)write_cal << 16) | (need_erase << 17);
    return MS_OK | flags;
}
#endif /* MS_SAVE_ONLY */

#ifndef MS_LOAD_ONLY
/* Save phase 2 (write): erase if prepared, program record with
 * commit byte last, read back and verify CRC/seq/cal marker.
 * A record that cannot be verified is reported refused; the
 * next load flags it torn/corrupt and rolls back explicitly. */
uint8_t ms_write_record(const pf_ops_t *ops, dlms_objects_t *o,
                        uint64_t creep_thresh, uint32_t packed,
                        uint32_t seq, uint8_t flags)
{
    uint32_t sector = packed & 0xFFu, slot = (packed >> 8) & 0xFFu;
    bool write_cal = (packed >> 16) & 1u;
    if ((packed >> 17) & 1u) {
        if (!ops->erase_sector(ops->ctx, ms_rec_addr(sector, 0)))
            return MS_REFUSED | flags | MS_F_READERR;
    }
    uint8_t buf[MS_RECORD_SIZE];
    memset(buf, 0xFF, MS_RECORD_SIZE);
    buf[0]='M'; buf[1]='S'; buf[2]='T'; buf[3]='1';
    memcpy(buf + 4, &seq, 4);
    uint64_t cr = write_cal ? creep_thresh : 0;
    memcpy(buf + 8, &cr, 8);
#ifdef MS_MASK_IRQ
    /* Target: o is live g_dlms; copy + clear dirty masked so
     * the record cannot tear across a metrology window. */
    __asm__ volatile("csrci mstatus, 8");
#endif
    memcpy(buf + 16, o, 72);          /* persisted block */
    o->state_dirty = false;
#ifdef MS_MASK_IRQ
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
#endif
    if (!write_cal) {
        /* Store defined defaults, not unprovisioned tweaks. */
        uint16_t g = DLMS_GAIN_Q14_ONE; int32_t ph = 3100;
        memcpy(buf + 16 + 68, &g, 2);
        memcpy(buf + 16 + 64, &ph, 4);
    }
    buf[16 + 70] = write_cal ? MS_CAL_BYTE : 0x00u;
    buf[16 + 71] = 0x00u;
    buf[91] = MS_VERSION;
    uint16_t crc = pf_crc16(buf, MS_CRC_OFF);
    buf[MS_CRC_OFF] = (uint8_t)crc;
    buf[MS_CRC_OFF+1] = (uint8_t)(crc >> 8);
    uint32_t addr = ms_rec_addr(sector, slot);
    /* 96 B record may cross a 256 B NOR page (slots 2,5,...);
     * spi_flash program splits at page edges -- see report.
     * Commit byte is a separate final program. */
    uint8_t commit = 0x00u;
    if (!ops->program(ops->ctx, addr, buf, MS_RECORD_SIZE)
        || !ops->program(ops->ctx, addr + MS_COMMIT_OFF, &commit, 1)) {
        o->state_dirty = true;
        return MS_REFUSED | flags | MS_F_TORN;
    }
    if (!ops->read(ops->ctx, addr, buf, MS_RECORD_SIZE)) {
        o->state_dirty = true;
        return MS_REFUSED | flags | MS_F_READERR;
    }
    uint32_t rseq; memcpy(&rseq, buf + 4, 4);
    if (buf[0]!='M' || buf[MS_COMMIT_OFF] != 0x00u || rseq != seq
        || buf[16 + 70] != (write_cal ? MS_CAL_BYTE : 0x00u)
        || (buf[MS_CRC_OFF] | (buf[MS_CRC_OFF+1]<<8))
           != pf_crc16(buf, MS_CRC_OFF)) {
        o->state_dirty = true;
        return MS_REFUSED | flags | MS_F_CORRUPT;
    }
    return MS_OK | flags;
}

#if !defined(MS_SAVE_ONLY)
uint8_t ms_save2(const pf_ops_t *ops, dlms_objects_t *o,
                 uint64_t creep_thresh)
{
    uint32_t packed, seq;
    uint8_t st = ms_prepare_save(ops, o, creep_thresh, false,
                                 &packed, &seq);
    if ((st & 7u) == MS_OK)
        st = ms_write_record(ops, o, creep_thresh, packed, seq,
                             st & ~7u);
    o->ms_status = st;
    return st;
}
bool ms_save(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t creep_thresh)
{
    return (ms_save2(ops, o, creep_thresh) & 7u) == MS_OK;
}
uint8_t ms_provision_cal(const pf_ops_t *ops, dlms_objects_t *o,
                         uint64_t creep_thresh, uint32_t auth)
{
    if (auth != MS_PROVISION_MAGIC)
        return MS_REFUSED | MS_F_CAL_REFUSED;
    bool was = o->cal_valid;
    o->cal_valid = true;
    uint32_t packed, seq;
    uint8_t st = ms_prepare_save(ops, o, creep_thresh, true,
                                 &packed, &seq);
    if ((st & 7u) == MS_OK)
        st = ms_write_record(ops, o, creep_thresh, packed, seq,
                             st & ~7u);
    if ((st & 7u) != MS_OK) o->cal_valid = was;
    o->ms_status = st;
    return st;
}
#endif /* !MS_SAVE_ONLY */
#endif /* MS_LOAD_ONLY */
