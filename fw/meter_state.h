/* Meter state persistence (CP003-05, CP004 FW-01/FW-02):
 * calibration (gain, phase, creep threshold) + energy
 * registers/remainders in SPI NOR, two 4 KB sectors at
 * MS_BASE_ADDR, append-only 96 B records, 42/sector, commit
 * byte programmed last, CRC-16 over the body.
 *
 * CP004 record version 2 separates factory-calibration validity
 * from energy-state validity (D-15 reopened: CP003 forced
 * cal_valid=true on any valid record, so an uncalibrated save
 * loaded as calibrated). The cal byte in the persisted block
 * (offset 70) is 0xA5 only in a record written by explicit
 * provisioning (ms_provision_cal) or a later periodic save of a
 * state whose cal was loaded from such a record; 0x00 means
 * uncalibrated. Any other value, a v1 (CP003) record, or
 * out-of-range gain/phase/creep rejects the CALIBRATION portion
 * only: energy is still restored, gain/phase/creep fall back to
 * defaults, cal_valid=false, and MS_F_CAL_UNPROVEN is flagged.
 * Periodic ms_save can never activate calibration: if RAM claims
 * cal_valid but the newest flash record does not, the record is
 * written uncalibrated and the RAM claim is cleared
 * (MS_F_CAL_REFUSED). Changing gain/phase via the dlms setters
 * also clears cal_valid. Prototype auth limit, stated honestly:
 * provisioning is gated by an explicit API + magic argument
 * only -- there is no cryptographic authentication, and anyone
 * who can write flash or call the provision path can activate
 * cal. Production needs the authenticated-overlay programme
 * (CP002) extended to this record / OTP cal storage.
 *
 * CP004 FW-02: load/save never conceal rollback. ms_load2 /
 * ms_save2 return an MS_* status (dlms_model.h): blank, clean,
 * rollback-to-older (newer torn/corrupt/unreadable), no-valid,
 * and flag bits for read error / torn / corrupt / cal state.
 * A save that cannot read the whole log refuses to program or
 * erase anything (ordering uncertain), and sector rollover
 * refuses to erase a sector holding a record newer than the
 * newest valid one. Sequence numbers are monotonic with
 * wrap-safe comparison ((int32)(a-b) > 0); torn/corrupt seqs
 * are never reused. Older-record recovery is therefore always
 * explicit in o->ms_status, the mailbox, and the DLMS
 * diagnostic object -- never a clean success.
 *
 * Record (little-endian, 96 B):
 *   0 magic "MST1" | 4 seq u32 | 8 creep_thresh u64
 *   16 persisted dlms_objects_t block (72 B; cal byte at +70,
 *      state_dirty byte at +71 written 0, ignored on load)
 *   88 crc16 | 90 commit | 91 version u8 (=2) | 92.. pad
 * Overlay-resident on target (STATE_LOAD/SAVE slots); host
 * tested directly. CRC-16 is integrity only, not auth. */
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

/* Explicit provisioning gate (NOT a credential -- see header). */
#define MS_PROVISION_MAGIC 0x4D534341u  /* "MSCA" */

/* Load newest valid record. Returns MS_* status and stores it
 * in o->ms_status. Energy/cal applied per the validity rules
 * above; no valid record applies defined defaults. */
uint8_t ms_load2(const pf_ops_t *ops, dlms_objects_t *o,
                 uint64_t *creep_thresh);
/* Append a record. Returns MS_OK on verified success, else a
 * status with MS_F_* flags; o->ms_status is updated either way.
 * Refuses (no program/erase) on any log read error. */
uint8_t ms_save2(const pf_ops_t *ops, dlms_objects_t *o,
                 uint64_t creep_thresh);
/* Factory provisioning: the ONLY path that activates cal.
 * Validates gain/phase/creep, requires auth==MS_PROVISION_MAGIC,
 * sets cal_valid and persists. On failure cal_valid is restored
 * to its previous value. */
uint8_t ms_provision_cal(const pf_ops_t *ops, dlms_objects_t *o,
                         uint64_t creep_thresh, uint32_t auth);

/* Two-phase save for the overlay split (CP004): prepare runs
 * in the STATE_LOAD slot (scan/decide), write in STATE_SAVE.
 * packed = sector | slot<<8 | write_cal<<16 | need_erase<<17. */
uint8_t ms_prepare_save(const pf_ops_t *ops, dlms_objects_t *o,
                        uint64_t creep_thresh, bool provision,
                        uint32_t *packed, uint32_t *seq);
uint8_t ms_write_record(const pf_ops_t *ops, dlms_objects_t *o,
                        uint64_t creep_thresh, uint32_t packed,
                        uint32_t seq, uint8_t flags);

/* CP003-compatible wrappers: true only on a clean MS_OK. A
 * rollback load therefore returns false even though older
 * energy was applied -- callers must check o->ms_status. */
bool ms_load(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t *creep_thresh);
bool ms_save(const pf_ops_t *ops, dlms_objects_t *o,
             uint64_t creep_thresh);

#endif /* METER_STATE_H */
