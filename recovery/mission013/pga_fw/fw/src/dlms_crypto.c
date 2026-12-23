/* DLMS security suite 0 crypto: see dlms_crypto.h (5ah).
 * Build with -DDLMS_CRYPTO_HW_AES to use the aes128 accelerator
 * (5ai, rtl/aes128.v) for the AES primitive: expand then just
 * stores the key in rk[0..15] and encrypt/decrypt call the
 * hardware, so GCM/wrap callers are unchanged. Default is the
 * software AES (host tests, no accelerator present). */
#include "dlms_crypto.h"
/* CP004 stack: with HW AES, expand stores only the 16 B key in
 * rk, so callers need not allocate the 176 B software round-key
 * schedule on the stack (was ~160 B of the worst DLMS chain). */
#ifdef DLMS_CRYPTO_HW_AES
#define DLMS_RK_SIZE 16u
#else
#define DLMS_RK_SIZE 176u
#endif
#ifdef DLMS_CRYPTO_HW_AES
#include "aes_regs.h"
void dlms_aes128_expand(const uint8_t key[16], uint8_t rk[176])
{
    for (int i = 0; i < 16; i++) rk[i] = key[i];
}
void dlms_aes128_encrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16])
{
    aes128_hw_block(rk, in, out, 0);
}
void dlms_aes128_decrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16])
{
    aes128_hw_block(rk, in, out, 1);
}
#else

/* ---- GF(2^8) helpers, AES polynomial x^8+x^4+x^3+x+1 ---- */
static __attribute__((noinline)) uint8_t gf_mul(uint8_t a, uint8_t b)
{
    uint8_t r = 0;
    for (int i = 0; i < 8; i++) {
        uint8_t mask = (uint8_t)(-(int8_t)(b & 1u));
        r ^= (uint8_t)(a & mask);
        mask = (uint8_t)(-(int8_t)(a >> 7));
        a = (uint8_t)((a << 1) ^ (0x1Bu & mask));
        b >>= 1;
    }
    return r;
}

static uint8_t xtime(uint8_t a)
{
    return (uint8_t)((a << 1) ^ (0x1Bu & (uint8_t)(-(int8_t)(a >> 7))));
}

static __attribute__((noinline)) uint8_t gf_inv(uint8_t a)
{
    /* a^254 by square-and-multiply; a=0 maps to 0 (AES convention). */
    uint8_t r = 1, base = a;
    uint16_t e = 254;
    if (!a) return 0;
    while (e) {
        if (e & 1u) r = gf_mul(r, base);
        base = gf_mul(base, base);
        e >>= 1;
    }
    return r;
}

static __attribute__((noinline)) uint8_t sbox(uint8_t x)
{
    uint8_t s = gf_inv(x);
    return (uint8_t)(s ^ (uint8_t)((s << 1) | (s >> 7)) ^
                     (uint8_t)((s << 2) | (s >> 6)) ^
                     (uint8_t)((s << 3) | (s >> 5)) ^
                     (uint8_t)((s << 4) | (s >> 4)) ^ 0x63u);
}

static __attribute__((noinline)) uint8_t inv_sbox(uint8_t x)
{
    uint8_t s = (uint8_t)((x << 1) | (x >> 7)) ^
                (uint8_t)((x << 3) | (x >> 5)) ^
                (uint8_t)((x << 6) | (x >> 2)) ^ 0x05u;
    return gf_inv(s);
}

/* ---- AES-128 ---- */
void dlms_aes128_expand(const uint8_t key[16], uint8_t rk[176])
{
    uint8_t rcon = 1;
    for (int i = 0; i < 16; i++) rk[i] = key[i];
    for (int i = 16; i < 176; i += 4) {
        uint8_t t0 = rk[i - 4], t1 = rk[i - 3], t2 = rk[i - 2], t3 = rk[i - 1];
        if ((i & 15) == 0) {
            uint8_t u = t0;
            t0 = (uint8_t)(sbox(t1) ^ rcon);
            t1 = sbox(t2); t2 = sbox(t3); t3 = sbox(u);
            rcon = xtime(rcon);
        }
        rk[i]     = (uint8_t)(rk[i - 16] ^ t0);
        rk[i + 1] = (uint8_t)(rk[i - 15] ^ t1);
        rk[i + 2] = (uint8_t)(rk[i - 14] ^ t2);
        rk[i + 3] = (uint8_t)(rk[i - 13] ^ t3);
    }
}

