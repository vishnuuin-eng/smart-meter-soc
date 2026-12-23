/* Host test for DLMS HDLC/GET + object model (milestone 5y).
 * Frame vectors were computed independently in Python (CRC-16/X-25),
 * not by the C code under test.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_host_test \
 *       fw/dlms_host_test.c fw/dlms_hdlc.c fw/dlms_block.c \
 *       fw/dlms_model.c fw/dlms_profile.c fw/profile_flash.c \
 *       fw/dlms_crypto.c
 *   /tmp/dlms_host_test */
#include <stdio.h>
#include <string.h>
#include "dlms_hdlc.h"
#include "dlms_block.h"
#include "dlms_get.h"  /* MISSION013: direct GET hook */  /* CP002-06: direct block hook */

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

/* Independent CRC-16/X-25 + frame builder for constructing requests
 * (responses are checked against fixed Python-computed vectors). */
static uint16_t tcrc(const uint8_t *p, int n)
{
    uint16_t c = 0xFFFFu;
    while (n--) {
        c ^= *p++;
        for (int i = 0; i < 8; i++)
            c = (c & 1u) ? (uint16_t)((c >> 1) ^ 0x8408u) : (uint16_t)(c >> 1);
    }
    return (uint16_t)~c;
}
static int tframe(uint8_t *out, uint8_t dest, uint8_t src, uint8_t ctrl,
                  const uint8_t *info, int ilen)
{
    int flen = 5 + (ilen ? 2 : 0) + ilen + 2, n = 0;
    out[n++] = 0x7E; out[n++] = (uint8_t)(0xA0 | (flen >> 8));
    out[n++] = (uint8_t)flen; out[n++] = dest; out[n++] = src; out[n++] = ctrl;
    if (ilen) {
        uint16_t h = tcrc(out + 1, 5);
        out[n++] = (uint8_t)h; out[n++] = (uint8_t)(h >> 8);
        memcpy(out + n, info, ilen); n += ilen;
    }
    uint16_t f = tcrc(out + 1, n - 1);
    out[n++] = (uint8_t)f; out[n++] = (uint8_t)(f >> 8);
    out[n++] = 0x7E;
    return n;
}

static dlms_objects_t obj;
static dlms_hdlc_t h;
static uint8_t tx[DLMS_MAX_FRAME];

/* Feed a whole frame byte by byte; return response length. */
static int feed(const uint8_t *frame, int n)
{
    int r = 0;
    for (int i = 0; i < n; i++) {
        int k = dlms_hdlc_feed(&h, &obj, frame[i], tx);
        if (k) r = k;
    }
    return r;
}
static int get_req(uint8_t *out, uint8_t invoke, uint16_t class_id,
                   const uint8_t obis[6], uint8_t attr, uint8_t ns)
{
    uint8_t info[3 + 3 + 10] = {0xE6, 0xE6, 0x00, 0xC0, 0x01, invoke,
        (uint8_t)(class_id >> 8), (uint8_t)class_id,
        obis[0], obis[1], obis[2], obis[3], obis[4], obis[5], attr, 0x00};
    return tframe(out, 0x03, 0x21, (uint8_t)(0x10 | (ns << 1)),
                  info, (int)sizeof info);
}

static void clock_fn(uint8_t out[12])
{
    /* 2026-12-18 Fri 07:18:14.00, deviation unspecified */
    static const uint8_t t[12] =
        {0x07, 0xEA, 12, 18, 5, 7, 18, 14, 0, 0x80, 0x00, 0x00};
    memcpy(out, t, 12);
}


/* ---- selective access request builders (5af) ---- */
static int put_cap_obj(uint8_t *info, int n, uint16_t class_id,
                       const uint8_t obis[6])
{
    info[n++] = 2; info[n++] = 4;
    info[n++] = 18; info[n++] = (uint8_t)(class_id >> 8);
    info[n++] = (uint8_t)class_id;
    info[n++] = 9; info[n++] = 6;
    memcpy(info + n, obis, 6); n += 6;
    info[n++] = 15; info[n++] = 2;
    info[n++] = 18; info[n++] = 0; info[n++] = 0;
    return n;
}
static int put_dt(uint8_t *info, int n, int hour, int min, int sec)
{
    info[n++] = 9; info[n++] = 12;
    info[n++] = 0x07; info[n++] = 0xEA; info[n++] = 12; info[n++] = 18;
    info[n++] = 0xFF; info[n++] = (uint8_t)hour; info[n++] = (uint8_t)min;
    info[n++] = (uint8_t)sec; info[n++] = 0; info[n++] = 0x80;
    info[n++] = 0; info[n++] = 0;
    return n;
}
/* GET profile buffer, selector 1 range [from,to] on 2026-12-18,
 * selected columns given as (class,obis) pairs, nsel 0 = all. */
