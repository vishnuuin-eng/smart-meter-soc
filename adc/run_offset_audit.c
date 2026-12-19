/* 5ax analog-closure audit. See ADC_SNDR_MEASUREMENT_AUDIT.md.
 * Model identical to run_mc_measured.c (5aw): a1=b1=0.5 a2=b2=0.25,
 * fs=819.2kHz, coherent 225Hz (kbin9/32768, 25Hz bins), FFT 2nd half,
 * SNDR500 bins1..20 excl signal, HP dither 6mV, noise hypot(64,100)uV,
 * cap mismatch, gain 69+-3dB, comp sigma 0.72mV, hyst |N(0,10uV)|,
 * randomised ICs. Build: gcc -O3 -o /tmp/audit run_offset_audit.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
static uint64_t rs;
static uint64_t xr(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return rs;}
static double uni(void){return (xr()>>11)*(1.0/9007199254740992.0);}
static double gauss(void){double u1=uni()+1e-12,u2=uni();
  return sqrt(-2*log(u1))*cos(2*M_PI*u2);}
#define NFFT 32768
static void fft(double*re,double*im,int n){
  for(int i=1,j=0;i<n;i++){int bit=n>>1;for(;j&bit;bit>>=1)j^=bit;j^=bit;
    if(i<j){double t=re[i];re[i]=re[j];re[j]=t;t=im[i];im[i]=im[j];im[j]=t;}}
  for(int len=2;len<=n;len<<=1){double ang=-2*M_PI/len,wr=cos(ang),wi=sin(ang);
    for(int i=0;i<n;i+=len){double cwr=1,cwi=0;
      for(int k=0;k<len/2;k++){int a=i+k,b=i+k+len/2;
        double vr=re[b]*cwr-im[b]*cwi,vi=re[b]*cwi+im[b]*cwr;
        re[b]=re[a]-vr;im[b]=im[a]-vi;re[a]+=vr;im[a]+=vi;
        double t=cwr*wr-cwi*wi;cwi=cwr*wi+cwi*wr;cwr=t;}}}}
static int cmpd(const void*a,const void*b){double d=*(double*)a-*(double*)b;return (d>0)-(d<0);}
/* mode: 0 as-built(offset draw sigma1.23mV or fixed),1 chop fs/2,2 chop fs/64,
   3 autozero,4 trim,5 pair x4,6 feedforward c=0.75 a2=0.5 */
