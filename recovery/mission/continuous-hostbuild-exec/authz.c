/* authz.c - deny-by-default authorization, spec_checker.py translation. */
#include "sec_t07.h"

typedef struct { uint8_t min_role, mutating, factory, channels; } cmd_t;
/* COMMANDS (min_role, mutating) unchanged from offline9; factory =
 * FACTORY_CMDS; channels = 6A declared-channel assumption (placeholder
 * values, sizing only). Role table is data, not code structure [P]. */
static const cmd_t k_cmds[CMD_COUNT] = {
    {1, 0, 0, CH_LOCAL | CH_REMOTE},              /* read_energy */
    {2, 0, 0, CH_LOCAL | CH_REMOTE},              /* read_log */
    {2, 1, 0, CH_LOCAL | CH_REMOTE},              /* set_time */
    {2, 1, 0, CH_LOCAL | CH_REMOTE},              /* tariff_write */
    {2, 1, 0, CH_LOCAL | CH_REMOTE},              /* relay_control */
    {3, 1, 0, CH_LOCAL},                          /* cal_write */
    {3, 1, 0, CH_LOCAL | CH_REMOTE},              /* key_change */
    {3, 1, 0, CH_LOCAL | CH_REMOTE},              /* fw_update */
    {4, 1, 1, CH_FACTORY},                        /* factory_provision */
    {4, 1, 1, CH_FACTORY},                        /* trim_write */
};

uint32_t authz_decide(uint32_t cmd, uint32_t role, int auth_ok,
                      int counter_fresh, uint32_t lifecycle,
                      int audit_ready, int brownout) {
    if (cmd >= CMD_COUNT)
        return DENY_UNKNOWN_COMMAND;
    const cmd_t *c = &k_cmds[cmd];
    uint32_t mask = 0;
    if (lifecycle == LC_DECOMMISSIONED)
        mask |= DENY_DECOMMISSIONED;
    if (c->factory && lifecycle == LC_LOCKED_FIELD)
        mask |= DENY_FACTORY_CLOSED_IN_FIELD;
    if (!auth_ok)
        mask |= DENY_UNAUTHENTICATED;
    if (role < c->min_role)
        mask |= DENY_ROLE;
    if (c->mutating && !counter_fresh)
        mask |= DENY_COUNTER_NOT_FRESH;
    if (c->mutating && !audit_ready)
        mask |= DENY_AUDIT_NOT_READY;
    if (c->mutating && brownout)
        mask |= DENY_BROWNOUT;
    return mask;
}

int authz_channel_allowed(uint32_t cmd, uint32_t channel) {
    if (cmd >= CMD_COUNT)
        return 0;
    return (k_cmds[cmd].channels & channel) != 0;
}

int authz_is_mutating(uint32_t cmd) {
    if (cmd >= CMD_COUNT)
        return 0;
    return k_cmds[cmd].mutating;
}

/* check_mutation_trace: strictly-ordered subsequence of MUTATION_ORDER
 * ending REPLIED with no phase missing, or DENIED before EXECUTED. */
int authz_mutation_trace_ok(const uint8_t *events, uint32_t n) {
    uint32_t seen = 0;          /* bitmask of phases 0..6 */
    int last = -1, denied = 0, executed = 0;
    for (uint32_t i = 0; i < n; i++) {
        uint8_t e = events[i];
        if (e == PH_DENIED) { denied = 1; continue; }
        if (e > PH_REPLIED)
            return 0;
        if ((int)e <= last)     /* out-of-order or repeated */
            return 0;
        last = e;
        seen |= 1u << e;
        if (e == PH_EXECUTED)
            executed = 1;
    }
    if (denied)
        return !executed;
    if (n == 0 || events[n - 1] != PH_REPLIED)
        return 0;
    return seen == 0x7Fu;       /* all 7 phases present */
}
