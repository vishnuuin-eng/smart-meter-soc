/* Behavioural SNDR500 with MEASURED transistor-MC sigmas (5aw).
 * Based on run_monte_carlo.c (5av). argv: ota_sigma_mv comp_sigma_mv
 * [ota_noise_uv]. Configs: measured sigmas, 5av assumed (2/5 mV),
 * zero offset control. All other non-idealities as 5av as-built.
 *
 * Original header: C core: python loop was too slow beside
 * the concurrent DRT run; same model as run_monte_carlo.py docstring.
 *
 * Loop (as run_sndr.py/run_dither.py): a1=b1=0.5, a2=b2=0.25 nominal,
 * fs=819.2kHz, coherent tone, FFT on second half, SNDR in 500Hz
 * (spec band) and 2.5kHz. Per trial: cap mismatch (0.15%@2pF,
 * 0.30%@0.5pF, 0.11%@4pF), OTA gain 69+-3dB -> leak, OTA offset
 * sigma 2mV, comparator offset sigma 5mV, hysteresis |N(0,sigma_h)|
 * or fixed, input noise hypot(kT/C 64uV, OTA noise) per sample,
 * HP-shaped PRBS dither (iid bits stand in for the 65535 LFSR),
 * randomised initial conditions unless ic0.
 *
 * Build: gcc -O3 -o /tmp/mc run_monte_carlo.c -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

static uint64_t rs;
static uint64_t xr(void){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return rs; }
static double uni(void){ return (xr()>>11)*(1.0/9007199254740992.0); }
static double gauss(void){ double u1=uni()+1e-12,u2=uni();
    return sqrt(-2*log(u1))*cos(2*M_PI*u2); }

#define NFFT 32768
static void fft(double *re,double *im,int n){
    for(int i=1,j=0;i<n;i++){ int bit=n>>1;
        for(;j&bit;bit>>=1) j^=bit; j^=bit;
        if(i<j){ double t=re[i];re[i]=re[j];re[j]=t;
                 t=im[i];im[i]=im[j];im[j]=t; } }
    for(int len=2;len<=n;len<<=1){ double ang=-2*M_PI/len;
        double wr=cos(ang),wi=sin(ang);
        for(int i=0;i<n;i+=len){ double cwr=1,cwi=0;
            for(int k=0;k<len/2;k++){ int a=i+k,b=i+k+len/2;
                double vr=re[b]*cwr-im[b]*cwi, vi=re[b]*cwi+im[b]*cwr;
                re[b]=re[a]-vr; im[b]=im[a]-vi; re[a]+=vr; im[a]+=vi;
                double t=cwr*wr-cwi*wi; cwi=cwr*wi+cwi*wr; cwr=t; } } }
}

static double OTA_SIG=2.0, COMP_SIG=5.0;
typedef struct{ const char*label; double dither_mv,ota_uv,sig_h,h_fixed;
                int ic0,exact; int mask; double qdither_mv; } Cfg;
/* mask bits: 1 cap mismatch, 2 gain spread, 4 offsets, 8 hysteresis */

static int cmp(const void*a,const void*b){
    double d=*(const double*)a-*(const double*)b; return (d>0)-(d<0); }