static void add_rk(uint8_t s[16], const uint8_t *rk)
{
    for (int i = 0; i < 16; i++) s[i] ^= rk[i];
}

void dlms_aes128_encrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16])
{
    uint8_t s[16];
    for (int i = 0; i < 16; i++) s[i] = in[i];
    add_rk(s, rk);
    for (int round = 1; round < 10; round++) {
        uint8_t t[16];
        for (int i = 0; i < 16; i++) t[i] = sbox(s[i]);
        /* ShiftRows: state index = row + 4*col. */
        for (int r = 0; r < 4; r++)
            for (int c = 0; c < 4; c++)
                s[r + 4 * c] = t[r + 4 * ((c + r) & 3)];
        /* MixColumns. */
        for (int c = 0; c < 4; c++) {
            uint8_t *x = s + 4 * c;
            uint8_t a0 = x[0], a1 = x[1], a2 = x[2], a3 = x[3];
            uint8_t b0 = xtime(a0), b1 = xtime(a1);
            uint8_t b2 = xtime(a2), b3 = xtime(a3);
            x[0] = (uint8_t)(b0 ^ (b1 ^ a1) ^ a2 ^ a3);
            x[1] = (uint8_t)(a0 ^ b1 ^ (b2 ^ a2) ^ a3);
            x[2] = (uint8_t)(a0 ^ a1 ^ b2 ^ (b3 ^ a3));
            x[3] = (uint8_t)((b0 ^ a0) ^ a1 ^ a2 ^ b3);
        }
        add_rk(s, rk + 16 * round);
    }
    {
        uint8_t t[16];
        for (int i = 0; i < 16; i++) t[i] = sbox(s[i]);
        for (int r = 0; r < 4; r++)
            for (int c = 0; c < 4; c++)
                s[r + 4 * c] = t[r + 4 * ((c + r) & 3)];
    }
    add_rk(s, rk + 160);
    for (int i = 0; i < 16; i++) out[i] = s[i];
}

void dlms_aes128_decrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16])
{
    uint8_t s[16];
    for (int i = 0; i < 16; i++) s[i] = in[i];
    add_rk(s, rk + 160);
    for (int round = 9; round >= 1; round--) {
        uint8_t t[16];
        for (int r = 0; r < 4; r++)
            for (int c = 0; c < 4; c++)
                t[r + 4 * c] = s[r + 4 * ((c - r) & 3)];
        for (int i = 0; i < 16; i++) s[i] = inv_sbox(t[i]);
        add_rk(s, rk + 16 * round);
        for (int c = 0; c < 4; c++) {
            uint8_t *x = s + 4 * c;
            uint8_t a0 = x[0], a1 = x[1], a2 = x[2], a3 = x[3];
            /* 9=8^1, 11=8^2^1, 13=8^4^1, 14=8^4^2 (xtime powers) */
            uint8_t a[4] = {a0, a1, a2, a3}, x2[4], x4[4], x8[4];
            for (int i = 0; i < 4; i++) {
                x2[i] = xtime(a[i]); x4[i] = xtime(x2[i]);
                x8[i] = xtime(x4[i]);
            }
            for (int i = 0; i < 4; i++) {
                int j = (i + 1) & 3, k = (i + 2) & 3, l = (i + 3) & 3;
                x[i] = (uint8_t)((x8[i] ^ x4[i] ^ x2[i]) ^
                                 (x8[j] ^ x2[j] ^ a[j]) ^
                                 (x8[k] ^ x4[k] ^ a[k]) ^
                                 (x8[l] ^ a[l]));
            }
        }
    }
    {
        uint8_t t[16];
        for (int r = 0; r < 4; r++)
            for (int c = 0; c < 4; c++)
                t[r + 4 * c] = s[r + 4 * ((c - r) & 3)];
        for (int i = 0; i < 16; i++) s[i] = inv_sbox(t[i]);
    }
    add_rk(s, rk);
    for (int i = 0; i < 16; i++) out[i] = s[i];
}

