/* Option A energy-accuracy study, part 1 (5ba, 2026-12-20).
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
 * Build: gcc -O3 -o /tmp/oa run_option_a_energy.c -lm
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

typedef struct{ double amp,freq,phase,off; int harm; } Sig;
/* harmonic profile (proposed study profile, fraction of fundamental,
 * phase = h*phase0): V: 3/5/7/11/13th; I: larger, typical rectifier */
static const double HV[][2]={{3,.05},{5,.06},{7,.05},{11,.035},{13,.03}};
static const double HI[][2]={{3,.21},{5,.11},{7,.07},{11,.035},{13,.025}};
static void chan(double*out,Sig s,const double (*H)[2],int nh){
    double x1=0,x2=0,y=1,i1=0,i2=0,i3=0,d1=0,d2=0,d3=0,pp=1;
    double xh1=0,xh2=0,yh1=0,yh2=0;              /* droop IIR state */
    double hp_x=s.off,hp_y=0;                      /* HPF pre-init: no DC step transient */
    int oi=0;
    long ntot=(long)NOUT*128;
    double w=2*M_PI*s.freq/FS, cw=cos(w), sw=sin(w);
    double re=cos(s.phase), im=sin(s.phase);
    double hre[5],him[5],hcw[5],hsw[5];
    for(int k=0;k<nh;k++){double hw=w*H[k][0];hcw[k]=cos(hw);hsw[k]=sin(hw);
        hre[k]=cos(H[k][0]*s.phase);him[k]=sin(H[k][0]*s.phase);}
    for(long n=0;n<ntot;n++){
        double u=s.amp*im;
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
/* returns P (normalised), fills vrms/irms normalised */
static double measure(double *vr,double *ir){
    double p=0,v2=0,i2=0; int m=NOUT-DISC;
    for(int k=DISC;k<NOUT;k++){p+=vo[k]*io_[k];v2+=vo[k]*vo[k];i2+=io_[k]*io_[k];}
    *vr=sqrt(v2/m); *ir=sqrt(i2/m); return p/m;
}
static int cmp(const void*a,const void*b){
    double d=*(const double*)a-*(const double*)b;return(d>0)-(d<0);}

/* one operating point, M offset-MC trials; pid = ideal P normalised */
static double CAL=1.0;
static void point(const char*name,double vfac,double ifac,double pf,
                  int lead,double freq,int harm,int M,double iamp_ib){
    double phi=acos(pf)*(lead?1:-1);
    double va=0.5025*vfac, ia=iamp_ib*ifac;
    double pid=0.5*va*ia*pf;
    if(harm){ /* Vh phase 0, Ih phase h*phi -> cos(h*phi) per harmonic */
        pid=0.5*va*ia*pf;
        for(int k=0;k<5;k++) pid+=0.5*va*HV[k][1]*ia*HI[k][1]*cos(HV[k][0]*phi);
    }
    static double err[256]; double vr=0,ir=0;
    for(int t=0;t<M;t++){
        Sig sv={va,freq,0,1.23e-3/0.4*gauss(),harm};
        Sig si={ia,freq,phi,1.23e-3/0.4*gauss(),harm};
        chan(vo,sv,HV,5); chan(io_,si,HI,5);
        double p=measure(&vr,&ir);
        err[t]=(pid!=0)?100*(p*CAL/pid-1):p*CAL;
    }
    double mean=0,sd=0; for(int t=0;t<M;t++)mean+=err[t]; mean/=M;
    for(int t=0;t<M;t++)sd+=(err[t]-mean)*(err[t]-mean); sd=sqrt(sd/M);
    double a[256]; for(int t=0;t<M;t++)a[t]=fabs(err[t]);
    qsort(a,M,sizeof(double),cmp);
    if(pid!=0) printf("%-34s M=%3d Perr%% mean %+7.4f sd %.4f p95abs %.4f max %.4f\n",
                       name,M,mean,sd,a[(int)(0.95*M)-1],a[M-1]);
    else printf("%-34s M=%3d Pres(norm) mean %+.3e sd %.3e maxabs %.3e\n",
                name,M,mean,sd,a[M-1]);
}
int main(void){
    /* gain cal at nominal, zero offset, averaged 8 trials */
    { double s=0,vr,ir;
      for(int t=0;t<8;t++){
        Sig sv={0.5025,50,0,0,0}, si={0.13333,50,0,0,0};
        chan(vo,sv,HV,5); chan(io_,si,HI,5);
        s+=measure(&vr,&ir)/(0.5*0.5025*0.13333); }
      CAL=1.0/(s/8);
      printf("flat gain at nominal %.5f -> cal factor %.5f (uncal err %+.3f%%)\n",
             s/8,CAL,100*(s/8-1)); }
    printf("-- reference: 5av scaling both ch 201mV, PF0.8 --\n");
    point("ref 201mV/201mV PF0.8",1,1,0.8,0,50,0,48,0.5025);
    printf("-- current range, 230V PF1 (Ib amp 53mV, Imax 320mV) --\n");
    double ifs[]={0.002,0.004,0.01,0.05,0.1,0.5,1,2,6};
    for(int k=0;k<9;k++){ char b[64]; snprintf(b,64,"I=%.3g Ib PF1",ifs[k]);
        point(b,1,ifs[k],1.0,0,50,0,48,0.13333); }
    printf("-- power factor at Ib and 0.1Ib --\n");
    point("Ib PF0.8 lag",1,1,0.8,0,50,0,48,0.13333);
    point("Ib PF0.5 lag",1,1,0.5,0,50,0,48,0.13333);
    point("Ib PF0.5 lead",1,1,0.5,1,50,0,48,0.13333);
    point("Ib PF0.1 lag",1,1,0.1,0,50,0,48,0.13333);
    point("0.1Ib PF0.5 lag",1,0.1,0.5,0,50,0,48,0.13333);
    point("0.05Ib PF0.8 lag",1,0.05,0.8,0,50,0,48,0.13333);
    printf("-- voltage range at Ib PF1 --\n");
    point("0.8Un Ib PF1",0.8,1,1.0,0,50,0,48,0.13333);
    point("1.15Un Ib PF1",1.15,1,1.0,0,50,0,48,0.13333);
    point("0.8Un 0.05Ib PF1",0.8,0.05,1.0,0,50,0,48,0.13333);
    printf("-- frequency at Ib --\n");
    point("47.5Hz Ib PF1",1,1,1.0,0,47.5,0,48,0.13333);
    point("52.5Hz Ib PF1",1,1,1.0,0,52.5,0,48,0.13333);
    point("47.5Hz Ib PF0.5",1,1,0.5,0,47.5,0,48,0.13333);
    printf("-- harmonics (proposed profile) --\n");
    point("harm Ib PF1",1,1,1.0,0,50,1,48,0.13333);
    point("harm Ib PF0.8",1,1,0.8,0,50,1,48,0.13333);
    point("harm 0.1Ib PF1",1,0.1,1.0,0,50,1,48,0.13333);
    printf("-- no-load creep: V nominal, I=0 --\n");
    point("creep I=0",1,0,1.0,0,50,0,48,0.13333);
    printf("creep ref: P at 0.004Ib = %.3e norm; 0.001Ib = %.3e\n",
           0.5*0.5025*0.13333*0.004,0.5*0.5025*0.13333*0.001);
    return 0;
}
