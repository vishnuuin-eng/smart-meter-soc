/* CP004 failing-first evidence: FW-01 false cal validity +
 * FW-02 silent energy rollback, against CP003 meter_state API.
 * Every FAIL here is a reproduced defect (expected pre-fix).
 * Build: gcc -std=c99 -Wall -Wextra -O1 -g -I fw -o /tmp/cp004_prefix \
 *   recovery/cp004_fw/cp004_prefix_test.c fw/meter_state.c \
 *   fw/dlms_model.c fw/profile_flash.c */
#include <stdio.h>
#include <string.h>
#include "meter_state.h"
static int defects;
#define EXPECT(cond,msg) do{ if(cond) printf("ok: %s\n",msg); \
  else {printf("DEFECT: %s (line %d)\n",msg,__LINE__); defects++;} }while(0)
static uint8_t nor[2*4096];
static int read_fail_from; /* byte offset >= this fails, -1 off */
static bool nor_read(void*c,uint32_t a,uint8_t*b,uint32_t n){(void)c;
  if(a<MS_BASE_ADDR||a+n>MS_BASE_ADDR+sizeof nor) return false;
  if(read_fail_from>=0 && (int)(a-MS_BASE_ADDR)>=read_fail_from) return false;
  memcpy(b,nor+(a-MS_BASE_ADDR),n); return true;}
static bool nor_program(void*c,uint32_t a,const uint8_t*b,uint32_t n){(void)c;
  if(a<MS_BASE_ADDR||a+n>MS_BASE_ADDR+sizeof nor) return false;
  for(uint32_t i=0;i<n;i++) nor[a-MS_BASE_ADDR+i]&=b[i]; return true;}
static bool nor_erase(void*c,uint32_t a){(void)c;
  if(a<MS_BASE_ADDR||a>=MS_BASE_ADDR+sizeof nor) return false;
  memset(nor+(a-MS_BASE_ADDR),0xFF,4096); return true;}
static pf_ops_t ops={nor_read,nor_program,nor_erase,0};
static void blank(void){memset(nor,0xFF,sizeof nor);read_fail_from=-1;}
/* craft a CP003-format record directly (CRC valid) */
static void craft(int sector,int slot,uint32_t seq,int64_t energy,
                  uint8_t cal_byte){
  uint8_t *r=nor+sector*4096+slot*MS_RECORD_SIZE;
  memset(r,0xFF,MS_RECORD_SIZE); memcpy(r,"MST1",4);
  memcpy(r+4,&seq,4); uint64_t creep=0; memcpy(r+8,&creep,8);
  dlms_objects_t o; dlms_init(&o); o.active_import=energy;
  memcpy(r+16,&o,72); r[16+70]=cal_byte; r[91]=1;
  uint16_t crc=pf_crc16(r,88); r[88]=crc; r[89]=crc>>8; r[90]=0;
}
int main(void){
  dlms_objects_t o,r; uint64_t creep,rc;
  /* FW-01a: uncalibrated save must not load as calibrated */
  blank(); dlms_init(&o); o.active_import=500;
  EXPECT(!o.cal_valid,"precondition cal_valid=false");
  EXPECT(ms_save(&ops,&o,0),"save uncalibrated state");
  dlms_init(&r);
  bool ok=ms_load(&ops,&r,&rc);
  printf("  load ok=%d cal_valid=%d energy=%lld\n",ok,r.cal_valid,
         (long long)r.active_import);
  EXPECT(ok && !r.cal_valid && r.active_import==500,
         "FW-01 uncalibrated preserved across save/reboot");
  /* FW-01b: invalid cal byte (0x5A) in CRC-valid record */
  blank(); craft(0,0,1,700,0x5A); dlms_init(&r);
  ok=ms_load(&ops,&r,&rc);
  printf("  load ok=%d cal_valid=%d energy=%lld\n",ok,r.cal_valid,
         (long long)r.active_import);
  EXPECT(!r.cal_valid,"FW-01 invalid cal state not activated");
  /* FW-02a: read failure on newest record -> silent rollback? */
  blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
  o.active_import=200; ms_save(&ops,&o,0);
  read_fail_from=MS_RECORD_SIZE; /* newest (slot1) unreadable */
  dlms_init(&r); ok=ms_load(&ops,&r,&rc); read_fail_from=-1;
  printf("  load ok=%d energy=%lld (newest 200 unreadable)\n",ok,
         (long long)r.active_import);
  EXPECT(!ok,"FW-02 read-fail newest: load must not report clean success");
  /* FW-02b: corrupt newest -> fallback reported as clean success */
  blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
  o.active_import=200; ms_save(&ops,&o,0);
  nor[MS_RECORD_SIZE+20]^=1;
  dlms_init(&r); ok=ms_load(&ops,&r,&rc);
  printf("  load ok=%d energy=%lld (newest corrupt)\n",ok,
         (long long)r.active_import);
  EXPECT(!ok,"FW-02 corrupt newest: rollback must be signalled");
  /* FW-02c: sequence wrap: seq 0xFFFFFFFE (old) vs seq 1 (newer) */
  blank(); craft(0,0,0xFFFFFFFEu,100,0); craft(0,1,1,200,0);
  dlms_init(&r); ok=ms_load(&ops,&r,&rc);
  printf("  load ok=%d energy=%lld (wrapped seq1 is newest)\n",ok,
         (long long)r.active_import);
  EXPECT(ok && r.active_import==200,"FW-02 monotonic seq across wrap");
  /* FW-02d: destructive save when newest sector unreadable:
   * 42 saves fill sector0, 43rd lands sector1; then sector1
   * reads fail and a save must not erase sector1. */
  blank(); dlms_init(&o);
  for(int i=1;i<=43;i++){o.active_import=i; ms_save(&ops,&o,0);}
  read_fail_from=4096; o.active_import=44;
  bool sok=ms_save(&ops,&o,0); read_fail_from=-1;
  dlms_init(&r); ok=ms_load(&ops,&r,&rc);
  printf("  save-under-readfail ok=%d, reload ok=%d energy=%lld "
         "(43 was newest before)\n",sok,ok,(long long)r.active_import);
  EXPECT(!sok && ok && r.active_import==43,
         "FW-02 save under read failure must refuse, newest preserved");
  /* FW-02e: ALL reads fail during save -> must not program over
   * existing records (scan would see a blank flash) */
  blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
  read_fail_from=0; o.active_import=200;
  sok=ms_save(&ops,&o,0); read_fail_from=-1;
  dlms_init(&r); ok=ms_load(&ops,&r,&rc);
  printf("  save-all-readfail ok=%d reload ok=%d energy=%lld\n",sok,ok,
         (long long)r.active_import);
  EXPECT(!sok && ok && r.active_import==100,
         "FW-02 save with no readable flash must refuse, record intact");
  printf(defects?"PREFIX DEFECTS REPRODUCED: %d\n":"NO DEFECTS\n",defects);
  return defects!=0;
}
