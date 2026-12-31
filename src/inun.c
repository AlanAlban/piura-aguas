// Motor 2D de inundación en WebAssembly SIMD: mismas ecuaciones que engine.js, cuatro celdas a la vez.
// clang --target=wasm32 -O3 -ffast-math -msimd128 -mbulk-memory -fno-builtin-memset -nostdlib -Wl,--no-entry -Wl,-z,stack-size=65536 -o inun.wasm inun.c
#include <wasm_simd128.h>
#define X(n) __attribute__((export_name(#n)))
#define R 648
#define C 594
#define TS 8
#define TR 81
#define TC 75
#define SC (TC*TS+4)
#define SR (TR*TS+1)
#define M (SC*SR+SC)
#define NST 320
#define NQ 16
#define NF 24000
#ifndef HM
#define HM 0
#endif
typedef v128_t V;
static const float DX=30.8f,G=9.81f;
static _Alignas(16) float h[M],qx[M],qy[M],z[M],n2[M],hm[M];
#define rv(p) (n2[p]<0)
static unsigned char wet[TR*TC],fix[TR*TC],out8[R*C],ord[TR*TC];
static int act[TR*TC],na,cnt;
static double Zs[NST][NQ],QS[NQ],km[NST],stg[NST],loss[NST],spill[NST];
static int nst,nq,fn,bn;
static int fc[NF],fs[NF];static float fg[NF];static float*fq[NF]; // caras entre cauce y tierra
static int bc[NF],bs[NF];                      // celdas del cauce que tocan tierra
typedef struct{double q0,L,e,on,q;int c,s;}Ent;static Ent en[32];static int ne;
typedef struct{double q;int c;}Br;static Br br[64];static int nb;
static double t,Q,out,vol,mxH=1,bU,bB,cU,cB;static int prec;
#define AT(i) (((i)/C+1)*SC+(i)%C+1)
#define TIL(i) (((i)/C/TS)*TC+((i)%C)/TS)
static double sq(double x){return __builtin_sqrt(x);}
static double mn(double a,double b){return a<b?a:b;}static double mx(double a,double b){return a>b?a:b;}
X(ini) int ini(int a,int b,double u,double v){nst=a;nq=b;bU=u;bB=v;return (int)__builtin_wasm_memory_size(0);}
X(buf) void*buf(int k){static double io[NQ*NST];return k?(void*)out8:(void*)io;}
X(setQS) void setQS(void){double*d=buf(0);for(int k=0;k<nq;k++)QS[k]=d[k];}
X(setKm) void setKm(void){double*d=buf(0);for(int k=0;k<nst;k++)km[k]=d[k];}
X(setZ) void setZ(void){double*d=buf(0);for(int s=0;s<nst;s++)for(int k=0;k<nq;k++)Zs[s][k]=d[s*nq+k];}
X(cel) void cel(int i,float a,float b,int s){int p=AT(i);z[p]=a;n2[p]=s>=0?-(b>0?b:1e-20f):b;if(s>=0)((int*)hm)[p]=s;}
X(fin) void fin(void){ // borde ficticio alto, caras y celdas de ribera
  for(int p=0;p<M;p++){int r=p/SC-1,c=p%SC-1;if(r<0||c<0||r>=R||c>=C)z[p]=1e5f;}
  for(int i=0;i<R*C;i++){int p=AT(i);if(!rv(p))continue;int s=((int*)hm)[p],r=i/C,c=i%C,b=0;fix[TIL(i)]=1;
    if(c<C-1&&!rv(p+1)){fq[fn]=qx+p;fs[fn]=s;fg[fn++]=1;b=1;}if(c&&!rv(p-1)){fq[fn]=qx+p-1;fs[fn]=s;fg[fn++]=-1;b=1;}
    if(r<R-1&&!rv(p+SC)){fq[fn]=qy+p;fs[fn]=s;fg[fn++]=1;b=1;}if(r&&!rv(p-SC)){fq[fn]=qy+p-SC;fs[fn]=s;fg[fn++]=-1;b=1;}
    if(b){bc[bn]=p;bs[bn++]=s;}}
  for(int p=0;p<M;p++)hm[p]=0;}
static double zAt(int s,double q){double w=mn(1,mx(0,km[s]-12.8));q*=(1-w)*bU/cU+w*bB/cB;double*Z=Zs[s];
  if(q<=QS[0])return Z[0]-(QS[0]-q)*.004;for(int k=1;k<nq;k++)if(q<=QS[k])return Z[k-1]+(Z[k]-Z[k-1])*(q-QS[k-1])/(QS[k]-QS[k-1]);return Z[nq-1];}
