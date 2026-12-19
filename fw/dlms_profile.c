/* DLMS load profile ring (milestone 5ad). See dlms_profile.h. */
#include "dlms_profile.h"

void dlms_profile_init(dlms_profile_t *p, uint32_t period_s)
{
    p->head = 0;
    p->in_use = 0;
    p->captures = 0;
    p->period_s = period_s ? period_s : DLMS_PROFILE_DEFAULT_PERIOD_S;
    p->last_slot = 0;
}

static uint32_t pack_ts(const uint8_t dt[12])
{
    uint32_t year = ((uint32_t)dt[0] << 8) | dt[1];
    uint32_t y = (year >= 2024u && year < 2024u + 64u) ? year - 2024u : 0u;
    return (y << 26) | ((uint32_t)(dt[2] & 0x0Fu) << 22)
         | ((uint32_t)(dt[3] & 0x1Fu) << 17)
         | ((uint32_t)(dt[5] & 0x1Fu) << 12)
         | ((uint32_t)(dt[6] & 0x3Fu) << 6)
         | (uint32_t)(dt[7] & 0x3Fu);
}

bool dlms_profile_maybe_capture(dlms_profile_t *p,
                                const dlms_objects_t *o,
                                const uint8_t datetime[12])
{
    if (p->period_s < 60u || (p->period_s % 60u) != 0u)
        return false;
    uint32_t period_min = p->period_s / 60u;
    if (period_min == 0u || (1440u % period_min) != 0u)
        return false;
    uint32_t minute_of_day = (uint32_t)datetime[5] * 60u + datetime[6];
    if ((minute_of_day % period_min) != 0u || datetime[7] >= 2u)
        return false;                    /* not an aligned slot */
    uint32_t ts = pack_ts(datetime);
    /* Slot identity ignores the exact second (window phase jitters
     * by a second either side of the boundary). */
    uint32_t slot = ts & ~0x3Fu;
    if (slot == p->last_slot)
        return false;                    /* already captured */
    p->last_slot = slot;

    dlms_profile_entry_t *e = &p->ring[p->head];
    e->packed_ts = ts;
    e->energy = (uint32_t)o->active_import;
    uint32_t dv = o->vrms_mv / 100u;
    e->vrms_dv = (uint16_t)(dv > 65535u ? 65535u : dv);
    e->irms_ma = (uint16_t)(o->irms_ma > 65535u ? 65535u : o->irms_ma);
    e->freq_chz = (uint16_t)(o->freq_cHz > 65535u ? 65535u : o->freq_cHz);
    e->reserved = 0;
    p->head = (uint16_t)((p->head + 1u) % DLMS_PROFILE_ENTRIES);
    if (p->in_use < DLMS_PROFILE_ENTRIES) p->in_use++;
    p->captures++;
    return true;
}

const dlms_profile_entry_t *dlms_profile_get(const dlms_profile_t *p,
                                             uint16_t i)
{
    if (i >= p->in_use) return 0;
    uint16_t start = (uint16_t)((p->head + DLMS_PROFILE_ENTRIES
                                 - p->in_use) % DLMS_PROFILE_ENTRIES);
    return &p->ring[(start + i) % DLMS_PROFILE_ENTRIES];
}

void dlms_profile_entry_datetime(const dlms_profile_entry_t *e,
                                 uint8_t out[12])
{
    uint32_t ts = e->packed_ts;
    uint32_t year = 2024u + (ts >> 26);
    out[0] = (uint8_t)(year >> 8);
    out[1] = (uint8_t)year;
    out[2] = (uint8_t)((ts >> 22) & 0x0Fu);
    out[3] = (uint8_t)((ts >> 17) & 0x1Fu);
    out[4] = 0xFFu;                      /* weekday unspecified */
    out[5] = (uint8_t)((ts >> 12) & 0x1Fu);
    out[6] = (uint8_t)((ts >> 6) & 0x3Fu);
    out[7] = (uint8_t)(ts & 0x3Fu);
    out[8] = 0u;                         /* hundredths */
    out[9] = 0x80u; out[10] = 0x00u;     /* deviation unspecified */
    out[11] = 0u;
}
