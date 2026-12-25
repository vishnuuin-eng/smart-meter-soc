#!/usr/bin/env python3
"""Post-process src/main085.c (from gen_main.py) for v2 cuts:
SPI ops init, pf mailbox, assoc fill, cadence -> slots."""
import pathlib, re
D = pathlib.Path(__file__).resolve().parents[1]
p = D / "src/main085.c"
s = p.read_text()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:70])
    s = s.replace(old, new)

rep("g_ctx085.o.clock_set = dlms_clock_set;",
    "g_ctx085.o.clock_set = 0; /* SET slot local copy */\n"
    "    g_ctx085.o.profile = &g_profile;\n"
    "    g_ctx085.o.pf = &g_pf; g_ctx085.o.ops = &g_pf_ops;\n"
    "    g_ctx085.assoc_cfg = &g_assoc;\n"
    "    g_ctx085.pf_flushed = &g_pf_flushed;\n"
    "    g_ctx085.ms_seq = &g_ms_seq;\n"
    "    g_ctx085.o.creep_thresh = &g_creep_thresh;")
rep("            spi_flash_ops_init(&g_pf_ops);\n"
    "            g_flash_ok085 = true;",
    "            g_flash_ok085 = true; /* ops init in slots */")
rep("""            g_ctx085.o.pf = &g_pf; g_ctx085.o.ops = &g_pf_ops;
            if (res_overlay_run(SLOT085_PF,
                                OVERLAY_KIND_PF_INIT) == 1) {
                MAILBOX[MB_PF_STAT] = 1u;
                MAILBOX[MB_PF_COUNT] = pf_count(&g_pf);
            } else {
                MAILBOX[MB_PF_STAT] = 3u;
            }""",
"""            if (res_overlay_run(SLOT085_PF,
                                OVERLAY_KIND_PF_INIT) == -1)
                MAILBOX[MB_PF_STAT] = 3u; /* slot unavailable */
            /* else MB_PF_STAT/COUNT set in PF slot */""")
# sec assoc fill + mailbox -> SEC slot
s2, n = re.subn(
    r"if \(res_overlay_run\(SLOT085_SEC, KIND085_SEC_INIT\) == 1\) \{"
    r".*?MAILBOX\[MB_SEC_RX_IC\] = g_sec\.rx_ic_last;",
    """if (res_overlay_run(SLOT085_SEC, KIND085_SEC_INIT) == 1) {
                /* assoc fill + MB_SEC_* in SEC slot */
                MAILBOX[MB_TRNG_STAT] =
                    res_overlay_run(SLOT085_SEC,
                        OVERLAY_KIND_SEC_RESEED) == 1 ? 1u : 2u;
            }
            /* If SEC slot itself unavailable, fail closed:
             * zeroed assoc config gates plain GET/AARQ. */
            if (!g_hdlc.assoc) {
                g_hdlc.assoc = &g_assoc;
                MAILBOX[MB_SEC_STAT] = 3u;
            }""", s, flags=re.S)
assert n == 1, n
s = s2
# main flush cadence -> PF slot
s2, n = re.subn(
    r"        while \(g_pf\.ready && g_pf_flushed < g_profile\.captures\) \{"
    r".*?\n        \}\n        /\* CP003-05:",
    """        if (g_pf.ready && g_pf_flushed < g_profile.captures)
            (void)res_overlay_run(SLOT085_PF,
                                  KIND085_PF_FLUSH_CHECK);
        /* CP003-05:""", s, flags=re.S)
assert n == 1, n
s = s2
rep("""            int st = res_overlay_run(SLOT085_STATE,
                                     OVERLAY_KIND_STATE_PREPARE);
            if ((st & 7) == 0) {
                st = res_overlay_run(SLOT085_STATE,
                                     OVERLAY_KIND_STATE_SAVE);
            }""",
"""            int st = res_overlay_run(SLOT085_STATE,
                                     KIND085_STATE_SAVE_CHECK);""")
assert "spi_flash_ops_init" not in s and "pf_count(&g_pf)" not in s
p.write_text(s)
print("main085 v2", len(s))

# ---- BOOT slot orchestration (appended transforms) ----
s = p.read_text()
def rep2(old, new, n=1):
    global s
    assert s.count(old) == n, (s.count(old), old[:70])
    s = s.replace(old, new)
