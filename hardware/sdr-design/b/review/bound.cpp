#include "disks.h"
int main(){
 for(int step:{10,5})for(int b=0;b<3;b++){
  double best=1e6,at=0;
  int Fk=lround(F[b]*1000);
  for(int n=2;n*Fk-2000<=200000;n++){
   int end=min(200000,n*Fk+2000);
   double least=1e6;
   for(int k=n*Fk-2000;k<end;k+=step){
    double df=min(end-k,step)/2000., f=k/1000.+df;
    double v=bound(b,f,df);
    assert(isfinite(v));
    least=min(v,least);
    if(v<best)best=v,at=f;
   }
   cout<<step<<" kHz boxes "<<b<<" n="<<n<<" rejection_dB "<<least<<endl;
  }
  double peak=sqrt(100*.001*pow(10.,-.3));
  cout<<"worst "<<b<<" at "<<at<<" MHz "<<best<<" dB upper_dBc "<<20*log10(5.25/M_PI/peak)-best<<endl;
 }
}