static int range_req(uint8_t *out, uint8_t invoke, int fh, int fm, int fs,
                     int th, int tm, int ts, int nsel,
                     const uint16_t *sel_class, const uint8_t (*sel_obis)[6],
                     uint8_t ns)
{
    static const uint8_t obis_lp[6] = {1,0,99,1,0,255};
    static const uint8_t obis_clk[6] = {0,0,1,0,0,255};
    uint8_t info[160];
    int n = 0;
    info[n++] = 0xE6; info[n++] = 0xE6; info[n++] = 0;
    info[n++] = 0xC0; info[n++] = 0x01; info[n++] = invoke;
    info[n++] = 0; info[n++] = 7;
    memcpy(info + n, obis_lp, 6); n += 6;
    info[n++] = 2; info[n++] = 1;        /* attr 2, selector 1 */
    info[n++] = 2; info[n++] = 4;        /* range_descriptor */
    n = put_cap_obj(info, n, 8, obis_clk);
    n = put_dt(info, n, fh, fm, fs);
    n = put_dt(info, n, th, tm, ts);
    info[n++] = 1; info[n++] = (uint8_t)nsel;
    for (int i = 0; i < nsel; i++)
        n = put_cap_obj(info, n, sel_class[i], sel_obis[i]);
    return tframe(out, 0x03, 0x21, (uint8_t)(0x10 | (ns << 1)), info, n);
}
static int entry_req(uint8_t *out, uint8_t invoke, uint32_t from_e,
                     uint32_t to_e, uint32_t from_s, uint32_t to_s,
                     uint8_t ns)
{
    static const uint8_t obis_lp[6] = {1,0,99,1,0,255};
    uint8_t info[64];
    int n = 0;
    info[n++] = 0xE6; info[n++] = 0xE6; info[n++] = 0;
    info[n++] = 0xC0; info[n++] = 0x01; info[n++] = invoke;
    info[n++] = 0; info[n++] = 7;
    memcpy(info + n, obis_lp, 6); n += 6;
    info[n++] = 2; info[n++] = 2;        /* attr 2, selector 2 */
    info[n++] = 2; info[n++] = 4;
    uint32_t v[4] = {from_e, to_e, from_s, to_s};
    for (int i = 0; i < 4; i++) {
        info[n++] = 6;
        info[n++] = (uint8_t)(v[i] >> 24); info[n++] = (uint8_t)(v[i] >> 16);
        info[n++] = (uint8_t)(v[i] >> 8); info[n++] = (uint8_t)v[i];
    }
    return tframe(out, 0x03, 0x21, (uint8_t)(0x10 | (ns << 1)), info, n);
}
/* Energy (2nd column) of all-columns entry i in a buffer response:
 * result at tx+14, array hdr 3 B, entry 36 B, energy value at +17. */
static uint32_t resp_energy(int i)
{
    const uint8_t *e = tx + 17 + i * 36;
    return ((uint32_t)e[17] << 24) | ((uint32_t)e[18] << 16)
         | ((uint32_t)e[19] << 8) | e[20];
}

/* ---- block transfer helpers (5bf) ---- */
static int get_next_req(uint8_t *out, uint8_t invoke, uint32_t block_no,
                        uint8_t ns)
{
    uint8_t info[3 + 7] = {0xE6, 0xE6, 0x00, 0xC0, 0x02, invoke,
        (uint8_t)(block_no >> 24), (uint8_t)(block_no >> 16),
        (uint8_t)(block_no >> 8), (uint8_t)block_no};
    return tframe(out, 0x03, 0x21, (uint8_t)(0x10 | (ns << 1)),
                  info, (int)sizeof info);
}
/* Parse a datablock response in tx: returns raw-data length, sets
 * last/block_no out-params; raw bytes copied to raw[]. -1 if not datablock
 * raw-data, -2 if datablock error (code at raw[0]). */
static int parse_datablock(int n, uint8_t *raw, int *last,
                           uint32_t *block_no)
{
    if (n < 20 || tx[11] != 0xC4 || tx[12] != 0x02) return -1;
    *last = tx[14];
    *block_no = ((uint32_t)tx[15] << 24) | ((uint32_t)tx[16] << 16)
              | ((uint32_t)tx[17] << 8) | tx[18];
    if (tx[19] == 0x01) { raw[0] = tx[20]; return -2; }
    if (tx[19] != 0x00) return -1;
    int off = 20, len;
    if (tx[off] < 0x80) len = tx[off++];
    else if (tx[off] == 0x81) { len = tx[off + 1]; off += 2; }
    else return -1;
    if (off + len + 3 != n) return -1;   /* + FCS(2) + flag */
    memcpy(raw, tx + off, (size_t)len);
    return len;
}
/* Energies of all-columns entries in concatenated raw array data
 * (array hdr 2-3 B, entry 36 B, energy value at entry+17). */
