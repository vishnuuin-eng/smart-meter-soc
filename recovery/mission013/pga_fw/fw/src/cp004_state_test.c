/* CP004 FW-01/FW-02 fault-injection suite for meter_state v2.
 * Simulated NOR: 1->0 program, 256 B page program with the
 * spi_flash.c page-edge split emulated in the ops layer (the
 * contract meter_state relies on), sector erase, and fault
 * knobs for read/program/erase/power-cut at byte granularity.
 * Build: gcc -std=c99 -Wall -Wextra -O1 -g \
 *   -fsanitize=signed-integer-overflow,undefined \
 *   -fno-sanitize-recover=all -o /tmp/cp004_state_test \
 *   fw/cp004_state_test.c fw/meter_state.c fw/dlms_model.c \
 *   fw/profile_flash.c && /tmp/cp004_state_test */
#include <stdio.h>
#include <string.h>
#include "meter_state.h"
#include "overlay.h"      /* partition separation asserts */
#include "sec_store.h"
static int errors, checks;
#define CHECK(cond,msg) do{ checks++; \
  if(cond) printf("ok: %s\n",msg); \
  else {printf("FAIL: %s (line %d)\n",msg,__LINE__); errors++;} }while(0)

static uint8_t nor[2*4096];
static int read_fail_from, read_fail_to; /* byte range, -1 off */
static long prog_budget;   /* >=0: power cut after this many prog bytes */
static int erase_fail, erase_partial; /* partial: first 1000 B only */
static bool nor_read(void*c,uint32_t a,uint8_t*b,uint32_t n){(void)c;
  if(a<MS_BASE_ADDR||a+n>MS_BASE_ADDR+sizeof nor) return false;
  int off=(int)(a-MS_BASE_ADDR);
  if(read_fail_from>=0 && off+(int)n>read_fail_from && off<read_fail_to)
    return false;
  memcpy(b,nor+off,n); return true;}
static bool nor_program(void*c,uint32_t a,const uint8_t*b,uint32_t n){
  (void)c;
  if(a<MS_BASE_ADDR||a+n>MS_BASE_ADDR+sizeof nor) return false;
  while(n){ /* spi_flash.c: split at 256 B page edges */
    uint32_t chunk=256u-(a&0xFFu); if(chunk>n) chunk=n;
    for(uint32_t i=0;i<chunk;i++){
      if(prog_budget==0) return false;      /* power cut */
      if(prog_budget>0) prog_budget--;
      nor[a-MS_BASE_ADDR+i]&=b[i];
    }
    a+=chunk; b+=chunk; n-=chunk;
  }
  return true;}
static bool nor_erase(void*c,uint32_t a){(void)c;
  if(a<MS_BASE_ADDR||a>=MS_BASE_ADDR+sizeof nor) return false;
  if(erase_fail) return false;
  memset(nor+(a-MS_BASE_ADDR),0xFF,erase_partial?1000:4096);
  return true;}
static pf_ops_t ops={nor_read,nor_program,nor_erase,0};
static void blank(void){memset(nor,0xFF,sizeof nor);
  read_fail_from=-1; prog_budget=-1; erase_fail=erase_partial=0;}
static uint32_t flash_hash(void){uint32_t h=2166136261u;
  for(unsigned i=0;i<sizeof nor;i++){h^=nor[i];h*=16777619u;} return h;}
static void craft(int sector,int slot,uint32_t seq,int64_t energy,
                  uint8_t cal_byte,uint8_t version){
  uint8_t *r=nor+sector*4096+slot*MS_RECORD_SIZE;
  memset(r,0xFF,MS_RECORD_SIZE); memcpy(r,"MST1",4);
  memcpy(r+4,&seq,4); uint64_t creep=12345; memcpy(r+8,&creep,8);
  dlms_objects_t o; dlms_init(&o); o.active_import=energy;
  o.gain_q14=17000; o.phase_cal_urad=-391;
  memcpy(r+16,&o,72); r[16+70]=cal_byte; r[16+71]=0; r[91]=version;
  uint16_t crc=pf_crc16(r,88); r[88]=crc; r[89]=crc>>8; r[90]=0;
}
static dlms_objects_t o,r; static uint64_t rc;
static uint8_t load(void){dlms_init(&r); return ms_load2(&ops,&r,&rc);}

