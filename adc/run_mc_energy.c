/* Energy-accuracy impact of OTA offset idle-tone floor (5av).
 * 50 Hz V/I, PF 0.8, amp 201 mV, sinc3 CIC R=128, 0.1 s window
 * after 128-output discard, M=512 offset draws per sigma.
 * P error vs ideal, with/without mean removal (metrology HPF proxy).
 * Build: gcc -O3 -o /tmp/mce run_mc_energy.c -lm
 */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <stdint.h>
static uint64_t rs=0x9e3779b9ULL;
static uint64_t xr(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return rs;}
static double uni(void){return (xr()>>11)*(1.0/9007199254740992.0);}
static double gauss(void){return sqrt(-2*log(uni()+1e-12))*cos(2*M_PI*uni());}
#define N 81920
#define NO (N/128-128)
static double out[NO];
static void chan(double amp,double phase,double off_mv){
    double x1=0,x2=0,y=1,i1=0,i2=0,i3=0,d1=0,d2=0,d3=0,pp=1;
    for(int n=0;n<N;n++){
        double p=uni()<.5?-1:1;
        double u=amp*sin(2*M_PI*50*n/819200.0+phase)+off_mv/400
                 +64.0/400000*gauss()+(3.0/400)*(p-pp); pp=p;
        double vd=-y;
        double x1n=x1*(1-7.1e-4)+.5*u+.5*vd;
        double x2n=x2*(1-5.3e-4)+.25*x1+.25*vd; x1=x1n;x2=x2n;
        y=x2>0?1:-1; i1+=y;i2+=i1;i3+=i2;
        if((n+1)%128==0){ double c1=i3-d1,c2=c1-d2,c3=c2-d3;
            d3=c2;d2=c1;d1=i3; if(n/128>=128) out[n/128-128]=c3/2097152; }
    }
}
static int cmp(const void*a,const void*b){
    double d=*(const double*)a-*(const double*)b;return(d>0)-(d<0);}
int main(void){
    double phi=acos(.8),pid=.5*.5025*.5025*.8;
    double sigs[]={0,2};
    static double vo[NO],err[512],errh[512];
    for(int s=0;s<2;s++){
        for(int t=0;t<128;t++){
            chan(.5025,0,sigs[s]*gauss());
            for(int k=0;k<NO;k++)vo[k]=out[k];
            chan(.5025,-phi,sigs[s]*gauss());
            double mv=0,mi=0; for(int k=0;k<NO;k++){mv+=vo[k];mi+=out[k];}
            mv/=NO;mi/=NO; double p=0,ph=0;
            for(int k=0;k<NO;k++){p+=vo[k]*out[k];ph+=(vo[k]-mv)*(out[k]-mi);}
            err[t]=100*(p/NO/pid-1); errh[t]=100*(ph/NO/pid-1);
        }
        for(int h=0;h<2;h++){ double*e=h?errh:err,mean=0,sd=0;
            for(int t=0;t<128;t++)mean+=e[t]; mean/=128;
            for(int t=0;t<128;t++)sd+=(e[t]-mean)*(e[t]-mean);
            double a[512]; for(int t=0;t<128;t++)a[t]=fabs(e[t]);
            qsort(a,128,sizeof(double),cmp);
            printf("off_sig %.1f mV hpf %d P err%% mean %+.4f sd %.4f "
                   "p95abs %.4f max %.4f\n",sigs[s],h,mean,sqrt(sd/128),
                   a[121],a[127]); }
    }
    return 0;
}
