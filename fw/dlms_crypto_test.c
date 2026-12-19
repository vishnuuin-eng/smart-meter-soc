/* Host test for DLMS suite-0 crypto (milestone 5ah).
 * Vectors: FIPS-197 AES, NIST SP 800-38D GCM cases, RFC 3394
 * key wrap -- cross-checked against openssl (AES-ECB / AES-wrap)
 * plus an independent Python GCM construction, not the C code.
 * Build+run from project/meter/:
 *   gcc -std=c99 -Wall -Wextra -O1 -o /tmp/dlms_crypto_test \
 *       fw/dlms_crypto_test.c fw/dlms_crypto.c
 *   /tmp/dlms_crypto_test */
#include <stdio.h>
#include <string.h>
#include "dlms_crypto.h"

static int errors;
#define CHECK(cond, msg) do { \
    if (cond) printf("ok: %s\n", msg); \
    else { printf("FAIL: %s\n", msg); errors++; } } while (0)

static int unhex(const char *s, uint8_t *out)
{
    int n = 0;
    while (s[2 * n]) {
        unsigned v;
        sscanf(s + 2 * n, "%2x", &v);
        out[n++] = (uint8_t)v;
    }
    return n;
}

int main(void)
{
    uint8_t key[16], pt[64], ct[64], out[64], tag[12], iv[12], aad[32];
    uint8_t rk[176], buf[128], buf2[128];
    int n;

    /* FIPS-197 AES-128 encrypt + decrypt. */
    unhex("000102030405060708090a0b0c0d0e0f", key);
    unhex("00112233445566778899aabbccddeeff", pt);
    dlms_aes128_expand(key, rk);
    dlms_aes128_encrypt(rk, pt, ct);
    n = unhex("69c4e0d86a7b0430d8cdb78070b4c55a", buf);
    CHECK(memcmp(ct, buf, 16) == 0, "AES-128 encrypt FIPS-197");
    dlms_aes128_decrypt(rk, ct, out);
    CHECK(memcmp(out, pt, 16) == 0, "AES-128 decrypt round-trip");
    /* Zero key / zero block. */
    memset(key, 0, 16); memset(pt, 0, 16);
    dlms_aes128_expand(key, rk);
    dlms_aes128_encrypt(rk, pt, ct);
    unhex("66e94bd4ef8a2c3b884cfa59ca342b2e", buf);
    CHECK(memcmp(ct, buf, 16) == 0, "AES-128 zero vector");

    /* SP 800-38D case 2: zero key/IV, 16 B zero plaintext. */
    memset(iv, 0, 12); memset(pt, 0, 16);
    dlms_gcm_encrypt(key, iv, NULL, 0, pt, 16, ct, tag);
    unhex("0388dace60b6a392f328c2b971b2fe78", buf);
    CHECK(memcmp(ct, buf, 16) == 0, "GCM NIST case2 ciphertext");
    unhex("ab6e47d42cec13bdf53a67b21257bddf", buf);
    CHECK(memcmp(tag, buf, 12) == 0, "GCM NIST case2 tag (12B trunc)");
    CHECK(dlms_gcm_decrypt(key, iv, NULL, 0, ct, 16, tag, out) == 0 &&
          memcmp(out, pt, 16) == 0, "GCM decrypt round-trip");
    ct[0] ^= 1;
    memset(out, 0xAA, 16);
    CHECK(dlms_gcm_decrypt(key, iv, NULL, 0, ct, 16, tag, out) == -1 &&
          out[0] == 0xAA, "GCM tampered ct rejected, out untouched");
    ct[0] ^= 1; tag[11] ^= 1;
    CHECK(dlms_gcm_decrypt(key, iv, NULL, 0, ct, 16, tag, out) == -1,
          "GCM tampered tag rejected");

    /* SP 800-38D AAD case: 60 B pt, 20 B AAD (partial blocks). */
    unhex("feffe9928665731c6d6a8f9467308308", key);
    unhex("cafebabefacedbaddecaf888", iv);
    n = unhex("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da"
              "2e4c303d8a318a721c3c0c95956809532fcf0e2449a6b525b16"
              "aedf5aa0de657ba637b39", pt);
    unhex("feedfacedeadbeeffeedfacedeadbeefabaddad2", aad);
    dlms_gcm_encrypt(key, iv, aad, 20, pt, (uint16_t)n, ct, tag);
    unhex("42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e"
          "2329aca12e21d514b25466931c7d8f6a5aac84aa051ba30b396a0"
          "aac973d58e091", buf);
    CHECK(memcmp(ct, buf, n) == 0, "GCM NIST AAD ciphertext");
    unhex("5bc94fbc3221a5db94fae95ae7121a47", buf);
    CHECK(memcmp(tag, buf, 12) == 0, "GCM NIST AAD tag");
    CHECK(dlms_gcm_decrypt(key, iv, aad, 20, ct, (uint16_t)n, tag,
                           out) == 0 && memcmp(out, pt, n) == 0,
          "GCM NIST AAD decrypt");

    /* DLMS suite 0, SC=0x30: default keys, ST=MMM+serial, IC=1,
     * GET-request APDU. Vector from the Python/openssl oracle. */
    {
        uint8_t enc[16], auth[16], st[8];
        uint32_t ic_out = 0;
        int m;
        for (int i = 0; i < 16; i++) { enc[i] = i; auth[i] = 0xD0 + i; }
        memcpy(st, "MMM\0\0\0\0\1", 8);
        n = unhex("c001c1000100010800ff0200", pt);
        m = dlms_cipher(enc, auth, st, 1, 0x30, pt, (uint16_t)n,
                        buf, sizeof buf);
        CHECK(m == 5 + n + 12, "suite0 cipher length");
        CHECK(buf[0] == 0x30 && buf[4] == 1, "suite0 SC||IC header");
        unhex("58446a0e50566bc0dfae9fd8", buf2);
        CHECK(memcmp(buf + 5, buf2, n) == 0, "suite0 ciphertext vector");
        unhex("bb2c26725e6d3fbcb2ad9fb0", buf2);
        CHECK(memcmp(buf + 5 + n, buf2, 12) == 0, "suite0 tag vector");
        CHECK(dlms_decipher(enc, auth, st, buf, (uint16_t)m, out,
                            sizeof out, &ic_out) == n &&
              memcmp(out, pt, n) == 0 && ic_out == 1,
              "suite0 decipher round-trip + IC");
        buf[6] ^= 1;
        CHECK(dlms_decipher(enc, auth, st, buf, (uint16_t)m, out,
                            sizeof out, &ic_out) == -1,
              "suite0 tampered body rejected");
        buf[6] ^= 1; buf[0] = 0x20;
        CHECK(dlms_decipher(enc, auth, st, buf, (uint16_t)m, out,
                            sizeof out, &ic_out) == -1,
              "suite0 enc-only SC rejected");
        CHECK(dlms_cipher(enc, auth, st, 2, 0x20, pt, (uint16_t)n,
                          buf, sizeof buf) == 0,
              "suite0 enc-only not emitted");
        CHECK(dlms_cipher(enc, auth, st, 2, 0x30, pt, (uint16_t)n,
                          buf, 10) == 0, "suite0 small out_cap rejected");

        /* Auth-only HLS-GMAC shape, SC=0x10, 16 B challenge. */
        n = unhex("00112233445566778899aabbccddeeff", pt);
        m = dlms_cipher(enc, auth, st, 1, 0x10, pt, (uint16_t)n,
                        buf, sizeof buf);
        CHECK(m == 5 + n + 12 && memcmp(buf + 5, pt, n) == 0,
              "HLS-GMAC plaintext in clear");
        unhex("3f96044ebebc4d6de64c007e", buf2);
        CHECK(memcmp(buf + 5 + n, buf2, 12) == 0, "HLS-GMAC tag vector");
        CHECK(dlms_decipher(enc, auth, st, buf, (uint16_t)m, out,
                            sizeof out, &ic_out) == n &&
              memcmp(out, pt, n) == 0, "HLS-GMAC verify round-trip");
        buf[5] ^= 1;
        CHECK(dlms_decipher(enc, auth, st, buf, (uint16_t)m, out,
                            sizeof out, &ic_out) == -1,
              "HLS-GMAC tampered challenge rejected");
    }

    /* RFC 3394 key wrap: 128-bit key under 128-bit KEK. */
    unhex("000102030405060708090a0b0c0d0e0f", key);
    unhex("00112233445566778899aabbccddeeff", pt);
    dlms_key_wrap(key, pt, 16, buf);
    unhex("1fa68b0a8112b447aef34bd8fb5a7b829d3e862371d2cfe5", buf2);
    CHECK(memcmp(buf, buf2, 24) == 0, "RFC3394 wrap vector");
    CHECK(dlms_key_unwrap(key, buf, 24, out) == 0 &&
          memcmp(out, pt, 16) == 0, "RFC3394 unwrap round-trip");
    buf[23] ^= 1;
    CHECK(dlms_key_unwrap(key, buf, 24, out) == -1,
          "RFC3394 corrupted wrap rejected");
    CHECK(dlms_key_unwrap(key, buf, 20, out) == -1,
          "RFC3394 bad length rejected");

    printf(errors ? "dlms_crypto_test FAIL (%d)\n"
                  : "dlms_crypto_test PASS\n", errors);
    return errors != 0;
}
