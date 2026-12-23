#!/usr/bin/env python3
"""Factory provisioning image for the DLMS security store (5ak).

Reads provisioning values from a JSON file (never from argv, so
keys stay out of shell history / process lists) and emits the
128-byte provisioning record for flash offset 0x0C0000 (sector A;
sector B at 0x0C1000 must be erased). The record format is
fw/sec_store.h; commit byte is written 0x00 in the image because
a factory programmer writes the whole sector atomically enough --
for in-field re-provisioning use sec_provision(), which commits
last and erases the superseded record (anti-rollback).

JSON fields (hex strings unless noted):
  server_title, client_title   8 bytes each
  enc_key, auth_key            16 bytes each (suite 0)
  drbg_seed                    16 bytes, unique per meter, rotate
                               whenever keys rotate
  lls_password                 optional string, <= 16 chars
  allow_no_auth, allow_hls     optional booleans (default false /
                               true); no-auth is the public-client
                               nameplate association only
  seq                          optional int, default 1

Usage: pack_sec_image.py provision.json sec_image.bin
Then program sec_image.bin at flash 0x0C0000 and erase 0x0C1000
..0x0C3FFF (provisioning B + IC log) so counters start clean.
Keys in external NOR are readable with board access (see
fw/SEC_STORE_RESULTS.md) -- treat the JSON as key material.
"""
import json
import struct
import sys

SEC_FLAG_NO_AUTH, SEC_FLAG_HLS, SEC_FLAG_LLS = 0x01, 0x02, 0x04


def crc16(data: bytes) -> int:
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def field(cfg, name, n):
    v = bytes.fromhex(cfg[name])
    if len(v) != n:
        sys.exit(f"{name}: need {n} bytes, got {len(v)}")
    return v


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1]) as f:
        cfg = json.load(f)

    flags = 0
    if cfg.get("allow_no_auth"):
        flags |= SEC_FLAG_NO_AUTH
    if cfg.get("allow_hls", True):
        flags |= SEC_FLAG_HLS
    lls = cfg.get("lls_password", "").encode()
    if lls:
        if len(lls) > 16:
            sys.exit("lls_password: max 16 chars")
        flags |= SEC_FLAG_LLS
    if flags & SEC_FLAG_HLS:
        enc, auth = field(cfg, "enc_key", 16), field(cfg, "auth_key", 16)
        if not any(enc + auth):
            sys.exit("enc_key/auth_key all zero with HLS enabled")
    else:
        enc = bytes.fromhex(cfg.get("enc_key", "00" * 16))
        auth = bytes.fromhex(cfg.get("auth_key", "00" * 16))

    rec = bytearray(b"\xff" * 128)
    rec[0:4] = b"SECP"
    struct.pack_into("<H", rec, 4, 1)          # version
    rec[6] = flags
    rec[7] = len(lls)
    struct.pack_into("<I", rec, 8, int(cfg.get("seq", 1)))
    rec[12:20] = field(cfg, "server_title", 8)
    rec[20:28] = field(cfg, "client_title", 8)
    rec[28:44] = enc
    rec[44:60] = auth
    rec[60:76] = field(cfg, "drbg_seed", 16)
    rec[76:76 + len(lls)] = lls
    struct.pack_into("<H", rec, 124, crc16(bytes(rec[:124])))
    rec[126] = 0x00                            # commit

    with open(sys.argv[2], "wb") as f:
        f.write(rec)
    print(f"{sys.argv[2]}: 128 B provisioning record, flags=0x{flags:02x} "
          f"seq={cfg.get('seq', 1)} -> program at flash 0x0C0000, "
          f"erase 0x0C1000..0x0C3FFF")


if __name__ == "__main__":
    main()