static void restage(void){for(int s=0;s<nst;s++)stg[s]=(float)zAt(s,Q-loss[s]);}
X(river) void river(double q,double u,double b){Q=q;cU=u;cB=b;restage();}
X(entN) void entN(void){ne=0;cnt=0;}
X(ent) void ent(int c,int s,double q0,double L,double e){if(ne>31)return;en[ne++]=(Ent){q0,L,e,0,0,AT(c),s};fix[TIL(c)]=1;cnt=0;}
X(brN) void brN(void){nb=0;}
X(brk) void brk(int c,double q){if(nb>63)return;br[nb++]=(Br){q,AT(c)};fix[TIL(c)]=1;cnt=0;}
static int tl(int p){return (p/SC-1)/TS*TC+(p%SC-1)/TS;}
static void retile(void){na=0;for(int r=0;r<TR;r++)for(int c=0;c<TC;c++){int on=0;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){int a=r+i,b=c+j;if(a>=0&&b>=0&&a<TR&&b<TC)on|=wet[a*TC+b]|fix[a*TC+b];}if(on)act[na++]=r*TC+c;}}
#define S(x) wasm_f32x4_splat(x)
// hf^(-7/3) con el mismo escalón de 5 mm de la tabla de engine.js
static inline V p73(V hf){V k=wasm_f32x4_min(wasm_f32x4_floor(wasm_f32x4_mul(hf,S(200))),S(4095)),x=wasm_f32x4_mul(wasm_f32x4_add(k,S(.5f)),S(.005f));
  V y=wasm_i32x4_sub(wasm_i32x4_splat(0x548c2b4b),wasm_i32x4_trunc_sat_f32x4(wasm_f32x4_mul(wasm_f32x4_convert_i32x4(x),S(1.f/3))));
  for(int i=0;i<2;i++){V y3=wasm_f32x4_mul(wasm_f32x4_mul(y,y),wasm_f32x4_mul(y,x));y=wasm_f32x4_mul(y,wasm_f32x4_sub(S(4.f/3),wasm_f32x4_mul(y3,S(1.f/3))));}
  V y2=wasm_f32x4_mul(y,y);return wasm_f32x4_mul(wasm_f32x4_mul(y2,y2),wasm_f32x4_mul(y2,y));}
static inline V flux(V q,V hi,V zi,V ri,int o,int p,V n,V gd){V hj=wasm_v128_load(h+p+o),zj=wasm_v128_load(z+p+o),rj=wasm_f32x4_lt(wasm_v128_load(n2+p+o),S(0)),e=S(1e-3f);
  V on=wasm_v128_andnot(wasm_v128_or(wasm_f32x4_ge(hi,e),wasm_f32x4_ge(hj,e)),wasm_v128_and(ri,rj));if(!wasm_v128_any_true(on))return S(0);
  V a=wasm_f32x4_add(zi,hi),d=wasm_f32x4_add(zj,hj),hf=wasm_f32x4_sub(wasm_f32x4_pmax(a,d),wasm_f32x4_pmax(zi,zj));on=wasm_v128_and(on,wasm_f32x4_ge(hf,e));if(!wasm_v128_any_true(on))return S(0);
  V nu=wasm_f32x4_add(q,wasm_f32x4_mul(wasm_f32x4_mul(gd,hf),wasm_f32x4_mul(wasm_f32x4_sub(a,d),S(1/30.8f)))),
    de=wasm_f32x4_add(S(1),wasm_f32x4_mul(wasm_f32x4_mul(gd,n),wasm_f32x4_mul(wasm_f32x4_abs(q),p73(hf)))),
    m=wasm_f32x4_mul(S(2.1932f),wasm_f32x4_mul(hf,wasm_f32x4_sqrt(hf)));
  q=wasm_f32x4_div(nu,de);q=wasm_f32x4_max(wasm_f32x4_min(q,m),wasm_f32x4_neg(m));return wasm_v128_and(q,on);}
