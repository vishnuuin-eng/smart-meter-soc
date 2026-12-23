/* Load-profile flash log core (5ae): see profile_flash.h. */
#include "profile_flash.h"

#define HDR_SIZE 16u
#define REC_CRC_OFF 20u
#define REC_COMMIT_OFF 22u

uint16_t pf_crc16(const uint8_t *p, uint32_t n)
{   /* CRC-16/CCITT-FALSE, bitwise; shared with sec_store (5ak) */
    uint16_t c = 0xFFFFu;
    while (n--) {
        c ^= (uint16_t)*p++ << 8;
        for (int i = 0; i < 8; i++)
            c = (c & 0x8000u) ? (uint16_t)((c << 1) ^ 0x1021u)
                              : (uint16_t)(c << 1);
    }
    return c;
}
/* noinline: byte-access helpers are called from many sites;
 * outlining them saves ~200 B of firmware text (5ak, 16 KB
 * imem budget). Cold paths only (boot / per-frame persist). */
__attribute__((noinline)) static void put32(uint8_t *p, uint32_t v)
{ p[0]=v; p[1]=v>>8; p[2]=v>>16; p[3]=v>>24; }
__attribute__((noinline)) static uint32_t get32(const uint8_t *p)
{ return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24); }
__attribute__((noinline)) static void put16(uint8_t *p, uint16_t v) { p[0]=v; p[1]=v>>8; }
__attribute__((noinline)) static uint16_t get16(const uint8_t *p) { return p[0] | ((uint16_t)p[1]<<8); }

static uint32_t sector_addr(const profile_flash_t *pf, uint16_t s)
{ return pf->base + (uint32_t)s * PF_SECTOR_SIZE; }
static uint32_t rec_addr(const profile_flash_t *pf, uint16_t s, uint16_t slot)
{ return sector_addr(pf, s) + HDR_SIZE + (uint32_t)slot * PF_RECORD_SIZE; }

/* Read+validate a sector header; returns sector_seq or 0 if invalid. */
static uint32_t read_header(profile_flash_t *pf, uint16_t s, bool *io_ok)
{
    uint8_t h[HDR_SIZE];
    *io_ok = pf->ops->read(pf->ops->ctx, sector_addr(pf, s), h, HDR_SIZE);
    if (!*io_ok) return 0;
    if (h[0]!='P' || h[1]!='R' || h[2]!='O' || h[3]!='F') return 0;
    if (get16(h+8) != 1u || get16(h+10) != PF_RECORD_SIZE) return 0;
    if (h[14] != 0x00u) return 0;                    /* uncommitted */
    if (get16(h+12) != pf_crc16(h, 12)) return 0;
    return get32(h+4);
}

/* write_header/refresh_oldest serve only pf_init + pf_append:
 * excluded from the imem build when both run from overlay
 * slots (5be/5bf), present in either payload build. */
#if !defined(PF_INIT_IN_OVERLAY) || !defined(PF_APPEND_IN_OVERLAY)
static bool write_header(profile_flash_t *pf, uint16_t s, uint32_t seq)
{
    uint8_t h[HDR_SIZE];
    for (int i = 0; i < (int)HDR_SIZE; i++) h[i] = 0xFFu;
    h[0]='P'; h[1]='R'; h[2]='O'; h[3]='F';
    put32(h+4, seq); put16(h+8, 1u); put16(h+10, PF_RECORD_SIZE);
    put16(h+12, pf_crc16(h, 12));
    if (!pf->ops->program(pf->ops->ctx, sector_addr(pf, s), h, HDR_SIZE))
        return false;
    uint8_t commit = 0x00u;
    return pf->ops->program(pf->ops->ctx, sector_addr(pf, s) + 14u,
                            &commit, 1u);
}

#endif /* write_header overlay guard */

/* Classify a record slot: 1 valid committed, 0 empty (all 0xFF),
 * -1 torn/uncommitted/corrupt (burned slot, skip it). */
