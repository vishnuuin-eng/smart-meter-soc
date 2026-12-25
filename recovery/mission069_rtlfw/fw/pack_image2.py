#!/usr/bin/env python3
"""Mission069 image packer v2: 32 B header + payload, AES-128
CBC-MAC tag (see rtl/boot_verify.v header for format/security
limits). Host tooling only; AES via openssl CLI (validated
against FIPS-197 vector in --selftest). The MAC key here is a
TEST key for candidate TB; production key must come from OTP
provisioning, never from a file in the repo."""
import struct, subprocess, sys

MAGIC = {"boot": b"SMT2", "ovl": b"OVL2"}

def aes_block(key: bytes, blk: bytes) -> bytes:
    p = subprocess.run(["openssl", "enc", "-aes-128-ecb", "-K",
                        key.hex(), "-nopad", "-nosalt"],
                       input=blk, capture_output=True, check=True)
    return p.stdout

def cbc_mac(key: bytes, msg: bytes) -> bytes:
    x = bytes(16)
    pad = (-len(msg)) % 16
    msg = msg + bytes(pad)
    for i in range(0, len(msg), 16):
        x = aes_block(key, bytes(a ^ b for a, b in zip(x, msg[i:i+16])))
    return x

def pack(kind, payload, key, seq=1, abi=1, slot_id=0, entry_off=0):
    hdr0 = MAGIC[kind] + struct.pack("<III", len(payload),
           (slot_id << 24) | (abi << 16) | (seq & 0xFFFF), entry_off)
    tag = cbc_mac(key, hdr0 + payload)
    return hdr0 + tag + payload

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        # FIPS-197 AES-128 vector
        k = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
        p = bytes.fromhex("00112233445566778899aabbccddeeff")
        assert aes_block(k, p).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"
        print("pack_image2 selftest PASS (FIPS-197)")
    else:
        print(__doc__)
