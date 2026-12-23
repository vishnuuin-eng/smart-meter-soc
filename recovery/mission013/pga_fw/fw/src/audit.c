/* audit.c - reserve/commit 32 B ring record, REPORT S1.3/S1.4.
 * Slot is reserved before execute; audit-full denies the mutation
 * (authz AUDIT_NOT_READY). Denied mutations counted in RAM only. */
#include "sec_t07.h"

static audit_record_t g_pending;
static audit_write_fn g_write;
static uint32_t g_capacity, g_head, g_next_seq, g_denied;
static uint8_t g_reserved;

static uint16_t crc16_ccitt(const uint8_t *p, uint32_t n) {
    uint16_t crc = 0xFFFFu;
    for (uint32_t i = 0; i < n; i++) {
        crc ^= (uint16_t)p[i] << 8;
        for (int b = 0; b < 8; b++)
            crc = (crc & 0x8000u) ? (uint16_t)((crc << 1) ^ 0x1021u)
                                  : (uint16_t)(crc << 1);
    }
    return crc;
}

void audit_init(uint32_t capacity_records, audit_write_fn write_fn,
                uint32_t first_seq) {
    g_capacity = capacity_records;
    g_write = write_fn;
    g_head = 0;
    g_next_seq = first_seq;
    g_denied = 0;
    g_reserved = 0;
}

int audit_ready(void) {
    return g_capacity != 0 && g_write != NULL && !g_reserved;
}

int32_t audit_reserve(uint32_t cmd, uint32_t role, uint32_t lifecycle,
                      uint32_t counter, uint32_t rtc_time, uint32_t flags) {
    if (!audit_ready())
        return -1;
    uint8_t *raw = (uint8_t *)&g_pending;
    for (uint32_t i = 0; i < sizeof(g_pending); i++)
        raw[i] = 0;
    g_pending.seq = g_next_seq;
    g_pending.cmd = (uint8_t)cmd;
    g_pending.role = (uint8_t)role;
    g_pending.result = AUDIT_RESULT_PENDING;
    g_pending.lifecycle = (uint8_t)lifecycle;
    g_pending.counter = counter;
    g_pending.rtc_time = rtc_time;
    g_pending.flags = (uint8_t)flags;
    g_pending.commit = 0;       /* torn until commit mark lands */
    g_reserved = 1;
    return (int32_t)g_head;
}

int audit_commit(uint32_t result) {
    if (!g_reserved)
        return -1;
    g_pending.result = (uint8_t)result;
    /* CRC over everything before the crc16 field (anti-tear only). */
    g_pending.crc16 = crc16_ccitt((const uint8_t *)&g_pending,
                                  offsetof(audit_record_t, crc16));
    g_pending.commit = AUDIT_COMMIT_MARK;
    int rc = g_write(g_head, &g_pending);
    g_reserved = 0;
    if (rc != 0)
        return rc;              /* slot not advanced: fail closed */
    g_head++;
    if (g_head >= g_capacity)
        g_head = 0;             /* ring wrap */
    g_next_seq++;
    return 0;
}

void audit_note_denied(void) { g_denied++; }
uint32_t audit_denied_count(void) { return g_denied; }
uint32_t audit_head_slot(void) { return g_head; }