#endif /* DLMS_CRYPTO_HW_AES */

/* ---- GHASH / GCM ---- */
/* y = y (x) h in GF(2^128), GCM bit convention, bitwise. */
static void ghash_mul(uint8_t y[16], const uint8_t h[16])
{
    uint8_t z[16] = {0}, v[16];
    for (int i = 0; i < 16; i++) v[i] = h[i];
    for (int i = 0; i < 128; i++) {
        uint8_t mask = (uint8_t)(-(int8_t)((y[i >> 3] >> (7 - (i & 7))) & 1u));
        for (int j = 0; j < 16; j++) z[j] ^= (uint8_t)(v[j] & mask);
        uint8_t lsb = (uint8_t)(v[15] & 1u);
        for (int j = 15; j > 0; j--)
            v[j] = (uint8_t)((v[j] >> 1) | (v[j - 1] << 7));
        v[0] >>= 1;
        v[0] ^= (uint8_t)(0xE1u & (uint8_t)(-(int8_t)lsb));
    }
    for (int i = 0; i < 16; i++) y[i] = z[i];
}

static void ghash_data(uint8_t y[16], const uint8_t h[16],
                       const uint8_t *p, uint16_t len)
{
    while (len) {
        uint16_t n = len > 16 ? 16 : len;
        for (int i = 0; i < n; i++) y[i] ^= p[i];
        ghash_mul(y, h);
        p += n; len = (uint16_t)(len - n);
    }
}

/* Tag over aad + ciphertext (ciphertext for both directions). */
static void gcm_tag(const uint8_t rk[176], const uint8_t j0[16],
                    const uint8_t *aad, uint16_t aad_len,
                    const uint8_t *ct, uint16_t ct_len,
                    uint8_t tag[DLMS_TAG_LEN])
{
    uint8_t h[16] = {0}, y[16] = {0}, s[16], lenblk[16] = {0};
    dlms_aes128_encrypt(rk, h, h);
    ghash_data(y, h, aad, aad_len);
    ghash_data(y, h, ct, ct_len);
    for (int i = 0; i < 4; i++) {
        lenblk[4 + i]  = (uint8_t)(((uint32_t)aad_len * 8u) >> (24 - 8 * i));
        lenblk[12 + i] = (uint8_t)(((uint32_t)ct_len * 8u) >> (24 - 8 * i));
    }
    for (int i = 0; i < 16; i++) y[i] ^= lenblk[i];
    ghash_mul(y, h);
    dlms_aes128_encrypt(rk, j0, s);
    for (int i = 0; i < DLMS_TAG_LEN; i++)
        tag[i] = (uint8_t)(y[i] ^ s[i]);
}

static void gcm_ctr(const uint8_t rk[176], const uint8_t j0[16],
                    const uint8_t *in, uint16_t len, uint8_t *out)
{
    uint8_t ctr[16], ks[16];
    for (int i = 0; i < 16; i++) ctr[i] = j0[i];
    while (len) {
        uint16_t n = len > 16 ? 16 : len;
        uint32_t c = ((uint32_t)ctr[12] << 24) | ((uint32_t)ctr[13] << 16) |
                     ((uint32_t)ctr[14] << 8) | ctr[15];
        c++;
        ctr[12] = (uint8_t)(c >> 24); ctr[13] = (uint8_t)(c >> 16);
        ctr[14] = (uint8_t)(c >> 8);  ctr[15] = (uint8_t)c;
        dlms_aes128_encrypt(rk, ctr, ks);
        for (int i = 0; i < n; i++) out[i] = (uint8_t)(in[i] ^ ks[i]);
        in += n; out += n; len = (uint16_t)(len - n);
    }
}

static void make_j0(const uint8_t iv[12], uint8_t j0[16])
{
    for (int i = 0; i < 12; i++) j0[i] = iv[i];
    j0[12] = j0[13] = j0[14] = 0; j0[15] = 1;
}

