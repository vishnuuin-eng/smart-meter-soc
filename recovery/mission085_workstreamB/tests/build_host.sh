#!/bin/bash
# Host comparison build: production feed vs candidate slots.
set -u
FW=../../fw
CC=${CC:-cc}
FLAGS="-std=c99 -O1 -Wall -Wextra -I$FW -Isrc -DPF_INIT_IN_OVERLAY -DPF_APPEND_IN_OVERLAY"
fail=0
run(){ echo "+ $*"; "$@"; e=$?; echo "exit=$e"; [ $e -ne 0 ] && fail=1; }
mkdir -p build/host
# candidate slot TUs: rename entry + lib memcpy/memset
REN_TMPL="-Dpf_crc16=pf_crc16_085 -Dpf_count=pf_count_085 -Dpf_iter_init=pf_iter_init_085 -Dpf_iter_next=pf_iter_next_085 -Dpf_get=pf_get_085 -Ddlms_build_aare=dlms_build_aare_085 -Ddlms_aes128_encrypt=dlms_aes128_encrypt_085 -Ddlms_aes128_decrypt=dlms_aes128_decrypt_085 -Ddlms_aes128_expand=dlms_aes128_expand_085 -Ddlms_gcm_encrypt=dlms_gcm_encrypt_085 -Ddlms_gcm_decrypt=dlms_gcm_decrypt_085 -Ddlms_key_wrap=dlms_key_wrap_085 -Ddlms_key_unwrap=dlms_key_unwrap_085 -Ddlms_cipher=dlms_cipher_085 -Ddlms_decipher=dlms_decipher_085 -Doverlay_dlms_entry=overlay_dlms_entry_085"
for s in get profile frame assoc crypto set; do
  REN=$(echo "$REN_TMPL" | sed "s/_085/_085_$s/g")
  run $CC $FLAGS $REN -Doverlay_entry=entry_$s -Dmemcpy=m085_memcpy_$s -Dmemset=m085_memset_$s -c src/slot_${s}085.c -o build/host/slot_$s.o
done
run $CC $FLAGS -Ddlms_hdlc_feed=feed085 -c src/hdlc_res085.c -o build/host/hdlc_res.o
run $CC $FLAGS -c tests/host_compare.c -o build/host/host_compare.o
# production TUs
for f in dlms_hdlc dlms_block dlms_model dlms_profile profile_flash dlms_crypto dlms_aare overlay_dlms; do
  run $CC $FLAGS -c $FW/$f.c -o build/host/prod_$f.o
done
run $CC build/host/*.o -o build/host/host_compare
if [ $fail -eq 0 ]; then run ./build/host/host_compare; fi
echo "HOST_COMPARE overall fail=$fail"
exit $fail