rep2("""    dlms_init(&g_dlms);
    g_ctx085.o.dlms = &g_dlms;""",
"""    g_ctx085.o.dlms = &g_dlms;""")
rep2("""    g_ctx085.o.creep_thresh = &g_creep_thresh;
    dlms_hdlc_init(&g_hdlc);
    g_hdlc.clock_fn = dlms_clock;
    /* M085: set/aare/blk hooks unused; resident dispatch in
     * hdlc_res085.c calls leaf slots directly. */
    dlms_profile_init(&g_profile, DLMS_PROFILE_DEFAULT_PERIOD_S);
    g_hdlc.profile = &g_profile;
    g_hdlc.profile_flash = &g_pf;  /* 5af: selective access scans
                                    * flash once pf_init sets ready */
    REG32(M_GAIN_Q14) = 16384u;          /* 1.0 until cal record loads */
    REG32(M_CREEP_TH_LO) = 0u;           /* creep disabled until load */
    REG32(M_CREEP_TH_HI) = 0u;
    REG32(M_TAMPER_TH_LO) = 0u;
    REG32(M_TAMPER_TH_HI) = 0u;
    REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;

    rtc_init();  /* 5q: calendar RTC + alarm (mip[18]) */
    /* 5y: comms-module port 9600 8N1 for DLMS HDLC. The optical
     * port role (uart_init(), 300 baud 7E1, IEC 62056-21) needs the
     * mode-E negotiation to switch this one UART over -- board
     * strap / negotiation is a product decision, see SUCCESS_PLAN. */
    uart_config(9600u, U_CTRL_PAR_NONE);
    spi_init();  /* 5s: load-profile flash CS0, mode 0, 1 MHz, polled */
    /* 5ae: profile flash log @0x040000 (boot slots below it).
     * Gate on a plausible JEDEC ID + >=1 MB capacity before
     * pf_init can format anything; absent flash (simulation)
     * leaves the SRAM ring as the only profile store. */
    {
        uint32_t id = spi_flash_jedec_id(0);
        uint32_t mfr = id >> 16, cap = id & 0xFFu;
        if (mfr != 0u && mfr != 0xFFu && cap >= 0x14u && cap <= 0x20u) {
            g_flash_ok085 = true; /* ops init in slots */""",
"""    g_ctx085.o.creep_thresh = &g_creep_thresh;
    g_ctx085.clock_fn = dlms_clock;
    /* BOOT EARLY slot: init/regs/rtc/uart/spi/JEDEC. Direct
     * overlay2_call (not flash-gated): HW assist fail-closed
     * if flash/image absent, resident fallback below keeps
     * metering + fail-closed assoc (comms needs flash slots
     * in this architecture; see SUMMARY). */
    g_ctx085.o.kind = KIND085_BOOT_EARLY;
    int early = overlay2_call(SLOT085_BOOT, &g_ctx085);
    if (early < 0) {
        /* Metering-only fallback: comms slots unavailable.
         * ISR needs dlms defaults, profile period, clock,
         * fail-closed assoc; DLMS/profile/LCD degraded. */
        dlms_init(&g_dlms);
        g_hdlc.server_addr = 0x03u;
        g_hdlc.clock_fn = dlms_clock;
        g_hdlc.profile = &g_profile;
        g_hdlc.profile_flash = &g_pf;
        g_hdlc.assoc = &g_assoc;  /* zeroed: fail closed */
        g_profile.period_s = DLMS_PROFILE_DEFAULT_PERIOD_S;
        REG32(M_GAIN_Q14) = 16384u;
        REG32(M_CTRL) = M_CTRL_ENABLE | M_CTRL_HPF_EN;
        rtc_init();
        uart_config(9600u, U_CTRL_PAR_NONE);
        MAILBOX[MB_PF_STAT] = 3u;
        MAILBOX[MB_SEC_STAT] = 3u;
        MAILBOX[MB_MS_STAT] = 0xFFu;
    }
    {
        if (early == 1) {
            g_flash_ok085 = true; /* ops init in slots */""")
rep2("""        } else {
            MAILBOX[MB_PF_STAT] = 2u;
            ms_mailbox(-1);  /* CP004: no flash, state unavailable */
            MAILBOX[MB_SEC_STAT] = 0u;  /* no flash: legacy public
                                           (simulation only) */
        }""",
"""        } else if (early == 0) {
            /* flash absent/small: slots unavailable, metering
             * resident; assoc fail-closed (changed from
             * production legacy-public simulation mode). */
            g_hdlc.assoc = &g_assoc;
            MAILBOX[MB_PF_STAT] = 2u;
            ms_mailbox(-1);
            MAILBOX[MB_SEC_STAT] = 3u;
        }""")
rep2("""    (void)res_overlay_run(SLOT085_SET, OVERLAY_KIND_LCD);
    relay_init(); /* 5u: latching relay, zero-cross, fb check, mip[23] */

    /* machine interrupts: mip[16] window, mip[18] RTC alarm,
     * mip[20] UART, mip[23] relay */
    __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) | (1u << 18)
                                           | (1u << 20) | (1u << 23)));
    __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));""",
"""    (void)res_overlay_run(SLOT085_SET, OVERLAY_KIND_LCD);
    if (res_overlay_run(SLOT085_BOOT, KIND085_BOOT_IRQ) != 1) {
        /* BOOT slot unavailable: resident relay/IRQ fallback,
         * metering interrupts must never depend on a slot. */
        relay_init();
        __asm__ volatile("csrs mie, %0" :: "r"((1u << 16) |
                         (1u << 18) | (1u << 20) | (1u << 23)));
        __asm__ volatile("csrs mstatus, %0" :: "r"(1u << 3));
    }""")
p.write_text(s)
print("main085 boot-slot", len(s))

# persist mailbox in SEC slot
rep2("""            if (res_overlay_run(SLOT085_SEC,
                                OVERLAY_KIND_SEC_PERSIST) != 1) {
                n = 0;
                MAILBOX[MB_SEC_STAT] = 3u;
            }
            MAILBOX[MB_SEC_TX_IC] = g_sec.tx_ic;
            MAILBOX[MB_SEC_RX_IC] = g_sec.rx_ic_last;""",
"""            if (res_overlay_run(SLOT085_SEC,
                                OVERLAY_KIND_SEC_PERSIST) != 1)
                n = 0;  /* mailbox IC/stat in SEC slot */""")
# ms_mailbox call sites -> direct mailbox write / STATE slot
s = s.replace("ms_mailbox(st);", "MAILBOX[MB_MS_STAT] = (uint32_t)(st & 0xFF) | ((uint32_t)g_dlms.cal_valid << 8);")
s = s.replace("ms_mailbox(-1);", "MAILBOX[MB_MS_STAT] = 0xFFu;")
p.write_text(s)
print("main fallback/persist/ms patched")