static int read_record(profile_flash_t *pf, uint16_t s, uint16_t slot,
                       uint8_t rec[PF_RECORD_SIZE], bool *io_ok)
{
    *io_ok = pf->ops->read(pf->ops->ctx, rec_addr(pf, s, slot),
                           rec, PF_RECORD_SIZE);
    if (!*io_ok) return -1;
    bool empty = true;
    for (int i = 0; i < (int)PF_RECORD_SIZE; i++)
        if (rec[i] != 0xFFu) { empty = false; break; }
    if (empty) return 0;
    if (rec[REC_COMMIT_OFF] != 0x00u) return -1;
    if (get16(rec+REC_CRC_OFF) != pf_crc16(rec, REC_CRC_OFF)) return -1;
    return 1;
}

static void unpack_entry(const uint8_t *p, dlms_profile_entry_t *e)
{
    e->packed_ts = get32(p);      e->energy = get32(p+4);
    e->vrms_dv = get16(p+8);      e->irms_ma = get16(p+10);
    e->freq_chz = get16(p+12);    e->reserved = get16(p+14);
}

/* Valid sector with the smallest sector_seq (oldest data).
 * Returns false on transport error; *out = 0 if none valid. */
static bool oldest_sector(profile_flash_t *pf, uint16_t *out)
{
    uint32_t oldest_hdr = 0xFFFFFFFFu;
    *out = 0;
    for (uint16_t s = 0; s < pf->nsectors; s++) {
        bool ok; uint32_t ss = read_header(pf, s, &ok);
        if (!ok) return false;
        if (ss && ss < oldest_hdr) { oldest_hdr = ss; *out = s; }
    }
    return true;
}

/* Oldest retained seq: first valid record of the oldest sector. */
#if !defined(PF_INIT_IN_OVERLAY) || !defined(PF_APPEND_IN_OVERLAY)
static bool refresh_oldest(profile_flash_t *pf)
{
    uint16_t oldest;
    if (!oldest_sector(pf, &oldest)) return false;
    uint8_t rec[PF_RECORD_SIZE];
    for (uint16_t slot = 0; slot < PF_RECS_PER_SECTOR; slot++) {
        bool ok; int k = read_record(pf, oldest, slot, rec, &ok);
        if (!ok) return false;
        if (k == 1) { pf->oldest_seq = get32(rec); return true; }
        if (k == 0) break;      /* empty oldest sector: use next_seq */
    }
    pf->oldest_seq = pf->next_seq;
    return true;
}

#endif /* refresh_oldest overlay guard */

/* 5be: in the imem firmware build (PF_INIT_IN_OVERLAY) pf_init
 * is excluded and runs from the BOOT overlay slot instead
 * (fw/overlay_boot.c includes this file without the define);
 * host tests compile it normally. Single source, no copy. */
#ifndef PF_INIT_IN_OVERLAY
bool pf_init(profile_flash_t *pf, const pf_ops_t *ops,
             uint32_t base, uint16_t nsectors)
{
    pf->ops = ops; pf->base = base; pf->nsectors = nsectors;
    pf->ready = false; pf->next_seq = 0; pf->oldest_seq = 0;
    if (!ops || nsectors < 2u) return false;

    uint16_t head = 0; uint32_t head_seq = 0;
    for (uint16_t s = 0; s < nsectors; s++) {
        bool ok; uint32_t ss = read_header(pf, s, &ok);
        if (!ok) return false;
        if (ss > head_seq) { head_seq = ss; head = s; }
    }
    if (head_seq == 0) {                 /* blank partition: format */
        if (!ops->erase_sector(ops->ctx, base)) return false;
        pf->head_sector = 0; pf->head_slot = 0; pf->head_sector_seq = 1;
        if (!write_header(pf, 0, 1u)) return false;
        pf->ready = true;
        return true;
    }
    pf->head_sector = head; pf->head_sector_seq = head_seq;
    pf->head_slot = PF_RECS_PER_SECTOR;  /* assume full until proven */
    uint8_t rec[PF_RECORD_SIZE];
    for (uint16_t slot = 0; slot < PF_RECS_PER_SECTOR; slot++) {
        bool ok; int k = read_record(pf, head, slot, rec, &ok);
        if (!ok) return false;
        if (k == 1) pf->next_seq = get32(rec) + 1u;
        else if (k == 0) { pf->head_slot = slot; break; }
        /* torn slot: burned, keep scanning for the append point */
    }
    if (!refresh_oldest(pf)) return false;
    pf->ready = true;
    return true;
}
#endif /* PF_INIT_IN_OVERLAY */

