/* keychange.c - counter freshness + seq+1 ping-pong key change.
 * spec_checker counter_fresh_check + REPORT S1.5. sec_provision()/crypto
 * is existing gc'd code [M], excluded from these bytes (flagged). */
#include "sec_t07.h"

#define SEC_TX_RESERVE 1024u    /* [M] class bound, spec_checker */

int counter_fresh_check(uint32_t rx_ic, uint32_t rx_persisted_last,
                        int has_persisted_last, uint32_t prov_seq,
                        uint32_t ic_prov_seq) {
    if (prov_seq != ic_prov_seq)
        return FRESH_STALE_SEQ;
    if (rx_ic >= 0xFFFFFFFFu - SEC_TX_RESERVE + 1u)
        return FRESH_EXHAUSTION;        /* rekey, never wrap */
    if (has_persisted_last && rx_ic <= rx_persisted_last)
        return FRESH_REPLAY;            /* replay / not monotonic */
    return FRESH_OK;
}

void keychange_init(keychange_state_t *st, uint32_t cur_seq, uint32_t slot) {
    st->cur_seq = cur_seq;
    st->pending_seq = 0;
    st->cur_slot = (uint8_t)(slot & 1u);
    st->pending_valid = 0;
}

int keychange_begin(keychange_state_t *st, uint32_t new_seq) {
    if (st->pending_valid)
        return -1;
    if (st->cur_seq == 0xFFFFFFFFu)
        return -1;                      /* seq exhaustion: never wrap */
    if (new_seq != st->cur_seq + 1u)
        return -1;  /* counter reset only via seq change, exactly +1 */
    st->pending_seq = new_seq;
    st->pending_valid = 1;
    return 0;
}

int keychange_commit(keychange_state_t *st, int verify_ok) {
    if (!st->pending_valid)
        return -1;
    st->pending_valid = 0;
    if (!verify_ok)
        return -1;  /* torn/unverified newest fails closed, old kept */
    st->cur_seq = st->pending_seq;
    st->cur_slot ^= 1u;         /* ping-pong; old erased only now */
    return 0;
}
