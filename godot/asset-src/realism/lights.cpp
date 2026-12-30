// Coloured light for a closed room, baked into points: small panel lights in groups, three bounces.
// Built by seoul.py:  g++ -O3 -march=native -fopenmp -shared -fPIC lights.cpp -o lights.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cfloat>
struct V { float x,y,z; };
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V mul(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){float l=std::sqrt(dot(a,a));return l>1e-12f?a*(1/l):V{0,1,0};}
struct Node{ V lo,hi; int left,count; };
struct Scene{
  std::vector<V> v0,e1,e2,n; std::vector<int> id; std::vector<Node> nodes; std::vector<V> cen;
  void build(const float* t,int nt){
    v0.resize(nt);e1.resize(nt);e2.resize(nt);n.resize(nt);id.resize(nt);cen.resize(nt);
    for(int i=0;i<nt;i++){const float*p=t+9*i;V a{p[0],p[1],p[2]},b{p[3],p[4],p[5]},c{p[6],p[7],p[8]};v0[i]=a;e1[i]=b-a;e2[i]=c-a;n[i]=norm(cross(e1[i],e2[i]));id[i]=i;cen[i]=(a+b+c)*(1.f/3);}
    nodes.reserve(2*nt+1); nodes.push_back({}); split(0,0,nt);
  }
  void split(int ni,int s,int e){
    V lo{FLT_MAX,FLT_MAX,FLT_MAX},hi{-FLT_MAX,-FLT_MAX,-FLT_MAX},cl=lo,ch=hi;
    auto grow=[](V&l,V&h,V p){l.x=std::min(l.x,p.x);l.y=std::min(l.y,p.y);l.z=std::min(l.z,p.z);h.x=std::max(h.x,p.x);h.y=std::max(h.y,p.y);h.z=std::max(h.z,p.z);};
    for(int i=s;i<e;i++){int k=id[i];grow(lo,hi,v0[k]);grow(lo,hi,v0[k]+e1[k]);grow(lo,hi,v0[k]+e2[k]);grow(cl,ch,cen[k]);}
    nodes[ni].lo=lo;nodes[ni].hi=hi;if(e-s<=4){nodes[ni].left=s;nodes[ni].count=e-s;return;}
    V d=ch-cl;int ax=d.x>d.y&&d.x>d.z?0:(d.y>d.z?1:2);int m=(s+e)/2;
    std::nth_element(id.begin()+s,id.begin()+m,id.begin()+e,[&](int a,int b){return (&cen[a].x)[ax]<(&cen[b].x)[ax];});
    int l=nodes.size();nodes.push_back({});nodes.push_back({});nodes[ni].left=l;nodes[ni].count=0;split(l,s,m);split(l+1,m,e);
  }
  int hit(V o,V d,float tmax,float&tout,bool any=false)const{
    V inv{1/(std::fabs(d.x)<1e-9f?1e-9f:d.x),1/(std::fabs(d.y)<1e-9f?1e-9f:d.y),1/(std::fabs(d.z)<1e-9f?1e-9f:d.z)};
    int st[64],sp=0;st[sp++]=0;int best=-1;float tb=tmax;
    while(sp){const Node&N=nodes[st[--sp]];
      float a=(N.lo.x-o.x)*inv.x,b=(N.hi.x-o.x)*inv.x,c=(N.lo.y-o.y)*inv.y,e=(N.hi.y-o.y)*inv.y,f=(N.lo.z-o.z)*inv.z,g=(N.hi.z-o.z)*inv.z;
      float t0=std::max(std::max(std::min(a,b),std::min(c,e)),std::min(f,g)),t1=std::min(std::min(std::max(a,b),std::max(c,e)),std::max(f,g));
      if(t1<std::max(t0,0.f)||t0>tb)continue;
      if(N.count){for(int i=N.left;i<N.left+N.count;i++){int k=id[i];V p=cross(d,e2[k]);float det=dot(e1[k],p);if(std::fabs(det)<1e-14f)continue;float q_=1/det;V s=o-v0[k];float u=dot(s,p)*q_;if(u<-1e-6f||u>1.000001f)continue;V q=cross(s,e1[k]);float v=dot(d,q)*q_;if(v<-1e-6f||u+v>1.000001f)continue;float t=dot(e2[k],q)*q_;if(t>1e-5f&&t<tb){tb=t;best=k;if(any)return k;}}}
      else{st[sp++]=N.left;st[sp++]=N.left+1;}
    }
    tout=tb;return best;
  }
};
static inline float rnd(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return (s>>8)*(1.f/16777216.f);}
static V hemi(V n,float u,float v){float r=std::sqrt(u),p=6.2831853f*v;V t=norm(std::fabs(n.y)<.99f?cross(n,V{0,1,0}):cross(n,V{1,0,0})),b=cross(n,t);return norm(t*(r*std::cos(p))+b*(r*std::sin(p))+n*std::sqrt(std::max(0.f,1-u)));}
// light: 14 floats: corner, edge a, edge b, colour (radiance), group, tightness (1 = plain panel, more = throws straight ahead). It shines along a x b.
// tri: 9 floats, alb: 3 floats a triangle. out: groups x 3 a point (irradiance / pi, so times albedo is what the eye sees).
extern "C" void lights(const float*tri,int nt,const float*alb,const float*pts,const float*nrm,int np,const float*L,int nl,int groups,int direct,int rays,int bounces,float*out){
  Scene S;S.build(tri,nt);
  auto sample=[&](V p,V n,uint32_t&seed,V thr,V*sum,int l,float w,float close){
    const float*q=L+14*l;V c{q[0],q[1],q[2]},a{q[3],q[4],q[5]},b{q[6],q[7],q[8]};V ln=cross(a,b);float area=std::sqrt(dot(ln,ln));ln=ln*(1/area);
    V s=c+a*rnd(seed)+b*rnd(seed),d=s-p;float r2=dot(d,d),r=std::sqrt(r2);d=d*(1/r);float cp=dot(n,d),cl=-dot(ln,d);if(cp<=0||cl<=0)return;
    float t;if(S.hit(p+n*.0008f,d,r-.004f,t,true)>=0)return;
    float g=cp*cl/(r2+close)*area*(1/3.14159265f)*w*(q[13]>1?std::pow(cl,q[13]-1):1.f);sum[(int)q[12]]=sum[(int)q[12]]+mul(thr,V{q[9],q[10],q[11]})*g;};
  #pragma omp parallel for schedule(dynamic,128)
  for(int i=0;i<np;i++){
    uint32_t seed=(uint32_t)i*2654435761u+977u;for(int k=0;k<4;k++)rnd(seed);
    V P{pts[3*i],pts[3*i+1],pts[3*i+2]},N=norm(V{nrm[3*i],nrm[3*i+1],nrm[3*i+2]});V sum[8]={};V one{1,1,1};
    for(int l=0;l<nl;l++)for(int k=0;k<direct;k++)sample(P,N,seed,one,sum,l,1.f/direct,1e-4f);
    float ju=rnd(seed);
    for(int r=0;r<rays;r++){
      V d=hemi(N,(r+rnd(seed))/rays,std::fmod(ju+r*0.61803399f,1.f)),o=P+N*.0008f,thr=one;
      for(int b=0;b<bounces;b++){float t;int k=S.hit(o,d,50,t);if(k<0)break;V a{alb[3*k],alb[3*k+1],alb[3*k+2]};thr=mul(thr,a);if(std::max(thr.x,std::max(thr.y,thr.z))<.02f)break;V n=S.n[k];if(dot(n,d)>0)n=n*-1.f;o=o+d*t+n*.0008f;
        for(int l=0;l<nl;l++)sample(o,n,seed,thr,sum,l,1.f/rays,.012f);d=hemi(n,rnd(seed),rnd(seed));}
    }
    for(int g=0;g<groups;g++){out[(i*groups+g)*3]=sum[g].x;out[(i*groups+g)*3+1]=sum[g].y;out[(i*groups+g)*3+2]=sum[g].z;}
  }
}
