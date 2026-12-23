/* DLMS/COSEM security suite 0 crypto (milestone 5ah,
 * IEC 62056-5-3 / IS 15959): AES-128, AES-GCM-128 ciphering and
 * AES key wrap for key transfer.
 *
 * Suite 0 parameters: IV = system title (8 B) || invocation
 * counter (4 B, big-endian); AAD = security control byte ||
 * authentication key (16 B); authentication tag truncated to
 * 12 B. Security control: bit 4 = authentication, bit 5 =
 * encryption, bits 0-3 = suite id (0). 0x30 = auth+enc,
 * 0x10 = auth only (HLS-GMAC), 0x20 = enc only.
 *
 * PPA: ROM on this SoC is not data-readable (5t), so no S-box or
 * GHASH tables -- the S-box is computed in GF(2^8) and GHASH is
 * bitwise. That trades cycles (irrelevant at DLMS frame rates;
 * firmware mostly sleeps) for zero table bytes and no SRAM table
 * build at boot. No heap, no division, fixed-size stack only.
 *
 * Caller duties (not done here): persist and monotonically
 * increase the invocation counter, never reuse (key, IV), reject
 * received counters <= last seen (replay), provision keys.
 */
#ifndef DLMS_CRYPTO_H
#define DLMS_CRYPTO_H
#include <stdint.h>

#define DLMS_SC_AUTH 0x10u
#define DLMS_SC_ENC  0x20u
#define DLMS_TAG_LEN 12

/* AES-128 single block. rk is the expanded key (176 B) so the
 * caller controls where key material lives and can wipe it. */
void dlms_aes128_expand(const uint8_t key[16], uint8_t rk[176]);
void dlms_aes128_encrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16]);
void dlms_aes128_decrypt(const uint8_t rk[176], const uint8_t in[16],
                         uint8_t out[16]);

/* AES-GCM-128, 12-byte IV, arbitrary AAD/plaintext lengths.
 * encrypt writes len ciphertext bytes + DLMS_TAG_LEN tag bytes
 * after them is the caller's job: tag goes to tag[12].
 * decrypt verifies the 12-byte tag first (constant-time compare)
 * and only then writes plaintext; returns 0 on success, -1 on
 * tag mismatch (plaintext buffer untouched). in/out may alias. */
void dlms_gcm_encrypt(const uint8_t key[16], const uint8_t iv[12],
                      const uint8_t *aad, uint16_t aad_len,
                      const uint8_t *in, uint16_t len,
                      uint8_t *out, uint8_t tag[DLMS_TAG_LEN]);
int dlms_gcm_decrypt(const uint8_t key[16], const uint8_t iv[12],
                     const uint8_t *aad, uint16_t aad_len,
                     const uint8_t *in, uint16_t len,
                     const uint8_t tag[DLMS_TAG_LEN], uint8_t *out);

/* Suite-0 ciphered APDU body: out = SC || IC(4) || ciphertext ||
 * tag(12) for auth+enc; for auth-only out = SC || IC(4) ||
 * plaintext || tag(12) (HLS-GMAC shape). Returns bytes written,
 * or 0 if sc is not 0x10/0x30 or out_cap is too small.
 * enc-only (0x20) is not emitted: no Indian profile needs it and
 * unauthenticated ciphering is a footgun; revisit if a tender
 * asks. */
uint16_t dlms_cipher(const uint8_t enc_key[16],
                     const uint8_t auth_key[16],
                     const uint8_t sys_title[8], uint32_t ic,
                     uint8_t sc, const uint8_t *in, uint16_t len,
                     uint8_t *out, uint16_t out_cap);

/* Inverse of dlms_cipher. in = SC || IC(4) || body || tag(12).
 * Verifies tag and that SC is 0x10/0x30; writes plaintext (for
 * auth-only, the authenticated plaintext) to out, stores the
 * received invocation counter in *ic_out (caller checks replay),
 * returns plaintext length or -1 on any failure. */
int dlms_decipher(const uint8_t enc_key[16],
                  const uint8_t auth_key[16],
                  const uint8_t sys_title[8],
                  const uint8_t *in, uint16_t len,
                  uint8_t *out, uint16_t out_cap, uint32_t *ic_out);

/* AES key wrap / unwrap (RFC 3394), as used by DLMS key
 * transfer (global key change). key_len must be a multiple of 8,
 * >= 16 (16 for suite 0). wrap writes key_len+8 bytes. unwrap
 * returns 0 on success, -1 if the integrity check fails. */
void dlms_key_wrap(const uint8_t kek[16], const uint8_t *key,
                   uint16_t key_len, uint8_t *out);
int dlms_key_unwrap(const uint8_t kek[16], const uint8_t *in,
                    uint16_t in_len, uint8_t *key_out);

#endif /* DLMS_CRYPTO_H */