/* 5bf: pf_append runs from the FLUSH overlay slot in the imem
 * firmware build (PF_APPEND_IN_OVERLAY); host tests and the
 * payload build compile it normally. */
#ifndef PF_APPEND_IN_OVERLAY
bool pf_append(profile_flash_t *pf, const dlms_profile_entry_t *e)
{
    if (!pf->ready) return false;
    if (pf->head_slot >= PF_RECS_PER_SECTOR) {
        uint16_t next = (uint16_t)((pf->head_sector + 1u) % pf->nsectors);
        if (!pf->ops->erase_sector(pf->ops->ctx, sector_addr(pf, next)))
            return false;
        pf->head_sector = next; pf->head_slot = 0;
        pf->head_sector_seq++;
        if (!write_header(pf, next, pf->head_sector_seq)) return false;
        if (!refresh_oldest(pf)) return false;   /* oldest just erased */
    }
    uint8_t rec[PF_RECORD_SIZE];
    for (int i = 0; i < (int)PF_RECORD_SIZE; i++) rec[i] = 0xFFu;
    put32(rec, pf->next_seq);
    put32(rec+4, e->packed_ts);  put32(rec+8, e->energy);
    put16(rec+12, e->vrms_dv);   put16(rec+14, e->irms_ma);
    put16(rec+16, e->freq_chz);  put16(rec+18, e->reserved);
    put16(rec+REC_CRC_OFF, pf_crc16(rec, REC_CRC_OFF));
    uint32_t addr = rec_addr(pf, pf->head_sector, pf->head_slot);
    bool ok = pf->ops->program(pf->ops->ctx, addr, rec, PF_RECORD_SIZE);
    uint8_t commit = 0x00u;
    if (ok) ok = pf->ops->program(pf->ops->ctx, addr + REC_COMMIT_OFF,
                                  &commit, 1u);
    if (ok) {                            /* verify before trusting it */
        uint8_t back[PF_RECORD_SIZE]; bool io;
        ok = read_record(pf, pf->head_sector, pf->head_slot, back, &io) == 1
             && get32(back) == pf->next_seq;
    }
    pf->head_slot++;                     /* slot consumed either way */
    pf->next_seq++;                      /* seq consumed either way */
    return ok;
}

#endif /* PF_APPEND_IN_OVERLAY */

uint32_t pf_count(const profile_flash_t *pf)
{
    return pf->ready ? pf->next_seq - pf->oldest_seq : 0u;
}

bool pf_iter_init(pf_iter_t *it, profile_flash_t *pf)
{
    if (!pf->ready) return false;
    uint16_t oldest;
    if (!oldest_sector(pf, &oldest)) return false;
    it->pf = pf; it->sector = oldest; it->slot = 0;
    it->left = pf->nsectors;
    return true;
}

bool pf_iter_next(pf_iter_t *it, dlms_profile_entry_t *out,
                  uint32_t *seq_out)
{
    profile_flash_t *pf = it->pf;
    uint8_t rec[PF_RECORD_SIZE];
    while (it->left) {
        uint16_t s = it->sector;
        uint16_t limit = s == pf->head_sector ? pf->head_slot
                                              : PF_RECS_PER_SECTOR;
        if (it->slot == 0) {              /* entering a sector */
            bool ok; uint32_t ss = read_header(pf, s, &ok);
            if (!ok) return false;
            if (!ss) limit = 0;           /* invalid: skip sector */
        }
        if (it->slot >= limit) {          /* sector finished */
            it->sector = (uint16_t)((s + 1u) % pf->nsectors);
            it->slot = 0; it->left--;
            if (s == pf->head_sector) return false;  /* head is last */
            continue;
        }
        bool ok; int k = read_record(pf, s, it->slot++, rec, &ok);
        if (!ok) return false;
        if (k == 0) it->slot = limit;     /* rest of sector empty */
        else if (k == 1) {
            unpack_entry(rec + 4, out);
            if (seq_out) *seq_out = get32(rec);
            return true;
        }                                 /* torn: skip */
    }
    return false;
}

bool pf_get(profile_flash_t *pf, uint32_t i,
            dlms_profile_entry_t *out, uint32_t *seq_out)
{
    pf_iter_t it;
    if (!pf_iter_init(&it, pf)) return false;
    while (pf_iter_next(&it, out, seq_out))
        if (i-- == 0) return true;
    return false;
}

