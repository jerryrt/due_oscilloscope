#include "values.h"
int main(){
for(int b=0;b<3;b++){
 double lo=1e6,hi=-lo,flat=0;
 for(double r:{0.,1.1,1.2+.02*(F[b]+.1)})for(double rs:{45.,55.}){
 double bot=1e6,top=-bot;
 for(int sign:{-1,1}){
 Ladder ref(parts[b],F[b]+sign*.01,.055,r);
 vector<double> base(262144);
 for(int m=0;m<262144;m++)base[m]=ref.dbLoss(m,rs);
 for(double k:{1.,1.5,2.,3.5,5.,7.5,10.,12.5,15.,17.5,20.,22.5,25.,27.5,30.,32.5,35.,37.5,40.,42.5,45.,47.5,50.,52.5,55.,57.5,60.,62.5,65.,67.5,70.,72.5,75.,77.5,80.,82.5,85.,87.5,90.,92.5,95.,97.5,100.}){
 Ladder l(parts[b],F[b]+sign*k/1000,.055,r);
 double x=M_PI*k/500;
 double droop=-20*log10(sin(x)/x)+10*log10(1+pow(k/125,10));
 for(int m=0;m<262144;m++){
 double a=l.dbLoss(m,rs)+droop;
 bot=min(bot,a);top=max(top,a);flat=max(flat,abs(a-base[m]-.005716));
 }
 }}
 cout<<b<<" r "<<r<<" rs "<<rs<<" loss "<<bot<<" "<<top<<" flat "<<flat<<endl;
 lo=min(lo,bot);hi=max(hi,top);
 }
 cout<<"band "<<b<<" loss "<<lo<<" "<<hi<<" centre Vpk "<<sqrt(.4)*pow(10,(lo+hi)/40)<<endl;
}}
