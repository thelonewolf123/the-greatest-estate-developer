// Soft light baked into vertices: how much sky a point sees, how much warm light
// reaches it from hearths and candles, and how much daylight comes in by the windows.
// Built by estate_kit.py:  g++ -O3 -march=native -fopenmp -shared -fPIC bake.cpp -o bake.so
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cfloat>
struct V { float x,y,z; };
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){float l=std::sqrt(dot(a,a));return l>1e-12f?a*(1/l):V{0,1,0};}
struct Node{ V lo,hi; int left,count; };
struct Scene{
  std::vector<V> v0,e1,e2,n; std::vector<int> id; std::vector<Node> nodes; std::vector<V> cen;
  const float* emit; const float* alb; int nt;
  void build(const float* t,int nt_){
    nt=nt_; v0.resize(nt);e1.resize(nt);e2.resize(nt);n.resize(nt);id.resize(nt);cen.resize(nt);
    for(int i=0;i<nt;i++){const float*p=t+9*i;V a{p[0],p[1],p[2]},b{p[3],p[4],p[5]},c{p[6],p[7],p[8]};
      v0[i]=a;e1[i]=b-a;e2[i]=c-a;n[i]=norm(cross(e1[i],e2[i]));id[i]=i;cen[i]=(a+b+c)*(1.f/3);}
    nodes.reserve(2*nt+1); nodes.push_back({}); split(0,0,nt);
  }
  void split(int ni,int s,int e){
    V lo{FLT_MAX,FLT_MAX,FLT_MAX},hi{-FLT_MAX,-FLT_MAX,-FLT_MAX},cl=lo,ch=hi;
    auto grow=[](V&l,V&h,V p){l.x=std::min(l.x,p.x);l.y=std::min(l.y,p.y);l.z=std::min(l.z,p.z);h.x=std::max(h.x,p.x);h.y=std::max(h.y,p.y);h.z=std::max(h.z,p.z);};
    for(int i=s;i<e;i++){int k=id[i];grow(lo,hi,v0[k]);grow(lo,hi,v0[k]+e1[k]);grow(lo,hi,v0[k]+e2[k]);grow(cl,ch,cen[k]);}
    nodes[ni].lo=lo;nodes[ni].hi=hi;
    if(e-s<=4){nodes[ni].left=s;nodes[ni].count=e-s;return;}
    V d=ch-cl;int ax=d.x>d.y&&d.x>d.z?0:(d.y>d.z?1:2);int m=(s+e)/2;
    std::nth_element(id.begin()+s,id.begin()+m,id.begin()+e,[&](int a,int b){return (&cen[a].x)[ax]<(&cen[b].x)[ax];});
    int l=nodes.size();nodes.push_back({});nodes.push_back({});nodes[ni].left=l;nodes[ni].count=0;
    split(l,s,m);split(l+1,m,e);
  }
  int hit(V o,V d,float tmax,float&tout)const{
    V inv{1/(std::fabs(d.x)<1e-9f?1e-9f:d.x),1/(std::fabs(d.y)<1e-9f?1e-9f:d.y),1/(std::fabs(d.z)<1e-9f?1e-9f:d.z)};
    int st[64],sp=0;st[sp++]=0;int best=-1;float tb=tmax;
    while(sp){const Node&N=nodes[st[--sp]];
      float a=(N.lo.x-o.x)*inv.x,b=(N.hi.x-o.x)*inv.x,c=(N.lo.y-o.y)*inv.y,e=(N.hi.y-o.y)*inv.y,f=(N.lo.z-o.z)*inv.z,g=(N.hi.z-o.z)*inv.z;
      float t0=std::max(std::max(std::min(a,b),std::min(c,e)),std::min(f,g)),t1=std::min(std::min(std::max(a,b),std::max(c,e)),std::max(f,g));
      if(t1<std::max(t0,0.f)||t0>tb)continue;
      if(N.count){for(int i=N.left;i<N.left+N.count;i++){int k=id[i];V p=cross(d,e2[k]);float det=dot(e1[k],p);if(std::fabs(det)<1e-12f)continue;float id_=1/det;V s=o-v0[k];float u=dot(s,p)*id_;if(u<-1e-6f||u>1.000001f)continue;V q=cross(s,e1[k]);float v=dot(d,q)*id_;if(v<-1e-6f||u+v>1.000001f)continue;float t=dot(e2[k],q)*id_;if(t>1e-4f&&t<tb){tb=t;best=k;}}}
      else{st[sp++]=N.left;st[sp++]=N.left+1;}
    }
    tout=tb;return best;
  }
};
static inline float rnd(uint32_t&s){s^=s<<13;s^=s>>17;s^=s<<5;return (s>>8)*(1.f/16777216.f);}
static V hemi(V n,float u,float v){float r=std::sqrt(u),p=6.2831853f*v;V t=norm(std::fabs(n.y)<.99f?cross(n,V{0,1,0}):cross(n,V{1,0,0})),b=cross(n,t);return norm(t*(r*std::cos(p))+b*(r*std::sin(p))+n*std::sqrt(std::max(0.f,1-u)));}
// tri: 9 floats each. emit: 2 floats each (fire, window). alb: 1 float each (how much it reflects).
// pts/nrm: where to bake. lamps: x,y,z,power. out: sky, fire, window per point.
// floor_y: rays that leave below this height hit plain ground (sky counts a little there).
extern "C" void bake(const float*tri,int nt,const float*emit,const float*alb,const float*pts,const float*nrm,int np,const float*lamps,int nl,int rays,int bounces,float reach,float*out){
  Scene S;S.build(tri,nt);S.emit=emit;S.alb=alb;
  #pragma omp parallel for schedule(dynamic,256)
  for(int i=0;i<np;i++){
    uint32_t seed=(uint32_t)i*2654435761u+12345u;for(int k=0;k<4;k++)rnd(seed);
    V P{pts[3*i],pts[3*i+1],pts[3*i+2]},N=norm(V{nrm[3*i],nrm[3*i+1],nrm[3*i+2]});
    double sky=0,fire=0,win=0;float ju=rnd(seed),jv=rnd(seed);
    auto lampsum=[&](V p,V n){double s=0;for(int l=0;l<nl;l++){V L{lamps[4*l],lamps[4*l+1],lamps[4*l+2]};V d=L-p;float r2=dot(d,d)+.04f,r=std::sqrt(r2);d=d*(1/r);float c=dot(n,d);if(c<=0)continue;float t,e=lamps[4*l+3]*c/r2;if(e<.0015f)continue;if(S.hit(p+n*.004f,d,r-.06f,t)<0)s+=e;}return s;};
    double direct=nl?lampsum(P,N):0;
    for(int r=0;r<rays;r++){
      float u=(r+rnd(seed))/rays,v=std::fmod(ju+r*0.61803399f+jv*.001f,1.f);
      V o=P+N*.003f,d=hemi(N,u,v);float w=1;V n=N;
      for(int b=0;b<=bounces;b++){
        float t;int k=S.hit(o,d,reach,t);
        if(k<0){sky+=w*(d.y>-.02f?1.0:.35);break;}
        fire+=w*emit[2*k];win+=w*emit[2*k+1];
        if(b==bounces)break;
        w*=alb[k];if(w<.03f)break;
        V hn=S.n[k];if(dot(hn,d)>0)hn=hn*-1.f;
        o=o+d*t+hn*.003f;if(nl&&(r&3)==0)fire+=4*w*lampsum(o,hn);
        n=hn;d=hemi(n,rnd(seed),rnd(seed));
      }
    }
    out[3*i]=sky/rays;out[3*i+1]=fire/rays+direct;out[3*i+2]=win/rays;
  }
}