static int raw_energies(const uint8_t *raw, int len, uint32_t *out)
{
    int off = 1, count;
    if (raw[off] < 0x80) count = raw[off++];
    else if (raw[off] == 0x81) { count = raw[off + 1]; off += 2; }
    else if (raw[off] == 0x82) {
        count = (raw[off + 1] << 8) | raw[off + 2]; off += 3;
    } else return -1;
    if (raw[0] != 1 || off + count * 36 != len) return -1;
    for (int i = 0; i < count; i++) {
        const uint8_t *e = raw + off + i * 36;
        out[i] = ((uint32_t)e[17] << 24) | ((uint32_t)e[18] << 16)
               | ((uint32_t)e[19] << 8) | e[20];
    }
    return count;
}

/* Simulated NOR for flash-backed selective access */
static uint8_t sim_flash[4 * PF_SECTOR_SIZE];
static bool sim_read(void *ctx, uint32_t a, uint8_t *b, uint32_t len)
{ (void)ctx; memcpy(b, sim_flash + a, len); return true; }
static bool sim_prog(void *ctx, uint32_t a, const uint8_t *b, uint32_t len)
{ (void)ctx; for (uint32_t i = 0; i < len; i++) sim_flash[a+i] &= b[i];
  return true; }
static bool sim_erase(void *ctx, uint32_t a)
{ (void)ctx; memset(sim_flash + a, 0xFF, PF_SECTOR_SIZE); return true; }

