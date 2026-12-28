// Experimental atlas sampler; not a modification of Studio renderer.
#include <cmath>
#include <algorithm>
#include <cstdint>
extern "C" void atlas(int W,int H,const float *uv,const float *p,const float *n,const uint32_t *f,int F,float *out,uint8_t *valid){
 for(int k=0;k<F;k++){
  unsigned a=f[3*k],b=f[3*k+1],c=f[3*k+2];
  float x=uv[2*a]*W-.5f,y=uv[2*a+1]*H-.5f;
  float u=uv[2*b]*W-.5f-x,v=uv[2*b+1]*H-.5f-y,s=uv[2*c]*W-.5f-x,t=uv[2*c+1]*H-.5f-y;
  float det=u*t-v*s;if(std::abs(det)<1e-9f)continue;
  int l=std::max(0,(int)std::ceil(x+std::min({0.f,u,s}))),r=std::min(W-1,(int)std::floor(x+std::max({0.f,u,s})));
  int top=std::max(0,(int)std::ceil(y+std::min({0.f,v,t}))),bot=std::min(H-1,(int)std::floor(y+std::max({0.f,v,t})));
  for(int j=top;j<=bot;j++)for(int i=l;i<=r;i++){
   float B=((i-x)*t-(j-y)*s)/det,C=((j-y)*u-(i-x)*v)/det,A=1-B-C;
   if(std::min({A,B,C})<-.00001f) continue;
   int ix=j*W+i;float err=0;
   for(int h=0;h<3;h++){float d=out[ix*6+h]-(A*p[3*a+h]+B*p[3*b+h]+C*p[3*c+h]);err+=d*d;}
   if(valid[ix]==2 || (valid[ix]==1 && err>1e-10f)){valid[ix]=2;continue;}
   valid[ix]=1;
   for(int h=0;h<3;h++){out[ix*6+h]=A*p[3*a+h]+B*p[3*b+h]+C*p[3*c+h];out[ix*6+3+h]=A*n[3*a+h]+B*n[3*b+h]+C*n[3*c+h];}
  }
 }
}
