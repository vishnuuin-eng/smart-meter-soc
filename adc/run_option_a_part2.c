/* Option A energy-accuracy study, part 2 (5bb, 2026-12-20).
 * Behavioural chain per channel: 2nd-order SC SD modulator
 * (a1=b1=0.5, a2=b2=0.25, OTA finite-gain leak, input offset,
 * kT/C noise 64uV rms/sample at 2pF, HP PRBS dither +-6mV pk)
 * -> sinc3 CIC R=128 -> droop_comp IIR (rtl coefficients)
 * -> metrology HPF alpha=4095/4096 @6.4kHz -> P/Vrms/Irms sums.
 * Normalised FS=1.0 = 400mV pk. V: 230V -> 0.5025 (201mV pk).
 * I scaling: Imax=6*Ib -> 0.80 FS pk, so Ib -> 0.1333 (53mV pk);
 * the 5av reference point (both channels 201mV) is also run.
 * OTA offset sigma 1.23mV (5aw transistor MC, tt).
 * Window: HPF pre-init to offset steady state, 0.5s discard + 1.0s measure.
 * Build: gcc -O3 -o /tmp/oa run_option_a_part2.c -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
#include <string.h>
static uint64_t rs=0x243f6a8885a308d3ULL;
static uint64_t xr(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return rs;}
static double uni(void){return (xr()>>11)*(1.0/9007199254740992.0);}
static double gauss(void){double u=uni();if(u<1e-12)u=1e-12;
    return sqrt(-2*log(u))*cos(2*M_PI*uni());}
static double fgauss(void){return (uni()+uni()+uni()+uni()-2)*1.7320508;}
#define FS 819200.0
#define NOUT 9600           /* 1.5 s at 6.4 kHz */
#define DISC 3200           /* discard 0.5 s; HPF pre-init to DC steady state */
static double vo[NOUT], io_[NOUT];

static double IDC=0;
typedef struct{ double amp,freq,phase,off; int harm; } Sig;
/* harmonic profile (proposed study profile, fraction of fundamental,
 * phase = h*phase0): V: 3/5/7/11/13th; I: larger, typical rectifier */
static const double HV[][2]={{3,.05},{5,.06},{7,.05},{11,.035},{13,.03}};
static const double HI[][2]={{3,.21},{5,.11},{7,.07},{11,.035},{13,.025}};
static void chan(double*out,Sig s,const double (*H)[2],int nh){
    double x1=0,x2=0,y=1,i1=0,i2=0,i3=0,d1=0,d2=0,d3=0,pp=1;
    double xh1=0,xh2=0,yh1=0,yh2=0;              /* droop IIR state */
    double hp_x=s.off+IDC,hp_y=0; /* DC steady state incl. DC-in-AC */                      /* HPF pre-init: no DC step transient */
    int oi=0;
    long ntot=(long)NOUT*128;
    double w=2*M_PI*s.freq/FS, cw=cos(w), sw=sin(w);
    double re=cos(s.phase), im=sin(s.phase);
    double hre[5],him[5],hcw[5],hsw[5];
    for(int k=0;k<nh;k++){double hw=w*H[k][0];hcw[k]=cos(hw);hsw[k]=sin(hw);
        hre[k]=cos(H[k][0]*s.phase);him[k]=sin(H[k][0]*s.phase);}
    for(long n=0;n<ntot;n++){
        double u=s.amp*im+IDC;
        if(s.harm) for(int k=0;k<nh;k++) u+=s.amp*H[k][1]*him[k];
        double nre=re*cw-im*sw; im=re*sw+im*cw; re=nre;
        if(s.harm) for(int k=0;k<nh;k++){
            double t2=hre[k]*hcw[k]-him[k]*hsw[k];
            him[k]=hre[k]*hsw[k]+him[k]*hcw[k]; hre[k]=t2; }
        if((n&0xFFFFF)==0xFFFFF){double m=1/sqrt(re*re+im*im);re*=m;im*=m;}
        double p=uni()<.5?-1:1;
        u+=s.off+ (64.0/400000)*fgauss() + (3.0/400)*(p-pp); pp=p;
        double vd=-y;
        double x1n=x1*(1-7.1e-4)+.5*u+.5*vd;
        double x2n=x2*(1-5.3e-4)+.25*x1+.25*vd; x1=x1n;x2=x2n;
        y=x2>0?1:-1; i1+=y;i2+=i1;i3+=i2;
        if((n+1)%128==0){
            double c1=i3-d1,c2=c1-d2,c3=c2-d3; d3=c2;d2=c1;d1=i3;
            double c=c3/2097152.0;
            double dc=(5993*c+3979*xh1-92*xh2-4491*yh1-1293*yh2)/4096.0;
            xh2=xh1;xh1=c;yh2=yh1;yh1=dc;
            double hy=dc-hp_x+hp_y*(4095.0/4096); hp_x=dc;hp_y=hy;
            out[oi++]=hy;
        }
    }
}

static double CAL=1.0;
typedef struct{double p,q,vr,ir;} Res;
static Res meas(void){Res r={0,0,0,0};int m=NOUT-DISC;
 for(int k=DISC;k<NOUT;k++){r.p+=vo[k]*io_[k];
  if(k>=DISC+32)r.q+=vo[k-32]*io_[k];
  r.vr+=vo[k]*vo[k];r.ir+=io_[k]*io_[k];}
 r.p/=m;r.q/=(m-32);r.vr=sqrt(r.vr/m);r.ir=sqrt(r.ir/m);return r;}