void dlms_gcm_encrypt(const uint8_t key[16], const uint8_t iv[12],
                      const uint8_t *aad, uint16_t aad_len,
                      const uint8_t *in, uint16_t len,
                      uint8_t *out, uint8_t tag[DLMS_TAG_LEN])
{
    uint8_t rk[DLMS_RK_SIZE], j0[16];
    dlms_aes128_expand(key, rk);
    make_j0(iv, j0);
    gcm_ctr(rk, j0, in, len, out);
    gcm_tag(rk, j0, aad, aad_len, out, len, tag);
}

int dlms_gcm_decrypt(const uint8_t key[16], const uint8_t iv[12],
                     const uint8_t *aad, uint16_t aad_len,
                     const uint8_t *in, uint16_t len,
                     const uint8_t tag[DLMS_TAG_LEN], uint8_t *out)
{
    uint8_t rk[DLMS_RK_SIZE], j0[16], want[DLMS_TAG_LEN];
    uint8_t diff = 0;
    dlms_aes128_expand(key, rk);
    make_j0(iv, j0);
    gcm_tag(rk, j0, aad, aad_len, in, len, want);
    for (int i = 0; i < DLMS_TAG_LEN; i++)
        diff |= (uint8_t)(want[i] ^ tag[i]);
    if (diff) return -1;
    gcm_ctr(rk, j0, in, len, out);
    return 0;
}

/* ---- DLMS suite-0 wrapper ---- */
static void suite0_iv_aad(const uint8_t sys_title[8], uint32_t ic,
                          uint8_t sc, const uint8_t auth_key[16],
                          uint8_t iv[12], uint8_t aad[17])
{
    for (int i = 0; i < 8; i++) iv[i] = sys_title[i];
    iv[8]  = (uint8_t)(ic >> 24); iv[9]  = (uint8_t)(ic >> 16);
    iv[10] = (uint8_t)(ic >> 8);  iv[11] = (uint8_t)ic;
    aad[0] = sc;
    for (int i = 0; i < 16; i++) aad[1 + i] = auth_key[i];
}

uint16_t dlms_cipher(const uint8_t enc_key[16],
                     const uint8_t auth_key[16],
                     const uint8_t sys_title[8], uint32_t ic,
                     uint8_t sc, const uint8_t *in, uint16_t len,
                     uint8_t *out, uint16_t out_cap)
{
    uint8_t iv[12], aad[17];
    if (sc != (DLMS_SC_AUTH | DLMS_SC_ENC) && sc != DLMS_SC_AUTH)
        return 0;
    if (out_cap < (uint16_t)(5u + len + DLMS_TAG_LEN)) return 0;
    suite0_iv_aad(sys_title, ic, sc, auth_key, iv, aad);
    out[0] = sc;
    out[1] = (uint8_t)(ic >> 24); out[2] = (uint8_t)(ic >> 16);
    out[3] = (uint8_t)(ic >> 8);  out[4] = (uint8_t)ic;
    if (sc & DLMS_SC_ENC) {
        dlms_gcm_encrypt(enc_key, iv, aad, 17, in, len,
                         out + 5, out + 5 + len);
    } else {
        /* Auth only: plaintext travels in clear, tag is GMAC
         * over it (GCM with the plaintext as ciphertext input
         * to GHASH -- same construction, no CTR step). */
        uint8_t rk[DLMS_RK_SIZE], j0[16];
        for (int i = 0; i < len; i++) out[5 + i] = in[i];
        dlms_aes128_expand(enc_key, rk);
        make_j0(iv, j0);
        gcm_tag(rk, j0, aad, 17, in, len, out + 5 + len);
    }
    return (uint16_t)(5u + len + DLMS_TAG_LEN);
}

