#!/usr/bin/env python3
"""Generate src/main085.c from production fw/main.c by explicit
asserted replacements. Everything not replaced is verbatim
production (ISR, mailbox, clock, boot sequence, main loop)."""
import pathlib, re, sys
B = pathlib.Path(__file__).resolve().parents[3]
D = pathlib.Path(__file__).resolve().parents[1]
s = (B / "fw/main.c").read_text()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, f"count {c} != {n} for {old[:80]!r}"
    s = s.replace(old, new)

rep('''#include "sec_store.h"
#include "overlay.h"
#include "overlay_dlms.h"
#include "dlms_block.h"  /* CP002-06 block phase ops */''',
'''#include "sec_store.h"
#include "ctx085.h"
#include "../../mission069_rtlfw/fw/overlay2.h"
/* M085 candidate resident: production main.c with overlay
 * dispatch remapped to 5+3 leaf slots (see ctx085.h).
 * ISR/metrology/mailbox/clock/boot order/main loop verbatim
 * except HOT tags and slot-call substitutions asserted in
 * scripts/gen_main.py. No auth/metering/safety path removed:
 * sec_init/persist/reseed, state load/save, pf init/append,
 * SET/LCD all still run, from slots. */''')

# HOT tags: ISR path must stay bank0 during overlay loads.
rep("static void mailbox_sync(", "HOT static void mailbox_sync(")
rep("void metrology_window_isr(void)", "HOT void metrology_window_isr(void)")
rep("static void dlms_clock(uint8_t out[12])\n{",
    "HOT static void dlms_clock(uint8_t out[12])\n{")

# Replace old overlay dispatch + hooks (overlay_run..blk_hook end,
# i.e. from 'static overlay_ctx_t' to service_dlms comment) with
# M085 dispatch. Production hooks' semantics live in
# hdlc_res085.c handle085 (SET temp-failure etc).
start = s.index("static overlay_ctx_t g_ovl_ctx;")
end = s.index("/* Service DLMS HDLC bytes")
s = s[:start] + '''ctx085_t g_ctx085;
static uint8_t g_stage085[DLMS_MAX_FRAME];
static bool g_flash_ok085;

/* M085 slot dispatch. Gated on JEDEC-valid flash exactly as
 * production overlay_run gated on g_pf_ops.read: without a
 * plausible flash part every slot degrades fail-closed and no
 * SPI traffic is generated. HW assist loads+MAC-verifies;
 * overlay2_call is HOT (poll loop in bank0). */
int res_overlay_run(uint32_t slot, uint8_t kind)
{
    if (!g_flash_ok085) return -1;
    g_ctx085.o.kind = kind;
    return overlay2_call(slot, &g_ctx085);
}

/* Production sec_needs_persist (sec_store.c:166-171) inlined
 * resident so the per-frame check does not reload the SEC
 * slot; logic identical, keep in sync. */
static bool sec_needs_persist_res(const sec_store_t *sec)
{
    if (!sec->ready) return false;
    if (sec->rx_ic_last != sec->rx_persisted) return true;
    return sec->tx_ceiling - sec->tx_ic < 64u;
}

''' + s[end:]

# service_dlms persist path
rep("if (n && sec_needs_persist(&g_sec)) {",
    "if (n && sec_needs_persist_res(&g_sec)) {")
rep('''            g_ovl_ctx.kind = OVERLAY_KIND_SEC_PERSIST;
            if (overlay_run(OVERLAY_SLOT_SEC) != 1) {''',
'''            if (res_overlay_run(SLOT085_SEC,
                                OVERLAY_KIND_SEC_PERSIST) != 1) {''')

# boot_init ctx setup + hooks
rep('''    dlms_init(&g_dlms);
    g_ovl_ctx.dlms = &g_dlms;   /* CP004: set once, like ops/creep */
    g_ovl_ctx.sec = &g_sec;
    dlms_hdlc_init(&g_hdlc);
    g_hdlc.clock_fn = dlms_clock;
    g_hdlc.set_hook = set_hook;  /* 5be: SET via overlay payload */
    g_hdlc.aare_hook = aare_hook; /* 5bf: AARE via overlay payload */
    g_hdlc.blk_hook = blk_hook;   /* CP002-06: block via overlay */''',
'''    dlms_init(&g_dlms);
    g_ctx085.o.dlms = &g_dlms;
    g_ctx085.o.sec = &g_sec;
    g_ctx085.o.hdlc = &g_hdlc;
    g_ctx085.stage = g_stage085;
    g_ctx085.o.clock_set = dlms_clock_set;
    dlms_hdlc_init(&g_hdlc);
    g_hdlc.clock_fn = dlms_clock;
    /* M085: set/aare/blk hooks unused; resident dispatch in
     * hdlc_res085.c calls leaf slots directly. */''')