static void run(const Cfg*c,double amp_mv,int M,int N,int kbin){
    rs=0x1234567ULL ^ (uint64_t)(amp_mv*1000);
    double *s500=malloc(M*sizeof(double)),*s2500=malloc(M*sizeof(double));
    double *re=malloc(NFFT*sizeof(double)),*im=malloc(NFFT*sizeof(double));
    double noise_uv=hypot(64.0,c->ota_uv);
    for(int t=0;t<M;t++){
        double cs1=2*(1+.0015*gauss()),cd1=2*(1+.0015*gauss()),
               cf1=4*(1+.0011*gauss()),cs2=.5*(1+.003*gauss()),
               cd2=.5*(1+.003*gauss()),cf2=2*(1+.0015*gauss());
        double a1=cs1/cf1,b1=cd1/cf1,a2=cs2/cf2,b2=cd2/cf2;
        double gain=pow(10,(69+3*gauss())/20);
        double leak1=(1+(cs1+cd1)/cf1)/gain, leak2=(1+(cs2+cd2)/cf2)/gain;
        double ota_off=OTA_SIG*gauss()/400, comp_off=COMP_SIG*gauss()/400;
        double hyst=(c->h_fixed>=0?c->h_fixed:fabs(c->sig_h*gauss()))/400;
        if(c->exact){ a1=b1=.5;a2=b2=.25;leak1=7.1e-4;leak2=5.3e-4;
                      ota_off=comp_off=hyst=0; }
        else{
          if(!(c->mask&1)){ a1=b1=.5;a2=b2=.25; }
          if(!(c->mask&2)){ double g=pow(10,69.0/20);
              leak1=(1+(cs1+cd1)/cf1)/g; leak2=(1+(cs2+cd2)/cf2)/g; }
          if(!(c->mask&4)){ ota_off=comp_off=0; }
          if(c->mask&16){ comp_off=0; }
          if(c->mask&32){ ota_off=0; }
          if(c->mask&64){ ota_off*=c->sig_h; comp_off*=c->sig_h; }
          if(!(c->mask&8) && c->h_fixed<0){ hyst=0; }
        }
        double x1=c->ic0?0:(uni()-.5)*.5, x2=c->ic0?0:(uni()-.5)*.25;
        double y=1,p_prev=uni()<.5?-1:1;
        int nb=N/2;
        for(int n=0;n<N;n++){
            double u=(amp_mv/400)*sin(2*M_PI*(2.0*kbin)*n/N)
                     +noise_uv/400000*gauss()+ota_off;
            if(c->dither_mv>0){ double p=uni()<.5?-1:1;
                u+=(c->dither_mv/2/400)*(p-p_prev); p_prev=p; }
            double vd=-y;
            double x1n=x1*(1-leak1)+a1*u+b1*vd;
            double x2n=x2*(1-leak2)+a2*x1+b2*vd;
            x1=x1n;x2=x2n;
            double qd=c->qdither_mv>0?(c->qdither_mv/400)*(uni()<.5?-1:1):0;
            y=(x2+comp_off-hyst*y+qd>0)?1:-1;
            if(n>=nb){ re[n-nb]=y; im[n-nb]=0; }
        }
        fft(re,im,nb);
        double sig=re[kbin]*re[kbin]+im[kbin]*im[kbin];
        for(int b=0;b<2;b++){ double bw=b?2500:500;
            int bb=(int)lround(bw/(819200.0/nb)); double nz=0;
            for(int k=1;k<=bb;k++) nz+=re[k]*re[k]+im[k]*im[k];
            (b?s2500:s500)[t]=10*log10(sig/(nz-sig)); }
    }
    double *sorted=malloc(M*sizeof(double));
    memcpy(sorted,s500,M*sizeof(double)); qsort(sorted,M,sizeof(double),cmp);
    int lock=0,spec=0; for(int t=0;t<M;t++){
        if(s500[t]<75)lock++; if(s500[t]>=85)spec++; }
    memcpy(re,s2500,M*sizeof(double)); qsort(re,M,sizeof(double),cmp);
    printf("  amp %5.0f mV lock %5.1f%% spec>=85 %5.1f%% SNDR500 med %5.1f "
           "p5 %5.1f min %5.1f  SNDR2500 med %5.1f\n",amp_mv,
           100.0*lock/M,100.0*spec/M,sorted[M/2],sorted[M/20],sorted[0],
           re[M/2]);
    fflush(stdout);
    free(s500);free(s2500);free(re);free(im);free(sorted);
}

int main(int argc,char**argv){
    const int M=512,N=65536,kbin=9;
    double ota_uv = argc>3?atof(argv[3]):100;
    printf("Behavioural SNDR MC M=%d N=%d tone 225Hz, OTA noise %.0f uV/sample\n",M,N,ota_uv);
    struct{const char*label;double ota,comp;} sets[]={
      {"measured 5aw sigmas", argc>1?atof(argv[1]):1.23, argc>2?atof(argv[2]):5.0},
      {"5av assumed sigmas", 2.0, 5.0},
      {"zero offset control", 0.0, 0.0},
    };
    for(unsigned i=0;i<3;i++){
        OTA_SIG=sets[i].ota; COMP_SIG=sets[i].comp;
        printf("%s: OTA sigma %.2f mV comp sigma %.2f mV\n",sets[i].label,OTA_SIG,COMP_SIG);
        Cfg c={"as-built",6,ota_uv,0.01,-1,0,0,15,0};
        run(&c,201,M,N,kbin);
        run(&c,99,M,N,kbin);
    }
    return 0;
}
