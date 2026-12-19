#!/usr/bin/env python3
"""Serial AES-128 algorithm model mirroring rtl/aes128.v exactly.

State/key layout: index i = col*4 + row, byte 0 = first FIPS-197 byte.
Key schedule is on-the-fly in place, forward for encrypt and reverse
for decrypt (no 176 B round-key store -- PPA). Validates the exact
in-place update orders the RTL FSM uses, against FIPS-197 vectors.
"""
SBOX = []
for x in range(256):
    # GF(2^8) inverse (poly 0x11b) + affine transform
    inv = 0
    if x:
        a, b = x, 1
        # brute force inverse: fine for a model
        for c in range(1, 256):
            p, aa, bb = 0, x, c
            for _ in range(8):
                if bb & 1:
                    p ^= aa
                aa = ((aa << 1) ^ (0x1b if aa & 0x80 else 0)) & 0xff
                bb >>= 1
            if p == 1:
                inv = c
                break
    s = inv
    for r in (1, 2, 3, 4):
        s ^= ((inv << r) | (inv >> (8 - r))) & 0xff
    SBOX.append((s ^ 0x63) & 0xff)
INV_SBOX = [0] * 256
for i, v in enumerate(SBOX):
    INV_SBOX[v] = i
RCON = [0, 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]


def xtime(a):
    return ((a << 1) ^ (0x1b if a & 0x80 else 0)) & 0xff


def mul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = xtime(a)
        b >>= 1
    return p


def expand_fwd(rk, rnd):
    """rk_r-1 -> rk_r, in place, RTL order: temp first, then i=0..15."""
    temp = [SBOX[rk[13]], SBOX[rk[14]], SBOX[rk[15]], SBOX[rk[12]]]
    temp[0] ^= RCON[rnd]
    for i in range(16):
        rk[i] ^= temp[i] if i < 4 else rk[i - 4]
    return rk


def expand_rev(rk, rnd):
    """rk_r -> rk_r-1, in place, RTL order: i=15..4, temp, i=3..0."""
    for i in range(15, 3, -1):
        rk[i] ^= rk[i - 4]
    temp = [SBOX[rk[13]], SBOX[rk[14]], SBOX[rk[15]], SBOX[rk[12]]]
    temp[0] ^= RCON[rnd]
    for i in range(4):
        rk[i] ^= temp[i]
    return rk


def transform(st, rk, enc, final):
    """One round, column-serial as in RTL: gather 4, sbox, mix, write tmp."""
    tmp = [0] * 16
    for c in range(4):
        col = []
        for r in range(4):
            src_col = (c + r) % 4 if enc else (c - r) % 4
            b = st[src_col * 4 + r]
            col.append(SBOX[b] if enc else INV_SBOX[b])
        if enc:
            if not final:
                col = [mul(col[0], 2) ^ mul(col[1], 3) ^ col[2] ^ col[3],
                       col[0] ^ mul(col[1], 2) ^ mul(col[2], 3) ^ col[3],
                       col[0] ^ col[1] ^ mul(col[2], 2) ^ mul(col[3], 3),
                       mul(col[0], 3) ^ col[1] ^ col[2] ^ mul(col[3], 2)]
            col = [col[r] ^ rk[c * 4 + r] for r in range(4)]
        else:
            col = [col[r] ^ rk[c * 4 + r] for r in range(4)]
            if not final:
                col = [mul(col[0], 14) ^ mul(col[1], 11) ^ mul(col[2], 13) ^ mul(col[3], 9),
                       mul(col[0], 9) ^ mul(col[1], 14) ^ mul(col[2], 11) ^ mul(col[3], 13),
                       mul(col[0], 13) ^ mul(col[1], 9) ^ mul(col[2], 14) ^ mul(col[3], 11),
                       mul(col[0], 11) ^ mul(col[1], 13) ^ mul(col[2], 9) ^ mul(col[3], 14)]
        tmp[c * 4:c * 4 + 4] = col
    return tmp


def aes_encrypt(key, data):
    rk, st = list(key), [d ^ k for d, k in zip(data, key)]
    for rnd in range(1, 11):
        rk = expand_fwd(rk, rnd)
        st = transform(st, rk, enc=True, final=(rnd == 10))
    return bytes(st)


def aes_decrypt(key, data):
    rk = list(key)
    for rnd in range(1, 11):
        rk = expand_fwd(rk, rnd)
    st = [d ^ k for d, k in zip(data, rk)]
    for rnd in range(9, 0, -1):
        rk = expand_rev(rk, rnd + 1)
        st = transform(st, rk, enc=False, final=False)
    rk = expand_rev(rk, 1)
    st = transform(st, rk, enc=False, final=True)
    return bytes(st)


if __name__ == "__main__":
    # FIPS-197 Appendix B / C.1 and the all-zero vector
    cases = [
        ("000102030405060708090a0b0c0d0e0f",
         "00112233445566778899aabbccddeeff",
         "69c4e0d86a7b0430d8cdb78070b4c55a"),
        ("00000000000000000000000000000000",
         "00000000000000000000000000000000",
         "66e94bd4ef8a2c3b884cfa59ca342b2e"),
        ("2b7e151628aed2a6abf7158809cf4f3c",
         "3243f6a8885a308d313198a2e0370734",
         "3925841d02dc09fbdc118597196a0b32"),
    ]
    for k, p, c in cases:
        key, pt, ct = bytes.fromhex(k), bytes.fromhex(p), bytes.fromhex(c)
        assert aes_encrypt(key, pt) == ct, (k, aes_encrypt(key, pt).hex())
        assert aes_decrypt(key, ct) == pt, k
        print("PASS", k[:8], "enc+dec")
    print("aes_model: all FIPS-197 vectors PASS")