static double trial(int mode,double fixed_off_mv,int use_fixed,double amp_mv,
                    double *dc_err_mv){
  double cs1=2*(1+.0015*gauss()),cd1=2*(1+.0015*gauss()),cf1=4*(1+.0011*gauss()),
         cs2=.5*(1+.003*gauss()),cd2=.5*(1+.003*gauss()),cf2=2*(1+.0015*gauss());
  double a1=cs1/cf1,b1=cd1/cf1,a2=cs2/cf2,b2=cd2/cf2;
  if(mode==6){a2=0.5;b2=0.25;}
  double gain=pow(10,(69+3*gauss())/20);
  double leak1=(1+(cs1+cd1)/cf1)/gain,leak2=(1+(cs2+cd2)/cf2)/gain;
  double off_mv = use_fixed?fixed_off_mv:1.23*gauss();
  if(mode==3)off_mv=0.05*gauss();
  if(mode==4)off_mv=(uni()-.5)*0.2;
  if(mode==5)off_mv=0.615*gauss();
  double comp_off=0.72*gauss()/400, hyst=fabs(0.01*gauss())/400;
  double noise_uv=hypot(64,100)*(mode==3?sqrt(2.0):1.0);
  double x1=(uni()-.5)*.5,x2=(uni()-.5)*.25,y=1,p_prev=uni()<.5?-1:1;
  int N=65536,nb=N/2,kbin=9;
  static double re[NFFT],im[NFFT];
  double sum=0;
  for(int n=0;n<N;n++){
    double sgn=1;
    if(mode==1)sgn=(n&1)?-1:1;
    if(mode==2)sgn=((n/64)&1)?-1:1;
    double u=(amp_mv/400)*sin(2*M_PI*(2.0*kbin)*n/N)
             +noise_uv/400000*gauss()+sgn*off_mv/400;
    double p=uni()<.5?-1:1; u+=(6.0/2/400)*(p-p_prev);p_prev=p;
    double vd=-y;
    double x1n=x1*(1-leak1)+a1*u+b1*vd;
    double x2n=x2*(1-leak2)+a2*x1+b2*vd;
    x1=x1n;x2=x2n;
    double q=x2+(mode==6?0.75*x1:0);
    y=(q+comp_off-hyst*y>0)?1:-1;
    if(n>=nb){re[n-nb]=y;im[n-nb]=0;sum+=y;}
  }
  if(dc_err_mv)*dc_err_mv=sum/nb*400; /* mean output mV (DC+offset) */
  fft(re,im,nb);
  double sig=re[kbin]*re[kbin]+im[kbin]*im[kbin],nz=0;
  for(int k=1;k<=20;k++)nz+=re[k]*re[k]+im[k]*im[k];
  return 10*log10(sig/(nz-sig));
}
static void stats(const char*label,int mode,double fixed,int use_fixed,int M){
  double *v=malloc(M*8),dc=0,dcs=0;
  rs=0x5aULL^0x1234567ULL^(uint64_t)(mode*7919)^(uint64_t)((fixed+10)*1000);
  for(int t=0;t<M;t++){double d;v[t]=trial(mode,fixed,use_fixed,201,&d);dc+=d;dcs+=d*d;}
  qsort(v,M,8,cmpd);int lock=0,spec=0;
  for(int t=0;t<M;t++){if(v[t]<75)lock++;if(v[t]>=85)spec++;}
  printf("%-28s M=%d lock %5.1f%% spec>=85 %5.1f%% med %5.1f p5 %5.1f p95 %5.1f meanDC %+.3f mV sd %.3f\n",
    label,M,100.0*lock/M,100.0*spec/M,v[M/2],v[M/20],v[M-M/20],dc/M,sqrt(dcs/M-(dc/M)*(dc/M)));
  free(v);
}
int main(void){
  /* A: FFT validation, synthetic sine+white noise, known SNDR in 500Hz.
     Sine amp 0.5 FS, noise sigma s per sample: in-band noise power =
     s^2 * (20 bins /16384 pos bins) approx; signal power A^2/2. */
  printf("== A FFT validation (synthetic, coherent 225Hz, rect window) ==\n");
  for(int ci=0;ci<3;ci++){
    double s=(ci==0?0.001:ci==1?0.01:0.1);
    rs=42+ci;static double re[NFFT],im[NFFT];
    for(int n=0;n<NFFT;n++){re[n]=0.5*sin(2*M_PI*9*n/NFFT)+s*gauss();im[n]=0;}
    fft(re,im,NFFT);
    double sig=re[9]*re[9]+im[9]*im[9],nz=0;
    for(int k=1;k<=20;k++)nz+=re[k]*re[k]+im[k]*im[k];
    double meas=10*log10(sig/(nz-sig));
    double expect=10*log10((0.125)/(s*s*20.0/16384));
    printf("noise sigma %.3f meas SNDR500 %.2f dB expect %.2f dB err %+.2f\n",s,meas,expect,meas-expect);
  }
  /* off-bin leakage check: tone at bin 9.5, no noise */
  {static double re[NFFT],im[NFFT];
   for(int n=0;n<NFFT;n++){re[n]=0.5*sin(2*M_PI*9.5*n/NFFT);im[n]=0;}
   fft(re,im,NFFT);double sig=re[9]*re[9]+im[9]*im[9],nz=0;
   for(int k=1;k<=20;k++)nz+=re[k]*re[k]+im[k]*im[k];
   printf("off-bin (9.5) pure sine, rect: apparent SNDR500 %.1f dB (leakage artefact, coherent tone required)\n",
     10*log10(sig/(nz-sig)));}
  printf("== B deterministic OTA offset sweep, amp201mV, M=256 ==\n");
  double offs[]={0,0.02,-0.02,0.05,-0.05,0.1,-0.1,0.25,-0.25,0.5,-0.5,1,-1,2,-2,5,-5};
  for(unsigned i=0;i<sizeof(offs)/8;i++){char b[64];snprintf(b,64,"offset %+.2f mV",offs[i]);
    stats(b,0,offs[i],1,256);}
  printf("== C corrective architectures, amp201mV, M=512 ==\n");
  stats("as-built sigma1.23mV",0,0,0,512);
  stats("chop fs/2",1,0,0,512);
  stats("chop fs/64 (6.4kHz)",2,0,0,512);
  stats("auto-zero resid50uV",3,0,0,512);
  stats("factory trim +-100uV",4,0,0,512);
  stats("input pair x4 sigma/2",5,0,0,512);
  stats("feedforward c=0.75",6,0,0,512);
  printf("== D DC accuracy: density mean vs DC input (no sine), M=64 ==\n");
  double dcs[]={0,10,-10,100,-100,200,-200};
  double doffs[]={0,1,-1,2};
  for(unsigned j=0;j<4;j++)for(unsigned i=0;i<7;i++){
    rs=0xDC00+j*100+i;double mean=0;
    for(int t=0;t<64;t++){double d;
      /* reuse trial with amp=dc as sine amp is wrong; do inline below */
      (void)d;break;}
    /* inline DC trial */
    double tot=0;
    for(int t=0;t<64;t++){
      double a1=.5,b1=.5,a2=.25,b2=.25,leak1=7.1e-4,leak2=5.3e-4;
      double x1=0,x2=0,y=1,sum=0;int N=65536;
      for(int n=0;n<N;n++){
        double u=(dcs[i]+doffs[j])/400+hypot(64,100)/400000*gauss();
        double vd=-y;double x1n=x1*(1-leak1)+a1*u+b1*vd;
        double x2n=x2*(1-leak2)+a2*x1+b2*vd;x1=x1n;x2=x2n;
        y=(x2>0)?1:-1;if(n>=N/2)sum+=y;}
      tot+=sum/(N/2)*400;}
    mean=tot/64;
    printf("DCin %+6.0f mV offset %+0.0f mV -> mean out %+8.3f mV err %+7.3f mV\n",
      dcs[i],doffs[j],mean,mean-dcs[i]);
  }
  return 0;
}