# pf_init slot
rep('''            spi_flash_ops_init(&g_pf_ops);''',
'''            spi_flash_ops_init(&g_pf_ops);
            g_flash_ok085 = true;''')
rep('''            g_ovl_ctx.kind = OVERLAY_KIND_PF_INIT;
            g_ovl_ctx.pf = &g_pf; g_ovl_ctx.ops = &g_pf_ops;
            if (overlay_run(OVERLAY_SLOT_BOOT) == 1) {''',
'''            g_ctx085.o.pf = &g_pf; g_ctx085.o.ops = &g_pf_ops;
            if (res_overlay_run(SLOT085_PF,
                                OVERLAY_KIND_PF_INIT) == 1) {''')
# state load
rep('''            g_ovl_ctx.kind = OVERLAY_KIND_STATE_LOAD;
            g_ovl_ctx.creep_thresh = &g_creep_thresh;
            {
                int st = overlay_run(OVERLAY_SLOT_STATE_LOAD);''',
'''            g_ctx085.o.creep_thresh = &g_creep_thresh;
            {
                int st = res_overlay_run(SLOT085_STATE,
                                         OVERLAY_KIND_STATE_LOAD);''')
# sec_init via slot
rep("if (sec_init(&g_sec, &g_pf_ops, SEC_BASE_ADDR)) {",
    "if (res_overlay_run(SLOT085_SEC, KIND085_SEC_INIT) == 1) {")
# assoc rng: assoc slot uses explicit store; cfg.rng unused
rep("g_assoc.rng = sec_rng;",
    "g_assoc.rng = 0;  /* M085: ASSOC slot sec_rng_ctx(&g_sec) */")
# reseed via SEC slot
rep('''                    g_ovl_ctx.kind = OVERLAY_KIND_SEC_RESEED;
                    MAILBOX[MB_TRNG_STAT] =
                        overlay_run(OVERLAY_SLOT_SEC) == 1 ? 1u : 2u;''',
'''                    MAILBOX[MB_TRNG_STAT] =
                        res_overlay_run(SLOT085_SEC,
                            OVERLAY_KIND_SEC_RESEED) == 1
                        ? 1u : 2u;''')
# LCD via SET slot
rep('''    g_ovl_ctx.kind = OVERLAY_KIND_LCD;
    /* lcd_value is 0 from .bss: this is its first use */
    (void)overlay_run(OVERLAY_SLOT_DLMS);''',
'''    /* lcd_value is 0 from .bss: this is its first use */
    (void)res_overlay_run(SLOT085_SET, OVERLAY_KIND_LCD);''')
# main flush
rep('''            g_ovl_ctx.kind = OVERLAY_KIND_PF_APPEND;
            g_ovl_ctx.pf = &g_pf; g_ovl_ctx.entry = e;
            if (e && overlay_run(OVERLAY_SLOT_FLUSH) == 1)''',
'''            g_ctx085.o.pf = &g_pf; g_ctx085.o.entry = e;
            if (e && res_overlay_run(SLOT085_PF,
                                     OVERLAY_KIND_PF_APPEND) == 1)''')
# state prepare/save
rep('''            g_ovl_ctx.kind = OVERLAY_KIND_STATE_PREPARE;
            int st = overlay_run(OVERLAY_SLOT_STATE_PREPARE);
            if ((st & 7) == 0) {
                g_ovl_ctx.kind = OVERLAY_KIND_STATE_SAVE;
                st = overlay_run(OVERLAY_SLOT_STATE_SAVE);
            }''',
'''            int st = res_overlay_run(SLOT085_STATE,
                                     OVERLAY_KIND_STATE_PREPARE);
            if ((st & 7) == 0) {
                st = res_overlay_run(SLOT085_STATE,
                                     OVERLAY_KIND_STATE_SAVE);
            }''')
s=s.replace("g_ovl_ctx.ops","g_ctx085.o.ops")
s=s.replace("overlay_run gates","res_overlay_run gates")
assert "g_ovl_ctx" not in s and "overlay_run(" not in s.replace(
    "res_overlay_run(", ""), "leftover production overlay refs"
(D / "src/main085.c").write_text(s)
print("wrote main085.c", len(s))
