#include "values.h"
int main(){
 for(int b=0;b<3;b++){
  double f=F[b];
  // RX-8 LOW also judged against 6.765. Both signs at the representative offsets.
  for(double t:{.53,.75,1.,1.35,1.5275,1.705,6.765,f-.1,f-.03,f-.01,f,f+.01,f+.03,f+.1,2*f-2,2*f,2*f+2}){
   Ladder x(parts[b],t,.055);
   double lo=1e5,hi=-1e5;int m=0,h=0;
   for(int mask=0;mask<262144;mask++){
    double v=x.dbLoss(mask);
    if(v<lo)lo=v,m=mask;
    if(v>hi)hi=v,h=mask;
   }
   cout<<b<<" "<<t<<" nominal/min/max dB "<<loss(parts[b],t)<<" "<<lo<<" "<<hi<<" masks "<<m<<" "<<h<<endl;
  }
 }
}