static int cmp(const void*a,const void*b){double d=*(const double*)a-*(const double*)b;return(d>0)-(d<0);}
static void stats(const char*n,double*e,int M){double mean=0,sd=0;
 for(int t=0;t<M;t++)mean+=e[t];mean/=M;
 for(int t=0;t<M;t++)sd+=(e[t]-mean)*(e[t]-mean);sd=sqrt(sd/M);
 double a[256];for(int t=0;t<M;t++)a[t]=fabs(e[t]);qsort(a,M,sizeof(double),cmp);
 printf("%-38s M=%3d mean %+8.4f sd %.4f p95abs %.4f max %.4f\n",n,M,mean,sd,a[(int)(.95*M)-1],a[M-1]);}
/* pf, freq, temp gain factor g (both ch), sensor phase deg added to I, idc frac of Ipk */
static void point(const char*name,double ifac,double pf,int lead,double freq,
                  double g,double phdeg,double idcfrac,int M){
 double phi=acos(pf)*(lead?1:-1), va=0.5025, ia=0.13333*ifac;
 double pid=.5*va*ia*pf, qid=.5*va*ia*sin(acos(pf))*(lead?-1:1);
 static double ep[256],eq[256],ev[256],ei[256],es[256];
 for(int t=0;t<M;t++){
  Sig sv={va*g,freq,0,1.23e-3/0.4*gauss(),0};
  Sig si={ia*g,freq,phi+phdeg*M_PI/180,1.23e-3/0.4*gauss(),0};
  IDC=0; chan(vo,sv,HV,5); IDC=idcfrac*ia; chan(io_,si,HI,5); IDC=0;
  Res r=meas(); double sc=sqrt(CAL);
  ep[t]=100*(r.p*CAL/pid-1);
  eq[t]=(fabs(qid)>1e-9)?100*(r.q*CAL/qid-1):100*r.q*CAL/(.5*va*ia);
  ev[t]=100*(r.vr*sc/(va/sqrt(2))-1); ei[t]=100*(r.ir*sc/(ia/sqrt(2))-1);
  es[t]=100*(r.vr*r.ir*CAL/(.5*va*ia)-1);}
 char buf[64];
 snprintf(buf,64,"%s P%%",name);stats(buf,ep,M);
 snprintf(buf,64,"%s Q%%",name);stats(buf,eq,M);
 snprintf(buf,64,"%s Vrms%%/Irms%%/S%%",name);
 /* combine vr/ir/s max-abs summary via stats on each, compact */
 stats(buf,ev,M); stats("   Irms%",ei,M); stats("   S%",es,M);}
int main(void){
 {double s=0;for(int t=0;t<8;t++){Sig sv={0.5025,50,0,0,0},si={0.13333,50,0,0,0};
   chan(vo,sv,HV,5);chan(io_,si,HI,5);s+=meas().p/(.5*0.5025*0.13333);}
  CAL=1.0/(s/8);printf("flat gain %.5f cal %.5f\n",s/8,CAL);}
 printf("-- Q/Vrms/Irms/S, Ib, PF sweep 50Hz --\n");
 point("Ib PF1",1,1,0,50,1,0,0,24);
 point("Ib PF0.8 lag",1,0.8,0,50,1,0,0,24);
 point("Ib PF0.5 lag",1,0.5,0,50,1,0,0,24);
 point("Ib PF0.5 lead",1,0.5,1,50,1,0,0,24);
 point("0.05Ib PF0.5",0.05,0.5,0,50,1,0,0,24);
 printf("-- Q frequency sensitivity (fixed 32-sample delay) --\n");
 point("Ib PF0.5 49Hz",1,0.5,0,49,1,0,0,16);
 point("Ib PF0.5 51Hz",1,0.5,0,51,1,0,0,16);
 point("Ib PF0.5 47.5Hz",1,0.5,0,47.5,1,0,0,16);
 point("Ib PF0.5 52.5Hz",1,0.5,0,52.5,1,0,0,16);
 printf("-- temperature: bandgap TC +-29ppm/K shared ref, cal 25C --\n");
 /* gain factor = 1/(1+29e-6*dT) worst-sign; dT=-35 (-10C), +35 (60C) */
 point("Ib PF1 -10C TC+",1,1,0,50,1.0/(1+29e-6*-35),0,0,16);
 point("Ib PF1 60C TC+",1,1,0,50,1.0/(1+29e-6*35),0,0,16);
 point("Ib PF0.5 60C TC-",1,0.5,0,50,1.0/(1-29e-6*35),0,0,16);
 printf("-- sensor phase error injected on I channel --\n");
 point("Ib PF0.5 +0.05deg",1,0.5,0,50,1,0.05,0,16);
 point("Ib PF0.5 +0.2deg",1,0.5,0,50,1,0.2,0,16);
 point("Ib PF0.1 +0.05deg",1,0.1,0,50,1,0.05,0,16);
 printf("-- DC in AC: DC offset in I (HPF must reject) --\n");
 point("Ib PF1 Idc=0.5Ipk",1,1,0,50,1,0,0.5,16);
 point("0.1Ib PF1 Idc=0.5Ipk",0.1,1,0,50,1,0,0.5,16);
 printf("-- long-window starting current: 0.004Ib, 10x1s means of P err --\n");
 {static double e[64];int M=32;
  for(int t=0;t<M;t++){double acc=0;
   for(int w=0;w<10;w++){Sig sv={0.5025,50,0,1.23e-3/0.4*gauss(),0};
    Sig si={0.13333*0.004,50,0,1.23e-3/0.4*gauss(),0};
    chan(vo,sv,HV,5);chan(io_,si,HI,5);
    acc+=100*(meas().p*CAL/(.5*0.5025*0.13333*0.004)-1);}
   e[t]=acc/10;}
  stats("0.004Ib PF1 10s-mean P%",e,M);}
 return 0;}