static double step(double maxdt){
  if(cnt++%8==0){retile();if(t>0)restage();}
  for(int k=0;k<bn;k++){double v=stg[bs[k]]-z[bc[k]];h[bc[k]]=v>0?v:0;}
  double dt=mn(mn(maxdt,.6*DX/sq(G*mx(mxH,.6))),12);V gd=S((float)(G*dt));
  for(int a=0;a<na;a++){int T=act[a],p0=(T/TC*TS+1)*SC+T%TC*TS+1;
    for(int r=0;r<TS;r++)for(int k=0,p=p0+r*SC;k<TS;k+=4,p+=4){V hi=wasm_v128_load(h+p),zi=wasm_v128_load(z+p),n=wasm_v128_load(n2+p),ri=wasm_f32x4_lt(n,S(0));n=wasm_f32x4_abs(n);
      wasm_v128_store(qx+p,flux(wasm_v128_load(qx+p),hi,zi,ri,1,p,n,gd));wasm_v128_store(qy+p,flux(wasm_v128_load(qy+p),hi,zi,ri,SC,p,n,gd));}}
  for(int s=0;s<nst;s++)spill[s]=0;for(int k=0;k<fn;k++)spill[fs[k]]+=*fq[k]*fg[k]*DX;
  for(int k=0;k<ne;k++)spill[en[k].s]+=en[k].q;
  double kr=mn(1,dt/900),ml=.8*Q,o=0;for(int s=0;s<nst;s++){o+=spill[s];double v=o<0?0:o>ml?ml:o;loss[s]+=(v-loss[s])*kr;}out=o;
  V f=S((float)(dt/DX));double vo=0;float mm=0;
  for(int a=0;a<na;a++){int T=act[a],tr=T/TC,tc=T%TC,p0=(tr*TS+1)*SC+tc*TS+1;V sv=S(0),sm=S(0);
    for(int r=0;r<TS;r++)for(int k=0,p=p0+r*SC;k<TS;k+=4,p+=4){V d=wasm_f32x4_sub(wasm_f32x4_add(wasm_v128_load(qx+p-1),wasm_v128_load(qy+p-SC)),wasm_f32x4_add(wasm_v128_load(qx+p),wasm_v128_load(qy+p))),
        o0=wasm_v128_load(h+p),ri=wasm_f32x4_lt(wasm_v128_load(n2+p),S(0)),v=wasm_f32x4_pmax(S(0),wasm_f32x4_add(o0,wasm_f32x4_mul(f,d)));
      wasm_v128_store(h+p,wasm_v128_bitselect(o0,v,ri));v=wasm_v128_andnot(v,ri);v=wasm_v128_and(v,wasm_f32x4_gt(v,S(1e-3f)));sv=wasm_f32x4_add(sv,v);sm=wasm_f32x4_pmax(sm,v);if(HM)wasm_v128_store(hm+p,wasm_f32x4_pmax(wasm_v128_load(hm+p),v));}
    if(!tr||!tc||tr==TR-1||tc==TC-1||tr*TS+TS>=R||tc*TS+TS>=C){sv=S(0);sm=S(0);float A=0,B=0;for(int r=tr*TS;r<tr*TS+TS&&r<R;r++)for(int c=tc*TS;c<tc*TS+TS&&c<C;c++){int p=(r+1)*SC+c+1;if(rv(p))continue;if(!r||r==R-1||!c||c==C-1)h[p]=0;if(h[p]>1e-3f){A+=h[p];if(h[p]>B)B=h[p];}}sv=wasm_f32x4_replace_lane(sv,0,A);sm=wasm_f32x4_replace_lane(sm,0,B);}
    float s1=wasm_f32x4_extract_lane(sv,0)+wasm_f32x4_extract_lane(sv,1)+wasm_f32x4_extract_lane(sv,2)+wasm_f32x4_extract_lane(sv,3);
    float m1=mx(mx(wasm_f32x4_extract_lane(sm,0),wasm_f32x4_extract_lane(sm,1)),mx(wasm_f32x4_extract_lane(sm,2),wasm_f32x4_extract_lane(sm,3)));
    vo+=s1;if(m1>mm)mm=m1;wet[T]=m1>0;}
  for(int k=0;k<ne;k++){Ent*x=en+k;if(!x->on&&Q-loss[x->s]>x->q0)x->on=1e-9;double d=0;if(x->on){x->on=mn(1,x->on+dt/3600);double zr=stg[x->s],si=zAt(x->s,x->q0)-x->e*x->on;d=mn(zr-si,zr-z[x->c]-h[x->c]);}
    x->q=d>0?mn(.15*Q,1.7*x->L*d*sq(d)):0;if(x->q){h[x->c]+=x->q*dt/DX/DX;wet[tl(x->c)]=1;if(h[x->c]>mm)mm=h[x->c];if(h[x->c]>hm[x->c])hm[x->c]=h[x->c];}}
  for(int k=0;k<nb;k++){h[br[k].c]+=br[k].q*dt/DX/DX;wet[tl(br[k].c)]=1;if(h[br[k].c]>mm)mm=h[br[k].c];}
  mxH=mm;vol=vo*DX*DX;t+=dt;return dt;}
X(adv) int adv(double s){double a=0;int n=0;while(a<s-1e-6){a+=step(s-a);n++;}return n;}
X(shot) void shot(void){for(int i=0;i<R*C;i++)out8[i]=0;for(int T=0;T<TR*TC;T++)if(wet[T])for(int r=T/TC*TS;r<T/TC*TS+TS&&r<R;r++)for(int c=T%TC*TS;c<T%TC*TS+TS&&c<C;c++){int p=(r+1)*SC+c+1;if(!rv(p)&&h[p]>.05f){float v=h[p]*50;out8[r*C+c]=v>255?255:(int)v;}}}
X(val) double val(int k){return k==0?out:k==1?vol:k==2?t:k==3?mxH:na;}
X(hh) double hh(int i,int k){return k?hm[AT(i)]:h[AT(i)];}
X(entq) double entq(int k){return en[k].q;}X(lossq) double lossq(int s){return loss[s];}
void*memcpy(void*d,const void*s,unsigned long n){char*a=d;const char*b=s;while(n--){*a++=*b++;__asm__("");}return d;}
void*memset(void*d,int v,unsigned long n){char*a=d;while(n--){*a++=v;__asm__("");}return d;}
