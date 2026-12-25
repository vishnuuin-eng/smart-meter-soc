/* Host-only benchmark via OpenSSL EVP (established lib). No new crypto. */
#include <openssl/evp.h>
#include <openssl/ec.h>
#include <openssl/ecdsa.h>
#include <openssl/bn.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <sys/resource.h>
static double now_s(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
static int unhex(const char*s,unsigned char*o){int n=strlen(s)/2;for(int i=0;i<n;i++)sscanf(s+2*i,"%2hhx",&o[i]);return n;}
int main(void){
 printf("OpenSSL: %s\n",OpenSSL_version(OPENSSL_VERSION));
 /* RFC8032 TEST 1: empty msg */
 unsigned char pk[32],sig[64];
 unhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",pk);
 unhex("e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",sig);
 EVP_PKEY *ed=EVP_PKEY_new_raw_public_key(EVP_PKEY_ED25519,NULL,pk,32);
 if(!ed){printf("FAIL ed key\n");return 1;}
 /* manifest-like message: 32B digest */
 unsigned char msg[32]; for(int i=0;i<32;i++)msg[i]=i;
 /* sign msg with RFC8032 seed? seed not in vector set used; use generated key for bench, KAT for correctness */
 EVP_PKEY_CTX *kctx=EVP_PKEY_CTX_new_id(EVP_PKEY_ED25519,NULL);
 EVP_PKEY *edkey=NULL; EVP_PKEY_keygen_init(kctx); EVP_PKEY_keygen(kctx,&edkey);
 unsigned char edsig[64]; size_t edsiglen=64;
 EVP_MD_CTX *m=EVP_MD_CTX_new();
 EVP_DigestSignInit(m,NULL,NULL,NULL,edkey);
 EVP_DigestSign(m,edsig,&edsiglen,msg,32);
 int kat_ok=-1,tamper_ok=-1;
 {EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,NULL,NULL,ed);
  kat_ok=EVP_DigestVerify(v,sig,64,(unsigned char*)"",0);EVP_MD_CTX_free(v);}
 {unsigned char bad[64];memcpy(bad,edsig,64);bad[0]^=1;
  EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,NULL,NULL,edkey);
  tamper_ok=EVP_DigestVerify(v,bad,64,msg,32);EVP_MD_CTX_free(v);}
 printf("Ed25519 RFC8032 TEST1 verify=%d (want 1) tamper=%d (want 0)\n",kat_ok,tamper_ok);
 /* ECDSA P-256: generated key, SHA-256, DER sig (self-consistency, not KAT) */
 EVP_PKEY_CTX *ectx=EVP_PKEY_CTX_new_id(EVP_PKEY_EC,NULL);
 EVP_PKEY *eckey=NULL; EVP_PKEY_keygen_init(ectx);
 EVP_PKEY_CTX_set_ec_paramgen_curve_nid(ectx,NID_X9_62_prime256v1);
 EVP_PKEY_keygen(ectx,&eckey);
 unsigned char ecsig[128]; size_t ecsiglen=sizeof ecsig;
 EVP_MD_CTX *em=EVP_MD_CTX_new();
 EVP_DigestSignInit(em,NULL,EVP_sha256(),NULL,eckey);
 EVP_DigestSignUpdate(em,msg,32); EVP_DigestSignFinal(em,ecsig,&ecsiglen);
 int ec_ok=-1,ec_tamper=-1;
 {EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,EVP_sha256(),NULL,eckey);
  EVP_DigestVerifyUpdate(v,msg,32);ec_ok=EVP_DigestVerifyFinal(v,ecsig,ecsiglen);EVP_MD_CTX_free(v);}
 {unsigned char bad[128];memcpy(bad,ecsig,ecsiglen);bad[ecsiglen-1]^=1;
  EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,EVP_sha256(),NULL,eckey);
  EVP_DigestVerifyUpdate(v,msg,32);ec_tamper=EVP_DigestVerifyFinal(v,bad,ecsiglen);EVP_MD_CTX_free(v);}
 printf("ECDSA P-256 selftest verify=%d (want 1) tamper=%d (want <=0) DER siglen=%zu\n",ec_ok,ec_tamper,ecsiglen);
 const int N=2000; volatile int acc=0; double t0,t1;
 t0=now_s(); for(int i=0;i<N;i++){EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,NULL,NULL,edkey);acc+=EVP_DigestVerify(v,edsig,64,msg,32);EVP_MD_CTX_free(v);} t1=now_s();
 printf("Ed25519 verify host: %.1f us/op N=%d acc=%d (incl EVP ctx alloc)\n",(t1-t0)/N*1e6,N,acc);
 acc=0; t0=now_s(); for(int i=0;i<N;i++){EVP_MD_CTX *v=EVP_MD_CTX_new();EVP_DigestVerifyInit(v,NULL,EVP_sha256(),NULL,eckey);EVP_DigestVerifyUpdate(v,msg,32);acc+=EVP_DigestVerifyFinal(v,ecsig,ecsiglen);EVP_MD_CTX_free(v);} t1=now_s();
 printf("ECDSA P-256 verify host: %.1f us/op N=%d acc=%d (incl EVP ctx alloc)\n",(t1-t0)/N*1e6,N,acc);
 struct rusage ru; getrusage(RUSAGE_SELF,&ru);
 printf("host maxrss=%ld KB (process, NOT target RAM/stack)\n",ru.ru_maxrss);
 return (kat_ok==1&&tamper_ok==0&&ec_ok==1&&ec_tamper<=0)?0:2;
}
