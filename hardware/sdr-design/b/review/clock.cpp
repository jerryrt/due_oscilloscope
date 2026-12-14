// Independent checks of the nonlinear LO mechanism. The bound in bound.cpp
// also covers collisions, LO feedthrough, output stage distortion and jitter.
#include "disks.h"
struct Clock {
 double d,tr,tf,span,temp,div,jitter;
};
using Spec=array<Z,31>;
Spec spectrum(Clock c,double f,int N,double pole=0) {
 // Two cycles in ns, edges centred on the half-supply crossings.
 double period=1000/f,dt=period/N;
 vector<double> x(2*N);
 for(int j=0;j<2*N;j++){
  double t=(j+.5)*dt;
  int m=t<period+c.jitter?0:1;
  double len=period+(m?-1:1)*c.jitter;
  if(m)t-=period+c.jitter;
  double off=fabs(t-len/2)-len*c.d/2;
  double edge=t<len/2?c.tr:c.tf;
  x[j]=edge?clamp(.5-off*.6/edge,0.,1.):double(off<0);
 }
 if(pole){
  // Buffered RC sections in the attempted LO shaper. Warm up first.
  double a=-expm1(-2*M_PI*pole*dt/1000);
  for(int stage=0;stage<2;stage++){
   double y=0;
   for(int m=0;m<6;m++)for(double &z:x){y+=a*(z-y);if(m==5)z=y;}
  }
 }
 double dc=accumulate(x.begin(),x.end(),0.)/x.size();
 Spec h{};
 for(int j=0;j<2*N;j++){
  double y=tanh((x[j]-dc)*c.span/c.div/(2*8.617333262e-5*(273.15+c.temp)))/(2*N);
  Z u=polar(1.,2*M_PI*(j+.5)/N),p=u;
  for(int n=1;n*f<=202;n++,p*=u)h[n]+=p*y;
 }
 return h;
}
double db(double x){return 20*log10(x);}
int main(){
 for(int N:{2048,4096}){
 // Even identical I and Q channels give a second harmonic. Upper sideband
 // ratio includes quadrature sum (sqrt(2)/2) and LOW insertion loss.
 for(double pole:{0.,8.})for(double div:{28.55,57.1}){
 auto h=spectrum({.45,1.5,1.5,3.375,25,div,0},F[0],N,pole);
 cout<<N<<" pole="<<pole<<" divide="<<div<<" LOW +30 kHz H2 dBc "
     <<db(abs(h[2]/h[1])/sqrt(2.))+loss(parts[1],6.795)-loss(parts[1],13.56)<<endl;
 }
 for(int b=0;b<3;b++){
 double f=F[b],fund=1e6,phase=0,high=0;
 double mx[31]={};
 Clock arg[31];
 for(double d:{.45,.5,.55})for(double tr:{0.,1.,1.5})for(double tf:{0.,1.,1.5})
 for(double span:{3.326-1.2,3.375,3.424})for(double T:{15.,25.,35.})
 for(double div:{1+909.091*.99/(33*1.01),28.55,1+909.091*1.01/(33*.99)})
 for(double jitter:{-.075,0.,.075}){
 Clock c{d,tr,tf,span,T,div,jitter};
 auto h=spectrum(c,f,N);
  high=max(high,abs(h[1]));fund=min(fund,abs(h[1]));phase=max(phase,abs(std::arg(-h[1])));
 for(int n=2;n*f<=202;n++)if(abs(h[n])>mx[n])mx[n]=abs(h[n]),arg[n]=c;
 }
 cout<<"LO "<<b<<" min/max "<<fund<<" "<<high<<endl;
 // Conservative separate extrema per arm, triangle inequality for each
 // translated line. ±1 ns skew stress, timing origin at pulse centre.
 double worst=-1e6,line=0,upper=-1e6,edge=0;int order=0,idx=0;
 for(int n=2;n*f<=202;n++)for(int k=-4;k<=4;k++)
 for(double u:{-.100,-.030,-.010,.010,.030,.100}){
 double g=u+.5*k,t=n*f+g;if(t>200||abs(g)>2)continue;
 // Add up to .025 cycle per arm for independent duty errors
 // referenced to a common rising edge. Use no baseband image rejection.
 double ratio=db(mx[n]/fund/cos(phase+M_PI*(f*.001+.05))*abs(u/g));
 double d=ratio+loss(parts[b],f+u)-loss(parts[b],t);
 double a=ratio+bound(b,f+u,0,true)-bound(b,t,0);
 if(a>upper)upper=a,idx=n,edge=t;
 if(d>worst)worst=d,order=n,line=t;
 }
 cout<<N<<" band "<<b<<" H"<<idx<<" "<<edge<<" MHz combined timing and component upper single-path dBc "<<upper<<endl;
 Clock c=arg[order];
 cout<<N<<" band "<<b<<" H"<<order<<" "<<line<<" MHz nominal network upper single-path dBc "<<worst
 <<" peak coefficient corner duty/tr/tf/span/T/div/jitter "<<c.d<<" "<<c.tr<<" "<<c.tf<<" "<<c.span<<" "<<c.temp<<" "<<c.div<<" "<<c.jitter<<endl;
 }
 }
}
