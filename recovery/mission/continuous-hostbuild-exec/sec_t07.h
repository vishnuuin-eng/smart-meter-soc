/* T-07 security: authz + audit + key-change, host-build cap1 measurement.
 * Faithful C translation of continuous-offline10-sec-dft-por/spec_checker.py
 * (COMMANDS, DENY, authz_decide, MUTATION_ORDER, counter_fresh_check) and
 * REPORT.md S1.4 audit record / S1.5 FW split. Measurement only: NOT
 * production firmware, no fw/ edits, not integrated, not adopted.
 * Scope assumption (NOT owner-approved picks): 6A DLMS channels declared
 * explicitly in table, 6B FW-only (no MMIO), 6C HW commit sequencer
 * (commit = transport callback trigger; sequencer RTL not in FW bytes).
 */
#ifndef SEC_T07_H
#define SEC_T07_H
#include <stdint.h>
#include <stddef.h>

/* Roles [P]: 0 none, 1 read, 2 operator, 3 admin/cal, 4 factory. */
enum { ROLE_NONE = 0, ROLE_READ = 1, ROLE_OPERATOR = 2,
       ROLE_ADMIN = 3, ROLE_FACTORY = 4 };
/* Lifecycles, spec_checker LIFECYCLES order. */
enum { LC_VIRGIN = 0, LC_PROVISIONED_UNLOCKED = 1,
       LC_LOCKED_FIELD = 2, LC_DECOMMISSIONED = 3 };
/* Commands, spec_checker COMMANDS order (10). */
enum { CMD_READ_ENERGY = 0, CMD_READ_LOG, CMD_SET_TIME, CMD_TARIFF_WRITE,
       CMD_RELAY_CONTROL, CMD_CAL_WRITE, CMD_KEY_CHANGE, CMD_FW_UPDATE,
       CMD_FACTORY_PROVISION, CMD_TRIM_WRITE, CMD_COUNT };
/* Deny mask bits, spec_checker DENY (internal diagnostics only; wire
 * response is one generic refusal, reason must not be an oracle). */
enum { DENY_DECOMMISSIONED = 1, DENY_FACTORY_CLOSED_IN_FIELD = 2,
       DENY_UNAUTHENTICATED = 4, DENY_ROLE = 8, DENY_COUNTER_NOT_FRESH = 16,
       DENY_AUDIT_NOT_READY = 32, DENY_UNKNOWN_COMMAND = 64,
       DENY_BROWNOUT = 128 };
/* 6A assumption: channels declared per command. Values are placeholders
 * for sizing only; licensed DLMS profile D-06 may override [U]. */
enum { CH_LOCAL = 1, CH_REMOTE = 2, CH_FACTORY = 4 };
/* Mutation phases, spec_checker MUTATION_ORDER + DENIED terminator. */
enum { PH_RECEIVED = 0, PH_AUTHZ_OK, PH_AUDIT_RESERVED,
       PH_COUNTER_PERSISTED, PH_EXECUTED, PH_AUDIT_COMMITTED, PH_REPLIED,
       PH_DENIED };

/* Returns deny mask; allow iff mask == 0. Unknown cmd -> DENY_UNKNOWN
 * alone (spec returns immediately). */
uint32_t authz_decide(uint32_t cmd, uint32_t role, int auth_ok,
                      int counter_fresh, uint32_t lifecycle,
                      int audit_ready, int brownout);
int authz_channel_allowed(uint32_t cmd, uint32_t channel);
int authz_is_mutating(uint32_t cmd);
int authz_mutation_trace_ok(const uint8_t *events, uint32_t n);

/* Audit record, REPORT S1.4: exactly 32 B (128/sector geometry [M]).
 * CRC16 is anti-tear only, not tamper-evidence (MAC custody [U]). */
typedef struct {
    uint32_t seq;
    uint8_t cmd, role, result, lifecycle;
    uint32_t counter;
    uint32_t rtc_time;
    uint8_t flags;              /* incl. time_valid */
    uint8_t reserved[11];
    uint16_t crc16;
    uint8_t commit;             /* 0 = reserved/torn, 0xA5 = committed */
    uint8_t pad;
} audit_record_t;
_Static_assert(sizeof(audit_record_t) == 32, "audit record must be 32 B");
enum { AUDIT_RESULT_PENDING = 0xFF, AUDIT_COMMIT_MARK = 0xA5 };
/* Transport over existing pf_ops_t class interface [M pattern]; under 6C
 * assumption this triggers the HW commit sequencer. Returns 0 on success. */
typedef int (*audit_write_fn)(uint32_t slot, const audit_record_t *rec);

void audit_init(uint32_t capacity_records, audit_write_fn write_fn,
                uint32_t first_seq);
int audit_ready(void);          /* space reservable before execute [P] */
int32_t audit_reserve(uint32_t cmd, uint32_t role, uint32_t lifecycle,
                      uint32_t counter, uint32_t rtc_time, uint32_t flags);
int audit_commit(uint32_t result);
void audit_note_denied(void);   /* RAM count + flag, no NOR wear [P] */
uint32_t audit_denied_count(void);
uint32_t audit_head_slot(void);

/* Counter freshness, spec_checker counter_fresh_check. Reason codes: */
enum { FRESH_OK = 0, FRESH_STALE_SEQ = 1, FRESH_EXHAUSTION = 2,
       FRESH_REPLAY = 3 };
int counter_fresh_check(uint32_t rx_ic, uint32_t rx_persisted_last,
                        int has_persisted_last, uint32_t prov_seq,
                        uint32_t ic_prov_seq);
/* Key-change seq+1 ping-pong [P on M pattern]: old record erased only
 * after new verifies; torn/unverified newest fails closed; counter
 * reset only via seq change. Crypto/sec_provision() itself is existing
 * code (currently gc'd out [M]) and is NOT in these bytes. */
typedef struct {
    uint32_t cur_seq;
    uint32_t pending_seq;
    uint8_t cur_slot;           /* 0/1 ping-pong */
    uint8_t pending_valid;
} keychange_state_t;
void keychange_init(keychange_state_t *st, uint32_t cur_seq, uint32_t slot);
int keychange_begin(keychange_state_t *st, uint32_t new_seq);
int keychange_commit(keychange_state_t *st, int verify_ok);
#endif