int main(void)
{
    uint8_t frame[DLMS_MAX_FRAME];
    dlms_init(&obj);
    dlms_hdlc_init(&h);
    h.clock_fn = clock_fn;
    h.blk_hook = dlms_blk_hook_direct;
    h.get_hook = dlms_get_hook_direct;  /* MISSION013 overlay slots */
    obj.active_import = 12345;          /* 123.45 kWh */
    obj.vrms_mv = 230000;
    obj.irms_ma = 10000;
    obj.freq_cHz = 5000;

    /* SNRM -> UA, exact Python vector */
    static const uint8_t snrm[] =
        {0x7E,0xA0,0x07,0x03,0x21,0x93,0x0F,0x01,0x7E};
    static const uint8_t ua[] =
        {0x7E,0xA0,0x07,0x21,0x03,0x73,0x01,0x40,0x7E} /* UA+Final */;
    int n = feed(snrm, sizeof snrm);
    CHECK(n == (int)sizeof ua && memcmp(tx, ua, n) == 0, "SNRM -> UA exact");

    /* GET 1.0.1.8.0.255 attr2 -> exact Python vector (value 12345) */
    static const uint8_t get_e[] =
        {0x7E,0xA0,0x19,0x03,0x21,0x10,0x7F,0xDA,0xE6,0xE6,0x00,0xC0,0x01,
         0x41,0x00,0x03,0x01,0x00,0x01,0x08,0x00,0xFF,0x02,0x00,0x29,0xFA,0x7E};
    static const uint8_t resp_e[] =
        {0x7E,0xA0,0x15,0x21,0x03,0x30,0x49,0xCA,0xE6,0xE7,0x00,0xC4,0x01,
         0x41,0x00,0x06,0x00,0x00,0x30,0x39,0x80,0x84,0x7E};
    n = feed(get_e, sizeof get_e);
    CHECK(n == (int)sizeof resp_e && memcmp(tx, resp_e, n) == 0,
          "GET active import exact frame");

    /* GET Vrms (India OBIS 12.7.0) attr2 + attr3 scaler-unit */
    static const uint8_t obis_v[6] = {1,0,12,7,0,255};
    n = feed(frame, get_req(frame, 0x42, 3, obis_v, 2, 1));
    /* info at tx+8: LLC C4 01 42 00 06 00038270 (230000) */
    CHECK(n > 0 && tx[5] == 0x52 && /* N(R)=2,N(S)=1,final */
          memcmp(tx + 8, "\xE6\xE7\x00\xC4\x01\x42\x00\x06\x00\x03\x82\x70", 12) == 0,
          "GET Vrms 230000 mV, sequence numbers advance");
    n = feed(frame, get_req(frame, 0x43, 3, obis_v, 3, 2));
    CHECK(n > 0 && memcmp(tx + 14, "\x00\x02\x02\x0F\xFD\x16\x23", 7) == 0,
          "GET Vrms scaler-unit {-3, V=35}");

    /* GET clock class 8 */
    static const uint8_t obis_clk[6] = {0,0,1,0,0,255};
    n = feed(frame, get_req(frame, 0x44, 8, obis_clk, 2, 3));
    CHECK(n > 0 && tx[14] == 0x00 && tx[15] == 9 && tx[16] == 12 &&
          tx[17] == 0x07 && tx[18] == 0xEA && tx[19] == 12 && tx[22] == 7,
          "GET clock 2026-12-18 07:..");

    /* Unknown object -> data-access-result 4 (object-undefined) */
    static const uint8_t obis_bad[6] = {1,0,99,8,0,255};
    n = feed(frame, get_req(frame, 0x45, 3, obis_bad, 2, 4));
    CHECK(n > 0 && tx[14] == 0x01 && tx[15] == 4, "unknown OBIS -> error 4");

    /* Wrong class -> error 9 */
    n = feed(frame, get_req(frame, 0x46, 1, obis_v, 2, 5));
    CHECK(n > 0 && tx[14] == 0x01 && tx[15] == 9, "wrong class -> error 9");

    /* GET with-list: energy + freq */
    {
        uint8_t info[3 + 4 + 20] = {0xE6,0xE6,0x00, 0xC0,0x03,0x47,0x02,
            0,3, 1,0,1,8,0,255, 2,0,
            0,3, 1,0,14,7,0,255, 2,0};
        int m = tframe(frame, 0x03, 0x21, 0x1C, info, sizeof info);
        n = feed(frame, m);
        CHECK(n > 0 && tx[11] == 0xC4 && tx[12] == 0x03 && tx[14] == 0x02 &&
              tx[16] == 0x06 && tx[22] == 0x06 &&
              tx[23] == 0 && tx[26] == 0x88, /* freq 5000 = 0x1388 */
              "GET with-list energy+freq");
    }

    /* Corrupted FCS -> silence; wrong server address -> silence;
     * garbage + idle flags before a valid frame -> resync */
    {
        int m = get_req(frame, 0x48, 3, obis_v, 2, 0);
        frame[m - 3] ^= 0xFF;
        CHECK(feed(frame, m) == 0, "bad FCS dropped");
        m = get_req(frame, 0x48, 3, obis_v, 2, 0);
        frame[3] = 0x05; /* other server; FCS now also wrong: rebuild */
        m = tframe(frame, 0x05, 0x21, 0x10, frame + 9, m - 12);
        CHECK(feed(frame, m) == 0, "other server address ignored");
        static const uint8_t junk[] = {0x00, 0x55, 0x7E, 0x7E, 0x7E};
        CHECK(feed(junk, sizeof junk) == 0, "junk/idle flags ignored");
        m = get_req(frame, 0x49, 3, obis_v, 2, 0);
        CHECK(feed(frame, m) > 0, "resync after junk");
    }

    /* Object model: one 1840 W / PF0.8 window (tb_soc_fw stimulus
     * sums) -> energy rate, Vrms/Irms/freq objects */
    {
        dlms_objects_t o2;
        dlms_init(&o2);
        /* v2 sum: (100000^2/2)*12800; i2: (45000^2/2)*12800 */
        dlms_on_window(&o2, 23044588601665LL, 0, 12800,
                       64000000000000ull, 12960000000000ull, 128,
                       false, false);
        printf("  window: p_acc=%lld vrms=%u irms=%u freq=%u\n",
               (long long)o2.p_acc_imp, o2.vrms_mv, o2.irms_ma, o2.freq_cHz);
        /* 0.10224 x 1e-2 kWh -> acc = 0.10224 * 2^56 */
        double centi = (double)o2.p_acc_imp / 72057594037927936.0;
        CHECK(centi > 0.1021 && centi < 0.1024,
              "energy/window 0.1022 x1e-2 kWh (1840 W, was 0.0724)");
        CHECK(o2.vrms_mv > 229500 && o2.vrms_mv < 230500, "Vrms ~230000 mV");
        CHECK(o2.irms_ma > 9950 && o2.irms_ma < 10050, "Irms ~10000 mA");
        CHECK(o2.freq_cHz == 5000, "freq 5000 cHz");
        /* 10 windows accumulate past one whole 1e-2 kWh */
        for (int i = 0; i < 9; i++)
            dlms_on_window(&o2, 23044588601665LL, 0, 12800,
                           64000000000000ull, 12960000000000ull, 128,
                           false, false);
        CHECK(o2.active_import == 1, "10 windows -> active_import == 1");
        /* export sign split */
        dlms_on_window(&o2, -23044588601665LL, 0, 12800, 0, 0, 0,
                       false, true);
        CHECK(o2.tamper_count == 1 && o2.freq_cHz == 0,
              "tamper counted, zero period -> freq 0");
    }


    /* Load profile (5ad): slot alignment, ring wrap, class-7 GET */
    {
        static dlms_profile_t prof;
        dlms_profile_init(&prof, 1800);
        h.profile = &prof;
        uint8_t dt[12] = {0x07,0xEA,12,18,5,7,18,0,0,0x80,0,0};
        CHECK(!dlms_profile_maybe_capture(&prof, &obj, dt),
              "profile: no capture at 07:18 (unaligned)");
        dt[6] = 30; dt[7] = 1;           /* 07:30:01, window phase */
        CHECK(dlms_profile_maybe_capture(&prof, &obj, dt),
              "profile: capture at 07:30 slot");
        dt[7] = 0;
        CHECK(!dlms_profile_maybe_capture(&prof, &obj, dt),
              "profile: same slot not captured twice");
        obj.active_import = 12400;
        dt[5] = 8; dt[6] = 0;            /* 08:00 */
        CHECK(dlms_profile_maybe_capture(&prof, &obj, dt)
              && prof.in_use == 2 && prof.captures == 2,
              "profile: second capture at 08:00");
        const dlms_profile_entry_t *e0 = dlms_profile_get(&prof, 0);
        CHECK(e0 && e0->energy == 12345 && e0->vrms_dv == 2300
              && e0->irms_ma == 10000 && e0->freq_chz == 5000,
              "profile: entry packs energy/V/I/freq");
        uint8_t out_dt[12];
        dlms_profile_entry_datetime(e0, out_dt);
        CHECK(out_dt[0] == 0x07 && out_dt[1] == 0xEA && out_dt[2] == 12
              && out_dt[3] == 18 && out_dt[5] == 7 && out_dt[6] == 30,
              "profile: packed timestamp round-trips");

        static const uint8_t obis_lp[6] = {1,0,99,1,0,255};
        n = feed(frame, get_req(frame, 0x50, 7, obis_lp, 7, 1));
        CHECK(n > 0 && tx[14] == 0x00 && tx[15] == 6
              && tx[19] == 2, "GET profile entries_in_use == 2");
        n = feed(frame, get_req(frame, 0x51, 7, obis_lp, 8, 2));
        CHECK(n > 0 && tx[19] == 48, "GET profile_entries == 48 (CP004)");
        /* CP004 diagnostic 1.0.96.5.0.255: cal_valid|ms_status<<8 */
        {
            static const uint8_t obis_diag[6] = {1,0,96,5,0,255};
            obj.cal_valid = true;
            obj.ms_status = MS_ROLLBACK | MS_F_TORN;
            n = feed(frame, get_req(frame, 0x5A, 3, obis_diag, 2, 0));
            CHECK(n > 0 && tx[18] == ((MS_ROLLBACK | MS_F_TORN) & 0xFF)
                  && tx[19] == 1,
                  "GET diagnostic 96.5.0 cal+ms_status (CP004)");
            obj.cal_valid = false; obj.ms_status = 0;
        }
        n = feed(frame, get_req(frame, 0x52, 7, obis_lp, 4, 3));
        CHECK(n > 0 && tx[18] == 0x07 && tx[19] == 0x08,
              "GET capture_period == 1800 s");
        n = feed(frame, get_req(frame, 0x53, 7, obis_lp, 2, 4));
        /* result array(2) struct(5) octet(12) datetime... energy at
         * tx+14+3+2+2+12=33: tag 06, value 12345 = 0x3039 */
        CHECK(n > 0 && tx[14] == 0x00 && tx[15] == 1 && tx[16] == 2
              && tx[17] == 2 && tx[18] == 5 && tx[19] == 9 && tx[20] == 12
              && tx[33] == 6 && tx[36] == 0x30 && tx[37] == 0x39,
              "GET profile buffer: 2 entries, first energy 12345");
        /* second entry energy 12400 = 0x3070, 36 B later */
        CHECK(tx[33 + 36] == 6 && tx[36 + 36] == 0x30
              && tx[37 + 36] == 0x70,
              "GET profile buffer: second energy 12400");
        n = feed(frame, get_req(frame, 0x54, 7, obis_lp, 3, 5));
        CHECK(n > 0 && tx[14] == 0x00 && tx[15] == 1 && tx[16] == 5
              && tx[17] == 2 && tx[19] == 18 && tx[21] == 8 /* clock class 8 */,
              "GET capture_objects: array of 5, clock first");
        n = feed(frame, get_req(frame, 0x55, 3, obis_lp, 2, 6));
        CHECK(n > 0 && tx[14] == 0x01 && tx[15] == 9,
              "profile OBIS with class 3 -> error 9");

        /* Ring wrap: 70 more half-hour captures overwrite oldest */
        for (int i = 0; i < 70; i++) {
            int mins = i * 30;
            dt[3] = (uint8_t)(19 + mins / 1440);
            dt[5] = (uint8_t)((mins % 1440) / 60);
            dt[6] = (uint8_t)(mins % 60);
            dt[7] = 0;
            obj.active_import = 20000 + i;
            dlms_profile_maybe_capture(&prof, &obj, dt);
        }
        CHECK(prof.in_use == 48 && prof.captures == 72,
              "profile ring saturates at 48 (CP004), captures counted");
        const dlms_profile_entry_t *oldest = dlms_profile_get(&prof, 0);
        const dlms_profile_entry_t *newest = dlms_profile_get(&prof, 47);
        CHECK(oldest && newest && newest->energy == 20069
              && oldest->energy == 20022,
              "profile ring keeps newest 48 in order (CP004)");
        /* Buffer GET of 48 entries: block transfer (5bf). Block 1
         * is a datablock (not normal), array header says 48, and
         * GET-request-next streams the rest in order. */
        {
            static uint8_t raw[48 * 36 + 8];
            static uint32_t energies[48];
            int rawlen = 0, last = 0, blocks = 0;
            uint32_t bno = 0;
            n = feed(frame, get_req(frame, 0x56, 7, obis_lp, 2, 7));
            int r = parse_datablock(n, raw, &last, &bno);
            CHECK(r > 0 && !last && bno == 1 && raw[0] == 1
                  && raw[1] == 48,
                  "block: 48-entry buffer starts datablock 1, array 48");
            rawlen += r; blocks++;
            /* Wrong block number -> error 19, transfer survives */
            n = feed(frame, get_next_req(frame, 0x56, 3, 0));
            r = parse_datablock(n, raw + rawlen, &last, &bno);
            CHECK(r == -2 && raw[rawlen] == 19 && bno == 3,
                  "block: wrong block number -> error 19");
            last = 0;   /* error datablock carried last-block=1 */
            for (uint32_t want = 2; !last && want < 40; want++) {
                n = feed(frame, get_next_req(frame, 0x56, want,
                                             (uint8_t)(want & 7)));
                r = parse_datablock(n, raw + rawlen, &last, &bno);
                if (r <= 0 || bno != want) break;
                rawlen += r; blocks++;
            }
            int cnt = raw_energies(raw, rawlen, energies);
            int seq_ok = cnt == 48;
            for (int i = 0; i < cnt; i++)
                if (energies[i] != (uint32_t)(20022 + i)) seq_ok = 0;
            CHECK(last && cnt == 48 && seq_ok,
                  "block: all 48 entries streamed oldest..newest");
            printf("  block: %d blocks, %d raw bytes\n", blocks, rawlen);
            /* No transfer in progress any more -> error 16 */
            n = feed(frame, get_next_req(frame, 0x56, 99, 1));
            r = parse_datablock(n, raw, &last, &bno);
            CHECK(r == -2 && raw[0] == 16,
                  "block: GET-next after last -> error 16");
            /* A new GET abandons a transfer in progress */
            n = feed(frame, get_req(frame, 0x57, 7, obis_lp, 2, 2));
            r = parse_datablock(n, raw, &last, &bno);
            n = feed(frame, get_req(frame, 0x58, 3, obis_v, 2, 3));
            n = feed(frame, get_next_req(frame, 0x57, 2, 4));
            r = parse_datablock(n, raw, &last, &bno);
            CHECK(r == -2 && raw[0] == 16,
                  "block: new GET abandons transfer");
        }
        h.profile = 0;
    }


    /* Selective access (5af): fresh ring, 5 entries 07:30..09:30
     * on 2026-12-18, energies 100..104 */
    {
        static dlms_profile_t prof2;
        dlms_profile_init(&prof2, 1800);
        h.profile = &prof2;
        h.profile_flash = 0;
        for (int i = 0; i < 5; i++) {
            uint8_t dt[12] = {0x07,0xEA,12,18,5,
                              (uint8_t)(7 + (30 + i * 30) / 60),
                              (uint8_t)((30 + i * 30) % 60),0,0,0x80,0,0};
            obj.active_import = 100 + i;
            dlms_profile_maybe_capture(&prof2, &obj, dt);
        }
        CHECK(prof2.in_use == 5, "selective: 5 entries captured");

        /* Range 08:00:00..08:30:59, all columns -> energies 101,102 */
        n = feed(frame, range_req(frame, 0x60, 8,0,0, 8,30,59,
                                  0, 0, 0, 0));
        CHECK(n > 0 && tx[14] == 0 && tx[15] == 1 && tx[16] == 2
              && resp_energy(0) == 101 && resp_energy(1) == 102,
              "range 08:00-08:30 -> 2 entries 101,102");
        /* Range before all entries -> empty array, not an error */
        n = feed(frame, range_req(frame, 0x61, 0,0,0, 7,0,0,
                                  0, 0, 0, 1));
        CHECK(n > 0 && tx[14] == 0 && tx[16] == 0,
              "range with no matches -> empty array");
        /* Selected columns clock+energy over the whole morning:
         * 5 entries x 21 B, struct of 2, energy at entry+17 */
        {
            static const uint16_t sc[2] = {8, 3};
            static const uint8_t so[2][6] = {{0,0,1,0,0,255},
                                             {1,0,1,8,0,255}};
            n = feed(frame, range_req(frame, 0x62, 0,0,0, 23,59,59,
                                      2, sc, so, 2));
            CHECK(n > 0 && tx[16] == 5 && tx[17] == 2 && tx[18] == 2
                  && tx[17 + 4 * 21 + 20] == 104,
                  "range selected clock+energy -> 5 entries, last 104");
        }
        /* Unknown selected column -> error 4 */
        {
            static const uint16_t sc[1] = {3};
            static const uint8_t so[1][6] = {{1,0,99,8,0,255}};
            n = feed(frame, range_req(frame, 0x63, 0,0,0, 23,59,59,
                                      1, sc, so, 3));
            CHECK(n > 0 && tx[14] == 1 && tx[15] == 4,
                  "unknown selected column -> error 4");
        }
        /* Entry descriptor: entries 2..3, all columns */
        n = feed(frame, entry_req(frame, 0x64, 2, 3, 0, 0, 4));
        CHECK(n > 0 && tx[16] == 2 && resp_energy(0) == 101
              && resp_energy(1) == 102,
              "entry 2..3 -> energies 101,102");
        /* Entry descriptor: 4..last, columns 2..2 (energy only,
         * 7 B/entry, struct of 1) */
        n = feed(frame, entry_req(frame, 0x65, 4, 0, 2, 2, 5));
        CHECK(n > 0 && tx[16] == 2 && tx[17] == 2 && tx[18] == 1
              && tx[19] == 6 && tx[23] == 103 && tx[30] == 104,
              "entry 4..last energy-only -> 103,104");
        /* Selector on a non-profile object -> error 250 */
        {
            uint8_t info[3 + 3 + 10 + 22] = {0xE6,0xE6,0, 0xC0,0x01,0x66,
                0,3, 1,0,1,8,0,255, 2,2, 2,4,
                6,0,0,0,1, 6,0,0,0,0, 6,0,0,0,0, 6,0,0,0,0};
            int m = tframe(frame, 0x03, 0x21, 0x1C, info, sizeof info);
            n = feed(frame, m);
            CHECK(n > 0 && tx[14] == 1 && tx[15] == 250,
                  "selector on register -> error 250");
        }
        /* GET with-list: selective descriptor then plain energy
         * descriptor (variable-length walk) */
        {
            uint8_t sel_frame[DLMS_MAX_FRAME];
            int m = range_req(sel_frame, 0x67, 9,0,0, 9,30,59,
                              0, 0, 0, 0);
            /* Rebuild as with-list: take APDU descriptor bytes from
             * the range request (descriptor at frame offset 14) */
            uint8_t info[170];
            int k = 0;
            info[k++] = 0xE6; info[k++] = 0xE6; info[k++] = 0;
            info[k++] = 0xC0; info[k++] = 0x03; info[k++] = 0x67;
            info[k++] = 2;
            memcpy(info + k, sel_frame + 14, m - 3 - 14);
            k += m - 3 - 14;
            uint8_t plain[10] = {0,3, 1,0,1,8,0,255, 2,0};
            memcpy(info + k, plain, 10); k += 10;
            m = tframe(frame, 0x03, 0x21, 0x10, info, k);
            n = feed(frame, m);
            /* resp: LLC C4 03 67 02, result0 array(2 entries
             * 103,104) = 75 B, then result1 energy 104 */
            CHECK(n > 0 && tx[12] == 0x03 && tx[14] == 2
                  && tx[15] == 0 && tx[17] == 2
                  && tx[15 + 75] == 0 && tx[15 + 75 + 5] == 104,
                  "with-list selective + plain descriptor");
        }

        /* Flash-backed: same 5 entries in NOR, SRAM ring empty
         * (post-reboot). Buffer/entries_in_use/range read flash. */
        {
            static profile_flash_t pf;
            static pf_ops_t ops;
            static dlms_profile_t empty;
            memset(sim_flash, 0xFF, sizeof sim_flash);
            ops.read = sim_read; ops.program = sim_prog;
            ops.erase_sector = sim_erase; ops.ctx = 0;
            CHECK(pf_init(&pf, &ops, 0, 4), "flash selective: pf_init");
            for (int i = 0; i < 5; i++)
                pf_append(&pf, dlms_profile_get(&prof2, (uint16_t)i));
            dlms_profile_init(&empty, 1800);
            h.profile = &empty;
            h.profile_flash = &pf;
            static const uint8_t obis_lp[6] = {1,0,99,1,0,255};
            n = feed(frame, get_req(frame, 0x68, 7, obis_lp, 7, 0));
            CHECK(n > 0 && tx[19] == 5,
                  "flash: entries_in_use == 5 (SRAM empty)");
            n = feed(frame, get_req(frame, 0x69, 7, obis_lp, 8, 1));
            CHECK(n > 0 && tx[16] == 0 && tx[17] == 0
                  && tx[18] == 2 && tx[19] == 0xA8, /* 680 = 4*170 */
                  "flash: profile_entries == 680");
            /* Plain buffer GET now reads the flash log (5bf):
             * 5 entries exceed one APDU, so datablock 1 + next. */
            {
                static uint8_t raw[5 * 36 + 8];
                static uint32_t energies[5];
                int last = 0, rawlen;
                uint32_t bno = 0;
                n = feed(frame, get_req(frame, 0x6A, 7, obis_lp, 2, 2));
                rawlen = parse_datablock(n, raw, &last, &bno);
                CHECK(rawlen > 0 && !last && bno == 1 && raw[1] == 5,
                      "flash: plain buffer datablock 1, array 5");
                n = feed(frame, get_next_req(frame, 0x6A, 2, 3));
                int r = parse_datablock(n, raw + rawlen, &last, &bno);
                rawlen += r;
                int cnt = raw_energies(raw, rawlen, energies);
                CHECK(r > 0 && last && cnt == 5 && energies[0] == 100
                      && energies[4] == 104,
                      "flash: plain buffer streams 100..104");
            }
            n = feed(frame, range_req(frame, 0x6B, 7,30,0, 8,0,59,
                                      0, 0, 0, 3));
            CHECK(n > 0 && tx[16] == 2 && resp_energy(0) == 100
                  && resp_energy(1) == 101,
                  "flash: range scan reads flash log");
            h.profile_flash = 0;
            h.profile = 0;
        }
    }

    /* CP002-06 overlay relocation: single-column datablock
     * (>4 entries/block, batch fetch/encode loop) and
     * overlay-unavailable degradation. */
    {
        static dlms_profile_t prof3;
        static const uint8_t obis_lp[6] = {1,0,99,1,0,255};
        dlms_profile_init(&prof3, 1800);
        h.profile = &prof3;
        h.profile_flash = 0;
        for (int i = 0; i < 48; i++) {
            int mins = i * 30;
            uint8_t dt[12] = {0x07,0xEA,12,(uint8_t)(18 + mins / 1440),
                              5,(uint8_t)((mins % 1440) / 60),
                              (uint8_t)(mins % 60),0,0,0x80,0,0};
            obj.active_import = 30000 + i;
            dlms_profile_maybe_capture(&prof3, &obj, dt);
        }
        /* Entry 1..last, energy column only: 48 x 7 B entries,
         * block 1 holds 20 (batch loop), array header 48. */
        static uint8_t raw[48 * 7 + 8];
        int rawlen = 0, last = 0, blocks = 0;
        uint32_t bno = 0;
        n = feed(frame, entry_req(frame, 0x70, 1, 0, 2, 2, 0));
        int r = parse_datablock(n, raw, &last, &bno);
        CHECK(r == 2 + 20 * 7 && !last && bno == 1 && raw[0] == 1
              && raw[1] == 48,
              "block CP002: energy-only block 1 holds 20 entries");
        rawlen += r; blocks++;
        for (uint32_t want = 2; !last && want < 10; want++) {
            n = feed(frame, get_next_req(frame, 0x70, want,
                                         (uint8_t)(want & 7)));
            r = parse_datablock(n, raw + rawlen, &last, &bno);
            if (r <= 0 || bno != want) break;
            rawlen += r; blocks++;
        }
        int seq_ok = rawlen == 2 + 48 * 7;
        for (int i = 0; i < 48 && seq_ok; i++) {
            const uint8_t *e = raw + 2 + i * 7;
            uint32_t v = ((uint32_t)e[3] << 24) | ((uint32_t)e[4] << 16)
                       | ((uint32_t)e[5] << 8) | e[6];
            if (e[0] != 2 || e[1] != 1 || e[2] != 6
                || v != (uint32_t)(30000 + i)) seq_ok = 0;
        }
        CHECK(last && seq_ok,
              "block CP002: 48 energy-only entries streamed in order (CP004)");
        printf("  block CP002: %d blocks, %d raw bytes\n",
               blocks, rawlen);
        /* Overlay unavailable: temporary-failure, fail-closed */
        h.blk_hook = 0;
        n = feed(frame, get_req(frame, 0x71, 7, obis_lp, 2, 1));
        CHECK(n > 0 && tx[14] == 1 && tx[15] == 2,
              "block CP002: no overlay -> temporary-failure (plain)");
        n = feed(frame, range_req(frame, 0x72, 0,0,0, 23,59,59,
                                  0, 0, 0, 2));
        CHECK(n > 0 && tx[14] == 1 && tx[15] == 2,
              "block CP002: no overlay -> temporary-failure (range)");
        {
            uint8_t info[3 + 4 + 10] = {0xE6,0xE6,0, 0xC0,0x03,0x73,
                1, 0,7, 1,0,99,1,0,255, 2,0};
            int m = tframe(frame, 0x03, 0x21, 0x16, info,
                           (int)sizeof info);
            n = feed(frame, m);
            CHECK(n > 0 && tx[15] == 1 && tx[16] == 2,
                  "block CP002: no overlay -> temporary-failure (list)");
        }
        h.blk_hook = dlms_blk_hook_direct;
        h.profile = 0;
    }

    printf(errors ? "dlms_host_test FAIL (%d)\n" : "dlms_host_test PASS\n",
           errors);
    return errors != 0;
}
