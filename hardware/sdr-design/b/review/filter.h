#pragma once
#include <array>
#include <algorithm>
#include <cassert>
#include <cmath>
#include <complex>
#include <iostream>
#include <numeric>
#include <vector>
using namespace std;
using Z=complex<double>;
using A=array<double,18>;
double F[]={6.765,13.56,29.7};
// Capacitance networks built from two purchased values. Both ordinary
// complex numbers and disks support +, inv and multiplication by a disk.
template<class T> T network(double c,T u,T q){
 if(c<20)return (q.inv()+u.inv()+u.inv()).inv();
 if(c==83)return u*T{.5,0}+q;
 if(c==50)return u*T{.5,0};
 if(c==116.5)return u+q*T{.5,0};
 return u*T{floor(c/100),0}+q*T{fmod(c,100.)/33,0};
}
struct Point{
 Z z;
 Point inv()const{return {1./z};}
 Point operator+(Point a)const{return {z+a.z};}
 Point operator*(Point a)const{return {z*a.z};}
 Point(double x,double y):z(x,y){}
 Point(Z x):z(x){}
};
// Start at SMA with 1 V, walk toward the matched driver. The first five
// elements are common. The low-pass begins and ends with a shunt.
struct Ladder{
 Z p[2][18],jumper,stray;
 Ladder(A a,double f,double tol=0,double r=1.1){
  Z w(0,2*M_PI*f*1e6);
  jumper=.05+w*2.5e-9;stray=w*1.e-12;
  for(int t=0;t<2;t++){
   double scale=1+(t?tol:-tol);
   auto unit=[&](double c){return Point{1./(.05+w*.6e-9+1./(w*(c*scale*1e-12)))};};
   for(int k=0;k<18;k++){
    if(k==1||k==3||(k>=6&&k<=12&&k%2==0))
      p[t][k]=(1./(r+w*(220e-9*scale))+w*.16e-12)/a[k];
    else p[t][k]=network(a[k],unit(100),unit(33)).z;
   }
  }
 }
 double dbLoss(int mask=0,double rs=50)const{
  auto g=[&](int k){return p[(mask>>k)&1][k];};
  Z v=1,i=.02;
  for(int k=0;k<5;k++)if(k%2)i+=v*g(k);else v+=i/g(k);
  v+=i*jumper;
  for(int k=5;k<=13;k++)
    if(k%2)i+=v*(g(k)+stray);else v+=i/(g(k)+g(14+(k-6)/2));
  return 20*log10(abs(v+i*(rs+jumper))/2);
 }
};
double loss(A a,double f){return Ladder(a,f).dbLoss();}