int main(void){
  /* --- partition separation (code-level, hardware unverified) */
  CHECK(MS_BASE_ADDR==0x0CA000u && MS_BASE_ADDR+2*4096u==0x0CC000u,
        "meter-state partition 0x0CA000-0x0CC000");
  CHECK(OVERLAY_SLOT_STATE_SAVE+0x800u<=MS_BASE_ADDR &&
        SEC_BASE_ADDR+4*4096u<=OVERLAY_SLOT_DLMS &&
        PF_BASE_ADDR+PF_SECTORS*4096u<=SEC_BASE_ADDR,
        "partitions disjoint: profile<sec<overlay<meter-state");

  /* --- FW-01 cal validity separation */
  blank(); dlms_init(&o); o.active_import=500;
  dlms_set_gain_q14(&o,17000);            /* tweak, not provisioned */
  CHECK((ms_save2(&ops,&o,999)&7u)==MS_OK,"uncal save ok");
  uint8_t st=load();
  CHECK((st&7u)==MS_OK && !r.cal_valid && r.active_import==500 &&
        r.gain_q14==16384 && r.phase_cal_urad==3100 && rc==0,
        "uncal preserved: energy kept, cal defaults, creep 0");
  blank(); dlms_init(&o); o.active_import=600; o.cal_valid=true;
  o.gain_q14=17000;                        /* RAM-only cal claim */
  st=ms_save2(&ops,&o,0);
  CHECK((st&MS_F_CAL_REFUSED) && !o.cal_valid,
        "periodic save refuses RAM-only cal activation");
  st=load();
  CHECK(!r.cal_valid && r.active_import==600 && r.gain_q14==16384,
        "refused activation loads uncalibrated");
  blank(); dlms_init(&o); o.gain_q14=17000; o.phase_cal_urad=-391;
  CHECK((ms_provision_cal(&ops,&o,777,0xDEADBEEF)&7u)==MS_REFUSED
        && !o.cal_valid,"provision wrong magic refused");
  CHECK(ms_provision_cal(&ops,&o,777,MS_PROVISION_MAGIC)==MS_OK
        && o.cal_valid,"provision explicit activates");
  o.active_import=700;
  CHECK((ms_save2(&ops,&o,777)&7u)==MS_OK,"periodic save of prov cal");
  st=load();
  CHECK((st&7u)==MS_OK && r.cal_valid && r.gain_q14==17000 &&
        r.phase_cal_urad==-391 && rc==777 && r.active_import==700,
        "provisioned cal survives periodic save + reboot");
  dlms_set_gain_q14(&r,18000);
  CHECK(!r.cal_valid,"gain setter clears cal_valid");
  CHECK((ms_save2(&ops,&r,777)&MS_F_CAL_REFUSED)==0,
        "save after setter: no cal claim to refuse");
  st=load();
  CHECK(!r.cal_valid && r.gain_q14==16384,
        "changed gain not persisted as calibrated");
  /* invalid / legacy / out-of-range cal claims */
  blank(); craft(0,0,1,800,0x5A,2); st=load();
  CHECK(!r.cal_valid && r.active_import==800 && r.gain_q14==16384
        && (st&MS_F_CAL_UNPROVEN),"invalid cal byte rejected, energy kept");
  blank(); craft(0,0,1,800,1,1); st=load();   /* CP003 v1 record */
  CHECK(!r.cal_valid && r.active_import==800 && (st&MS_F_CAL_UNPROVEN),
        "legacy v1 cal unproven, energy kept");
  blank(); craft(0,0,1,800,0xA5,2);
  nor[16+68]=0x00; nor[16+69]=0x04;           /* gain 1024, fix CRC */
  {uint16_t crc=pf_crc16(nor,88); nor[88]=crc; nor[89]=crc>>8;}
  st=load();
  CHECK(!r.cal_valid && r.active_import==800 && (st&MS_F_CAL_UNPROVEN),
        "claimed cal out of range rejected, energy kept");
  blank(); craft(0,0,1,800,0xA5,2); st=load();
  CHECK(r.cal_valid && r.gain_q14==17000 && rc==12345,
        "crafted provisioned record loads cal (CRC-only auth limit)");

  /* --- FW-02 distinct load outcomes */
  blank(); st=load();
  CHECK((st&7u)==MS_BLANK && r.active_import==0 && !r.cal_valid,
        "blank distinct");
  memset(nor,0x00,sizeof nor); st=load();
  CHECK((st&7u)==MS_NO_VALID && (st&MS_F_CORRUPT),"all-corrupt distinct");
  blank(); craft(0,0,5,100,0,2); nor[90]=0xFF; st=load();
  CHECK((st&7u)==MS_NO_VALID && (st&MS_F_TORN),"torn-only distinct");
  blank(); read_fail_from=0; read_fail_to=8192; st=load();
  read_fail_from=-1;
  CHECK((st&7u)==MS_NO_VALID && (st&MS_F_READERR),
        "transport-error distinct from blank");
  blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
  o.active_import=200; ms_save(&ops,&o,0);
  read_fail_from=96; read_fail_to=192; st=load(); read_fail_from=-1;
  CHECK((st&7u)==MS_ROLLBACK && (st&MS_F_READERR)
        && r.active_import==100,"read-fail newest: flagged rollback");
  read_fail_from=4096; read_fail_to=8192; st=load(); read_fail_from=-1;
  CHECK((st&7u)==MS_ROLLBACK && (st&MS_F_READERR)
        && r.active_import==200,
        "read-fail blank sector: newest kept, uncertainty flagged");
  nor[96+20]^=1; st=load();
  CHECK((st&7u)==MS_ROLLBACK && (st&MS_F_CORRUPT)
        && r.active_import==100,"corrupt newest: flagged rollback");

  /* --- save refusal under read error: flash bit-identical */
  blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
  uint32_t h0=flash_hash();
  read_fail_from=4096; read_fail_to=8192;
  st=ms_save2(&ops,&o,0); read_fail_from=-1;
  CHECK((st&7u)==MS_REFUSED && flash_hash()==h0,
        "save under read error writes/erases nothing");
  /* erase failure at rollover: refuse, newest preserved */
  blank(); dlms_init(&o);
  for(int i=1;i<=42;i++){o.active_import=i; ms_save(&ops,&o,0);}
  erase_fail=1; o.active_import=43; st=ms_save2(&ops,&o,0);
  erase_fail=0;
  CHECK((st&7u)==MS_REFUSED,"erase failure refused");
  st=load();
  CHECK(r.active_import==42,"erase failure: newest preserved");
  CHECK((ms_save2(&ops,&o,0)&7u)==MS_OK,"save recovers after erase ok");
  st=load(); CHECK(r.active_import==43,"rollover save is newest");
  /* partial erase (power cut mid-erase of old sector) */
  blank(); dlms_init(&o);
  for(int i=1;i<=84;i++){o.active_import=i; ms_save(&ops,&o,0);}
  erase_partial=1; o.active_import=85;
  st=ms_save2(&ops,&o,0); erase_partial=0;
  /* sector0 partially erased then record written at slot0;
   * residue garbage slots remain: load must flag corrupt */
  uint8_t st2=load();
  printf("  partial-erase save st=%02x load st=%02x energy=%lld\n",
         st,st2,(long long)r.active_import);
  CHECK(r.active_import==85 && (st2&MS_F_CORRUPT),
        "partial erase: newest loads, residue flagged");

  /* --- power cut at every program byte of a save */
  int cut_ok=1;
  for(long cut=0;cut<=97;cut++){
    blank(); dlms_init(&o); o.active_import=100; ms_save(&ops,&o,0);
    o.active_import=200; prog_budget=cut;
    uint8_t sst=ms_save2(&ops,&o,0); prog_budget=-1;
    uint8_t lst=load();
    if(cut<97){ /* 96 body + 1 commit */
      if(!((sst&7u)==MS_REFUSED && r.active_import==100 &&
           ((lst&7u)==MS_ROLLBACK || (lst&7u)==MS_OK)))
        {cut_ok=0; printf("  cut=%ld sst=%02x lst=%02x e=%lld\n",
                          cut,sst,lst,(long long)r.active_import);}
      /* cut=0: nothing programmed, clean old record is honest */
      if(cut>0 && (lst&7u)!=MS_ROLLBACK){cut_ok=0;
        printf("  cut=%ld lst=%02x not rollback\n",cut,lst);}
    } else {
      if(!((sst&7u)==MS_OK && r.active_import==200)) cut_ok=0;
    }
    /* recovery save after any cut must succeed, seq not reused */
    o.active_import=300;
    uint8_t rst=ms_save2(&ops,&o,0);
    if((rst&7u)!=MS_OK){cut_ok=0;
      printf("  cut=%ld recovery save st=%02x\n",cut,rst);}
    load(); if(r.active_import!=300){cut_ok=0;
      printf("  cut=%ld recovery load e=%lld\n",cut,
             (long long)r.active_import);}
  }
  CHECK(cut_ok,"power cut at every byte: flagged rollback or clean, "
               "recovery save always works");

  /* --- sequence wrap through real saves */
  blank(); craft(0,0,0xFFFFFFFEu,100,0,2);
  dlms_init(&o); o.active_import=200;
  CHECK((ms_save2(&ops,&o,0)&7u)==MS_OK,"save seq FFFFFFFF");
  o.active_import=300;
  CHECK((ms_save2(&ops,&o,0)&7u)==MS_OK,"save wraps seq to 1");
  st=load();
  CHECK((st&7u)==MS_OK && r.active_import==300,"wrap: newest wins");
  o.active_import=400; ms_save(&ops,&o,0); st=load();
  CHECK(r.active_import==400,"post-wrap monotonic");

  /* --- page-boundary records (96 B at offsets 192,480,...) */
  blank(); dlms_init(&o); int page_ok=1;
  for(int i=1;i<=42;i++){o.active_import=i*10;
    if((ms_save2(&ops,&o,0)&7u)!=MS_OK) page_ok=0;}
  st=load();
  CHECK(page_ok && r.active_import==420,
        "42 records incl page-crossing slots verify");
  /* sector transitions x3 with cal preserved */
  blank(); dlms_init(&o); o.gain_q14=17000;
  ms_provision_cal(&ops,&o,555,MS_PROVISION_MAGIC);
  int roll_ok=1;
  for(int i=1;i<=130;i++){o.active_import=i;
    if((ms_save2(&ops,&o,555)&7u)!=MS_OK) roll_ok=0;}
  st=load();
  CHECK(roll_ok && r.active_import==130 && r.cal_valid && rc==555,
        "130 saves, 3 sector transitions, cal preserved");

  if (errors) printf("CP004 STATE FAILURES: %d/%d\n",errors,checks);
  else printf("CP004 STATE ALL PASS (%d checks)\n",checks);
  return errors!=0;
}
