/* Meter state persistence (CP003-05): calibration (gain, phase,
 * creep threshold) + energy registers/remainders in SPI NOR.
 *
 * Pre-CP003 none of this persisted: gain was hardcoded 1.0, phase
 * cal reset to the 3100 urad intrinsic default, creep threshold
 * was disabled (0), and energy registers zeroed on every boot --
 * a power cut lost all accumulated energy.
 *
 * Flash: two 4 KB sectors at MS_BASE_ADDR (0x0C9000, above the
 * overlay sectors 0x0C4000-0x0C9000; event/billing logs move above
 * 0x0CB000). Append-only circular log of 96 B records, 42/sector,
 * commit byte programmed last, CRC-16 (pf_crc16) over the body --
 * same torn-write discipline as profile_flash/sec_store. A torn
 * or corrupt newest record falls back to the previous valid one
 * (energy rollback bounded by the save cadence); no valid record
 * is the defined uncalibrated state (defaults, cal_valid=false),
 * never a silent claim of calibration.
 *
 * Record (little-endian, 96 B):
 *   0 magic "MST1" | 4 seq u32 | 8 creep_thresh u64
 *   16 persisted dlms_objects_t block (72 B: registers,
 *      remainders, phase_cal_urad, gain_q14 -- see dlms_model.h)
 *   88 crc16 | 90 commit | 91 version u8 | 92.. pad
 * cal_valid/state_dirty bytes inside the block are ignored on
 * load (forced true/false respectively).
 * Validation on load AND save: gain in DLMS_GAIN_Q14_MIN..MAX,
 * phase within +-35000 urad, creep <= 2^48, registers >= 0,
 * remainders in [0, 2^56). Anything else is rejected, not clamped
 * into a plausible-looking calibration.
 *
 * This code is NOT resident in imem: load and save run from
 * separate overlay slots (fw/overlay_state_load.c 0x0C8800,
 * fw/overlay_state_save.c 0x0C9000; combined payload exceeded the
 * 1 KB window) at boot and on the save cadence from the main
 * loop (never the ISR).
 * CRC-16 is integrity/anti-tear only, not authentication: a
 * tampered record with a recomputed CRC would be accepted.
 * Production needs the authenticated-overlay programme (CP002
 * AUTHENTICATED_OVERLAY_DESIGN.md) extended to this record, or
 * calibration in OTP/secure storage -- flagged, not claimed. */
#ifndef METER_STATE_H
#define METER_STATE_H
#include <stdint.h>
#include <stdbool.h>
#include "dlms_model.h"
#include "profile_flash.h"   /* pf_ops_t, pf_crc16 */

#define MS_BASE_ADDR   0x0CA000u
#define MS_SECTORS     2u
#define MS_RECORD_SIZE 96u
#define MS_RECS_PER_SECTOR (4096u / MS_RECORD_SIZE)  /* 42 */

/* Load newest valid record into *o and *creep_thresh, setting
 * o->cal_valid. On no valid record / transport error: resets *o
 * to dlms_init defaults, *creep_thresh=0, cal_valid=false, and
 * returns false. Call once at boot before interrupts enable. */
bool ms_load(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t *creep_thresh);

/* Append a record of *o + creep_thresh. Validates first (false =
 * invalid state or transport failure). On target (MS_MASK_IRQ,
 * defined by fw/overlay_state_save.c) *o may be live g_dlms: the
 * persisted block is copied and state_dirty cleared with
 * interrupts masked, so the record cannot tear across a window;
 * on failure state_dirty is restored. Host callers must keep *o
 * stable during the call. */
bool ms_save(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t creep_thresh);

#endif /* METER_STATE_H */
