/* DLMS load profile (milestone 5ad): Profile Generic class 7,
 * OBIS 1.0.99.1.0.255 (IS 15959 load-profile object), captured
 * every capture_period seconds (default 1800 = 30 min, aligned to
 * the clock half-hour).
 *
 * Capture objects, in buffer order:
 *   0.0.1.0.0.255   class 8 attr 2  clock date-time
 *   1.0.1.8.0.255   class 3 attr 2  active import, 1e-2 kWh
 *   1.0.12.7.0.255  class 3 attr 2  Vrms, mV (stored 0.1 V steps)
 *   1.0.11.7.0.255  class 3 attr 2  Irms, mA (capped 65.535 A)
 *   1.0.14.7.0.255  class 3 attr 2  frequency, cHz
 *
 * PPA / storage: one entry is 16 B packed (timestamp in 32 bits,
 * Vrms decivolts, Irms/freq 16-bit) and the ring holds 48 entries
 * = 768 B SRAM = 24 h at 30 min (CP004, was 64). That is the on-chip staging ring;
 * the product profile (weeks at 30 min) belongs in the external
 * SPI NOR flash (5s/5aa boot flash, CS0) -- flushing this ring to
 * flash sectors is the next storage step, not claimed here.
 * No const tables (ROM is not data-readable, 5t lesson). */
#ifndef DLMS_PROFILE_H
#define DLMS_PROFILE_H
#include <stdint.h>
#include <stdbool.h>
#include "dlms_model.h"

#define DLMS_PROFILE_ENTRIES 48u  /* CP004: was 64; 256 B BSS
 * freed funds overlay window + stack margin. Flash log
 * (21760 entries) is authoritative; ring is staging:
 * 48 = 24 h at 30 min. */
#define DLMS_PROFILE_DEFAULT_PERIOD_S 1800u

typedef struct {
    uint32_t packed_ts;   /* (year-2024)<<26 | mon<<22 | day<<17 |
                             hour<<12 | min<<6 | sec */
    uint32_t energy;      /* active import, 1e-2 kWh */
    uint16_t vrms_dv;     /* decivolts: GET returns vrms_dv*100 mV */
    uint16_t irms_ma;     /* capped at 65535 */
    uint16_t freq_chz;
    uint16_t reserved;
} dlms_profile_entry_t;   /* 16 B */

typedef struct {
    dlms_profile_entry_t ring[DLMS_PROFILE_ENTRIES];
    uint16_t head;        /* next write index */
    uint16_t in_use;      /* valid entries, saturates at capacity */
    uint32_t captures;    /* total captures since init (incl. overwritten) */
    uint32_t period_s;    /* capture_period attribute */
    uint32_t last_slot;   /* packed_ts of last capture, 0 = none */
} dlms_profile_t;

void dlms_profile_init(dlms_profile_t *p, uint32_t period_s);

/* Call after each metrology window with the current COSEM
 * date-time (12 B, as dlms_hdlc clock_fn produces). Captures when
 * the time is aligned to period_s (minute-of-day multiple of the
 * period, second < 2 because windows land every 2 s) and this slot
 * was not already captured. Returns true if an entry was stored.
 * period_s must be a whole number of minutes dividing a day;
 * anything else never captures (returns false). */
bool dlms_profile_maybe_capture(dlms_profile_t *p,
                                const dlms_objects_t *o,
                                const uint8_t datetime[12]);

/* Entry i in chronological order (0 = oldest retained), or NULL
 * if i >= in_use. */
const dlms_profile_entry_t *dlms_profile_get(const dlms_profile_t *p,
                                             uint16_t i);

/* Expand a packed timestamp back to COSEM date-time (12 B);
 * weekday/deviation unspecified, hundredths 0. */
void dlms_profile_entry_datetime(const dlms_profile_entry_t *e,
                                 uint8_t out[12]);

#endif /* DLMS_PROFILE_H */
