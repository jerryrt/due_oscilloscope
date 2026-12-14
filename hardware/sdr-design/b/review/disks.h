#include "values.h"
// Complex disks. Radii add for sums, products use triangle inequality.
struct D {
 Z z;
 double r;
 D operator+(D a)const{return {z+a.z,r+a.r};}
 D operator*(D a)const{return {z*a.z,r*abs(a.z)+a.r*(abs(z)+r)};}
 D inv()const{double t=norm(z)-r*r; assert(t>0);return {conj(z)/t,r/t};}
 double lo()const{return max(0.,abs(z)-r);}
 double hi()const{return abs(z)+r;}
};
D one{1,0};
double bound(int b,double f,double df,bool pass=false) {
 auto a=parts[b];
 double w=f*2*M_PI*1e6;
 auto cap=[&](int k){
 auto unit=[&](double c){
 double x=1e12/(w*c);
 double xl=x/(1.055*(1+df/f)),xh=x/(.945*(1-df/f));
 return D{{.05,w*.6e-9-(xl+xh)*.5},hypot(.05,(xh-xl)*.5+w*.41e-9)}.inv();};
 return network(a[k],unit(100),unit(33));
 };
 auto coil=[&](int k){
 double x=w*220e-9;
 double r=1.2+2*(f+df)/100;
 return (D{{r/2,x},hypot(r/2,x*(.055+1.055*df/f))}.inv()+D{{0,w*.08e-12},w*.081e-12})*D{1/a[k],0};
 };
 D v=one,i{.02,0};
 for(int k=0;k<5;k++)if(k%2)i=i+v*coil(k);else v=v+i*cap(k).inv();
 // Selected jumper each end, 0..5 nH and 0..0.1 ohm
 D jumper{{.05,w*2.5e-9},hypot(.05,w*2.51e-9)};
 v=v+i*jumper;
 // Preserve correlations in the pass band. Column 0 is the central
 // trajectory. Add a column at every component for the local error,
 // bounded by the disk radius times the full incoming magnitude.
 // Propagate each old column through the central network exactly.
 if(pass){
  using State=array<Z,17>;
  State V{1.},I{.02};
  int j=1;
  auto mag=[](const State& x){double m=0;for(auto u:x)m+=abs(u);return m;};
  auto add=[&](State& x,const State& y,D e){
   for(int l=0;l<j;l++)x[l]+=e.z*y[l];
   x.at(j++)=e.r*mag(y);
  };
  for(int k=0;k<5;k++)if(k%2)add(I,V,coil(k));else add(V,I,cap(k).inv());
  add(V,I,jumper);
  for(int k=5;k<=13;k++){
   if(k%2)add(I,V,cap(k)+D{{0,w*1e-12},w*1.01e-12});
   else add(V,I,(coil(k)+cap(14+(k-6)/2)).inv());
  }
  add(V,I,D{50,5}+jumper);
  return 20*log10(mag(V)/2);
 }
 assert(v.lo()>0);
 double gain=v.lo()/2; D y=i*v.inv();
 for(int k=5;k<=13;k++){
 if(k%2)y=y+cap(k)+D{{0,w*1e-12},w*1.01e-12};
 else{
 D t=coil(k)+cap(14+(k-6)/2);
 assert((t+y).lo()>0); gain*=(t+y).lo()/t.hi(); D s=t+y,tc{t.z,0},yc{y.z,0},neg{-1,0};
 // Image of disk in t with y fixed, then bound change in y.
 D h=yc+neg*yc*yc*(t+yc).inv();
 h.r+=y.r*pow(t.hi(),2)/s.lo()/(t+yc).lo();
 D j=tc+neg*tc*tc*(y+tc).inv();
 j.r+=t.r*pow(y.hi(),2)/s.lo()/(y+tc).lo();
 y=h.r<j.r?h:j;
 }
 }
 return 20*log10(gain*max(1.,(one+y*(D{50,5}+jumper)).lo()));
}