int dlms_decipher(const uint8_t enc_key[16],
                  const uint8_t auth_key[16],
                  const uint8_t sys_title[8],
                  const uint8_t *in, uint16_t len,
                  uint8_t *out, uint16_t out_cap, uint32_t *ic_out)
{
    uint8_t iv[12], aad[17], sc;
    uint32_t ic;
    uint16_t body;
    if (len < 5u + DLMS_TAG_LEN) return -1;
    sc = in[0];
    if (sc != (DLMS_SC_AUTH | DLMS_SC_ENC) && sc != DLMS_SC_AUTH)
        return -1;
    ic = ((uint32_t)in[1] << 24) | ((uint32_t)in[2] << 16) |
         ((uint32_t)in[3] << 8) | in[4];
    body = (uint16_t)(len - 5u - DLMS_TAG_LEN);
    if (body > out_cap) return -1;
    suite0_iv_aad(sys_title, ic, sc, auth_key, iv, aad);
    if (sc & DLMS_SC_ENC) {
        if (dlms_gcm_decrypt(enc_key, iv, aad, 17, in + 5, body,
                             in + 5 + body, out))
            return -1;
    } else {
        uint8_t rk[DLMS_RK_SIZE], j0[16], want[DLMS_TAG_LEN];
        uint8_t diff = 0;
        dlms_aes128_expand(enc_key, rk);
        make_j0(iv, j0);
        gcm_tag(rk, j0, aad, 17, in + 5, body, want);
        for (int i = 0; i < DLMS_TAG_LEN; i++)
            diff |= (uint8_t)(want[i] ^ in[5 + body + i]);
        if (diff) return -1;
        for (int i = 0; i < body; i++) out[i] = in[5 + i];
    }
    if (ic_out) *ic_out = ic;
    return body;
}

/* ---- RFC 3394 key wrap ---- */
void dlms_key_wrap(const uint8_t kek[16], const uint8_t *key,
                   uint16_t key_len, uint8_t *out)
{
    uint8_t rk[DLMS_RK_SIZE], a[8], b[16];
    int n = key_len / 8;
    dlms_aes128_expand(kek, rk);
    for (int i = 0; i < 8; i++) a[i] = 0xA6u;
    for (int i = 0; i < key_len; i++) out[8 + i] = key[i];
    for (int j = 0; j < 6; j++) {
        for (int i = 1; i <= n; i++) {
            uint32_t t = (uint32_t)(n * j + i);
            for (int k = 0; k < 8; k++) {
                b[k] = a[k];
                b[8 + k] = out[8 * i + k];
            }
            dlms_aes128_encrypt(rk, b, b);
            for (int k = 0; k < 8; k++) a[k] = b[k];
            a[7] ^= (uint8_t)t; a[6] ^= (uint8_t)(t >> 8);
            a[5] ^= (uint8_t)(t >> 16); a[4] ^= (uint8_t)(t >> 24);
            for (int k = 0; k < 8; k++) out[8 * i + k] = b[8 + k];
        }
    }
    for (int i = 0; i < 8; i++) out[i] = a[i];
}

int dlms_key_unwrap(const uint8_t kek[16], const uint8_t *in,
                    uint16_t in_len, uint8_t *key_out)
{
    uint8_t rk[DLMS_RK_SIZE], a[8], b[16];
    int n;
    if (in_len < 24 || (in_len & 7u)) return -1;
    n = (in_len - 8) / 8;
    dlms_aes128_expand(kek, rk);
    for (int i = 0; i < 8; i++) a[i] = in[i];
    for (int i = 0; i < in_len - 8; i++) key_out[i] = in[8 + i];
    for (int j = 5; j >= 0; j--) {
        for (int i = n; i >= 1; i--) {
            uint32_t t = (uint32_t)(n * j + i);
            for (int k = 0; k < 8; k++) {
                b[k] = a[k];
                b[8 + k] = key_out[8 * (i - 1) + k];
            }
            b[7] ^= (uint8_t)t; b[6] ^= (uint8_t)(t >> 8);
            b[5] ^= (uint8_t)(t >> 16); b[4] ^= (uint8_t)(t >> 24);
            dlms_aes128_decrypt(rk, b, b);
            for (int k = 0; k < 8; k++) {
                a[k] = b[k];
                key_out[8 * (i - 1) + k] = b[8 + k];
            }
        }
    }
    {
        uint8_t diff = 0;
        for (int i = 0; i < 8; i++) diff |= (uint8_t)(a[i] ^ 0xA6u);
        if (diff) return -1;
    }
    return 0;
}
