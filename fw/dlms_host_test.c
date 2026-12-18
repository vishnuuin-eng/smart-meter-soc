/* Host test for DLMS HDLC/GET + object model (milestone 5y).
 * Frame vectors were computed independently in Python (CRC-16/X-25),
 * not by the C code under test.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_host_test \
 *       fw/dlms_host_test.c fw/dlms_hdlc.c fw/dlms_model.c
 *   /tmp/dlms_host_test */
#include <stdio.h>
#include <string.h>
#include "dlms_hdlc.h"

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

int main(void)
{
    uint8_t frame[DLMS_MAX_FRAME];
    dlms_init(&obj);
    dlms_hdlc_init(&h);
    h.clock_fn = clock_fn;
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

    printf(errors ? "dlms_host_test FAIL (%d)\n" : "dlms_host_test PASS\n",
           errors);
    return errors != 0;
}
