// The estate's skies, worked out rather than painted.
//   g++ -O3 -march=native -fopenmp -shared -fPIC sky.cpp -o sky.so      (make_skies.py does this)
// air(): colour of clear air for a sun height, by single scattering with a many-bounce term (after Hillaire 2020).
// clouds(): light picked up and let through by raymarched cumulus with thin cirrus above.
// Lengths are kilometres. The sun stands at the middle of every picture (u = 0.5).
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstdint>
#include <cstring>
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline float len(V a){return std::sqrt(dot(a,a));}
static inline V vexp(V a){return{std::exp(a.x),std::exp(a.y),std::exp(a.z)};}
static inline float cl(float x,float a=0,float b=1){return x<a?a:(x>b?b:x);}
static inline float ss(float a,float b,float x){x=cl((x-a)/(b-a));return x*x*(3-2*x);}
static inline float mix(float a,float b,float t){return a+(b-a)*t;}
static const float PI=3.14159265f,Rg=6360,Rt=6460;

// --- clear air ----------------------------------------------------------------
static float HAZE=1;
static const V bR{5.802e-3f,13.558e-3f,33.1e-3f},bO{0.650e-3f,1.881e-3f,0.085e-3f};
static float bM=3.996e-3f,bMa=4.4e-4f;
struct Med{V sR;float sM;V ext;};
static Med med(float h){Med m;float r=std::exp(-h/8),a=std::exp(-h/1.2f)*HAZE,o=std::max(0.f,1-std::fabs(h-25)/15);
  m.sR=bR*r;m.sM=bM*a;m.ext=m.sR+V{1,1,1}*(a*(bM+bMa))+bO*o;return m;}
static float edge(V p,V d,float R){float b=dot(p,d),c=dot(p,p)-R*R,q=b*b-c;if(q<0)return -1;q=std::sqrt(q);if(-b-q>0)return -b-q;return -b+q;}
static bool ground(V p,V d){float b=dot(p,d),c=dot(p,p)-Rg*Rg,q=b*b-c;return q>=0&&-b-std::sqrt(q)>0;}
static V trans(V p,V d){if(ground(p,d))return{0,0,0};float L=edge(p,d,Rt);V t{0,0,0};const int N=40;float last=0;for(int i=0;i<N;i++){float u=(i+1.f)/N;u*=u;float s=L*u,ds=s-last;V q=p+d*(last+ds*.5f);last=s;t=t+med(std::max(0.f,len(q)-Rg)).ext*ds;}return vexp(t*-1.f);}
static const int TW=128,TH=32;static std::vector<V> Tl;
static V trLut(float r,float mu){float h=cl((r-Rg)/(Rt-Rg)),u=cl((mu+.35f)/1.35f)*(TW-1),v=std::sqrt(h)*(TH-1);int i=std::min((int)u,TW-2),j=std::min((int)v,TH-2);float a=u-i,b=v-j;auto T=[&](int x,int y){return Tl[y*TW+x];};return (T(i,j)*(1-a)+T(i+1,j)*a)*(1-b)+(T(i,j+1)*(1-a)+T(i+1,j+1)*a)*b;}
static const int MW=32;static std::vector<V> Ml;
static V msLut(float r,float mu){float u=cl(mu*.5f+.5f)*(MW-1),v=cl((r-Rg)/(Rt-Rg))*(MW-1);int i=std::min((int)u,MW-2),j=std::min((int)v,MW-2);float a=u-i,b=v-j;auto T=[&](int x,int y){return Ml[y*MW+x];};return (T(i,j)*(1-a)+T(i+1,j)*a)*(1-b)+(T(i,j+1)*(1-a)+T(i+1,j+1)*a)*b;}
static const V ALB{.10f,.12f,.07f};
static float pR(float c){return 3/(16*PI)*(1+c*c);}
static float pM(float c){const float g=.78f;return 3/(8*PI)*((1-g*g)*(1+c*c))/((2+g*g)*std::pow(1+g*g-2*g*c,1.5f));}
extern "C" void air_init(float haze){
  HAZE=haze;Tl.assign(TW*TH,{});Ml.assign(MW*MW,{});
  #pragma omp parallel for
  for(int j=0;j<TH;j++)for(int i=0;i<TW;i++){float mu=i/(TW-1.f)*1.35f-.35f,h=j/(TH-1.f);h*=h;float r=Rg+.001f+h*(Rt-Rg-.002f);float s=std::sqrt(std::max(0.f,1-mu*mu));Tl[j*TW+i]=trans({0,r,0},{s,mu,0});}
  #pragma omp parallel for
  for(int j=0;j<MW;j++)for(int i=0;i<MW;i++){float mu=i/(MW-1.f)*2-1,r=Rg+.01f+j/(MW-1.f)*(Rt-Rg-.02f);V sd{std::sqrt(std::max(0.f,1-mu*mu)),mu,0},p{0,r,0},L2{0,0,0},F{0,0,0};const int S=8;
    for(int a=0;a<S;a++)for(int b=0;b<S;b++){float th=std::acos(1-2*(a+.5f)/S),ph=2*PI*(b+.5f)/S;V d{std::sin(th)*std::cos(ph),std::cos(th),std::sin(th)*std::sin(ph)};bool g=ground(p,d);float L=edge(p,d,g?Rg:Rt);V T{1,1,1};const int N=20;float ds=L/N;
      for(int k=0;k<N;k++){V q=p+d*((k+.5f)*ds);float R=len(q);Med m=med(std::max(0.f,R-Rg));V sc=m.sR+V{1,1,1}*m.sM;V st=vexp(m.ext*-ds);V up=q*(1/R);float ms=dot(up,sd);V e=trLut(R,ms);auto in=[&](V s){return V{(s.x-s.x*st.x)/m.ext.x,(s.y-s.y*st.y)/m.ext.y,(s.z-s.z*st.z)/m.ext.z};};L2=L2+T*in(sc*e)*(1/(4*PI));F=F+T*in(sc);T=T*st;}
      if(g){V q=p+d*L;V up=q*(1/len(q));float ms=dot(up,sd);if(ms>0)L2=L2+T*trLut(Rg,ms)*ALB*(ms/PI);}}
    L2=L2*(1.f/(S*S));F=F*(1.f/(S*S));Ml[j*MW+i]={L2.x/(1-F.x),L2.y/(1-F.y),L2.z/(1-F.z)};}
}
static V airlight(V d,V sd,float far=1e9f,V*Tout=nullptr){
  V p{0,Rg+.05f,0};bool g=ground(p,d);float L=std::min(far,edge(p,d,g?Rg:Rt));V T{1,1,1},S{0,0,0};const int N=48;float last=0;float c=dot(d,sd),a=pR(c),b=pM(c);
  for(int k=0;k<N;k++){float u=(k+1.f)/N;u=u*u;float s=L*u,ds=s-last;V q=p+d*(last+ds*.5f);last=s;float R=len(q);Med m=med(std::max(0.f,R-Rg));V up=q*(1/R);float ms=dot(up,sd);V e=ground(q,sd)?V{0,0,0}:trLut(R,ms);V M=msLut(R,ms);V sc=m.sR+V{1,1,1}*m.sM;V s_=m.sR*e*a+e*(m.sM*b)+sc*M;V st=vexp(m.ext*-ds);S=S+T*V{(s_.x-s_.x*st.x)/m.ext.x,(s_.y-s_.y*st.y)/m.ext.y,(s_.z-s_.z*st.z)/m.ext.z};T=T*st;}
  if(Tout)*Tout=T;return S;
}
// Picture rows go from the horizon (0) to straight up (1), closer together near the horizon.
static float row2el(float w){return PI*.5f*(.30f*w+.70f*w*w);}
static V look(float u,float w,float&el){float az=(u-.5f)*2*PI;el=row2el(w);return{std::sin(az)*std::cos(el),std::sin(el),std::cos(az)*std::cos(el)};}
extern "C" void air(float sun_el,int W,int H,float*out){V sd{0,std::sin(sun_el),std::cos(sun_el)};
  #pragma omp parallel for schedule(dynamic)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){float el;V d=look((i+.5f)/W,j/(H-1.f),el);V c=airlight(d,sd);out[3*(j*W+i)]=c.x;out[3*(j*W+i)+1]=c.y;out[3*(j*W+i)+2]=c.z;}}
extern "C" void sun_colour(float el,float alt,float*out){V p{0,Rg+alt,0};V t=trans(p,{0,std::sin(el),std::cos(el)});out[0]=t.x;out[1]=t.y;out[2]=t.z;}

// --- noise ----------------------------------------------------------------------
static uint32_t hs(int x,int y,int z,uint32_t s){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u+s*974711u;h=(h^(h>>13))*1274126177u;return h^(h>>16);}
static float hf(int x,int y,int z,uint32_t s){return (hs(x,y,z,s)&0xffffff)/16777215.f;}
static int wr(int a,int n){a%=n;return a<0?a+n:a;}
static float perlin(float x,float y,float z,int n,uint32_t s){int X=std::floor(x),Y=std::floor(y),Z=std::floor(z);float fx=x-X,fy=y-Y,fz=z-Z;auto q=[](float t){return t*t*t*(t*(t*6-15)+10);};float u=q(fx),v=q(fy),w=q(fz);
  auto g=[&](int i,int j,int k){uint32_t h=hs(wr(X+i,n),wr(Y+j,n),wr(Z+k,n),s);float a=(h&1023)/1023.f*2*PI,b=((h>>10)&1023)/511.5f-1,r=std::sqrt(std::max(0.f,1-b*b));return (fx-i)*r*std::cos(a)+(fy-j)*b+(fz-k)*r*std::sin(a);};
  return mix(mix(mix(g(0,0,0),g(1,0,0),u),mix(g(0,1,0),g(1,1,0),u),v),mix(mix(g(0,0,1),g(1,0,1),u),mix(g(0,1,1),g(1,1,1),u),v),w)*1.5f;}
static float worley(float x,float y,float z,int n,uint32_t s){int X=std::floor(x),Y=std::floor(y),Z=std::floor(z);float b=9;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++)for(int k=-1;k<2;k++){int a=wr(X+i,n),c=wr(Y+j,n),e=wr(Z+k,n);float dx=X+i+hf(a,c,e,s)-x,dy=Y+j+hf(a,c,e,s+1)-y,dz=Z+k+hf(a,c,e,s+2)-z;b=std::min(b,dx*dx+dy*dy+dz*dz);}return 1-cl(std::sqrt(b));}
static const int NS=160,ND=64;static std::vector<float> Sh,De;
static void volumes(){if(!Sh.empty())return;Sh.resize(NS*NS*NS);De.resize(ND*ND*ND);
  #pragma omp parallel for
  for(int k=0;k<NS;k++)for(int j=0;j<NS;j++)for(int i=0;i<NS;i++){float x=(i+.5f)/NS,y=(j+.5f)/NS,z=(k+.5f)/NS;float p=0,a=.5f;for(int o=0,f=5;o<5;o++,f*=2){p+=a*perlin(x*f,y*f,z*f,f,7+o);a*=.5f;}p=cl(p*.5f+.5f+.0f);
    float w=worley(x*5,y*5,z*5,5,31)*.55f+worley(x*11,y*11,z*11,11,37)*.28f+worley(x*23,y*23,z*23,23,41)*.17f;
    // Perlin gives the lie of the cloud, Worley the cauliflower.
    float v=cl((p-(w-1))/(1-(w-1)));v=mix(w,v,.62f);Sh[(k*NS+j)*NS+i]=v;}
  {std::vector<float> q(Sh);std::sort(q.begin(),q.end());size_t n=q.size();std::vector<float> e(257);for(int i=0;i<257;i++)e[i]=q[std::min(n-1,i*(n/256))];
   for(auto&v:Sh){int i=std::upper_bound(e.begin(),e.end(),v)-e.begin();i=std::min(std::max(i,1),256);float a=e[i-1],b=e[i];v=(i-1+(b>a?cl((v-a)/(b-a)):0))/256;}}
  #pragma omp parallel for
  for(int k=0;k<ND;k++)for(int j=0;j<ND;j++)for(int i=0;i<ND;i++){float x=(i+.5f)/ND,y=(j+.5f)/ND,z=(k+.5f)/ND;De[(k*ND+j)*ND+i]=worley(x*4,y*4,z*4,4,51)*.55f+worley(x*9,y*9,z*9,9,53)*.3f+worley(x*19,y*19,z*19,19,57)*.15f;}
}
static float tri(const std::vector<float>&A,int n,float x,float y,float z){x=(x-std::floor(x))*n;y=(y-std::floor(y))*n;z=(z-std::floor(z))*n;int i=std::min((int)x,n-1),j=std::min((int)y,n-1),k=std::min((int)z,n-1);float a=x-i,b=y-j,c=z-k;int I=i+1==n?0:i+1,J=j+1==n?0:j+1,K=k+1==n?0:k+1;
  auto T=[&](int p,int q,int r){return A[(r*n+q)*n+p];};return mix(mix(mix(T(i,j,k),T(I,j,k),a),mix(T(i,J,k),T(I,J,k),a),b),mix(mix(T(i,j,K),T(I,j,K),a),mix(T(i,J,K),T(I,J,K),a),b),c);}
static float p2(float x,float z,uint32_t s){return perlin(x,.37f,z,4096,s);}
static float fb2(float x,float z,uint32_t s,int o){float v=0,a=.5f,t=0;for(int i=0;i<o;i++){v+=a*p2(x,z,s+i);t+=a;a*=.5f;x=x*2.03f+3.1f;z=z*2.03f+1.7f;}return v/t;}

// --- the cloud field --------------------------------------------------------------
struct Field{float base,thick,cover,sigma;uint32_t seed;int kind;};      // kind 0 cumulus, 1 rain sheet
static Field F;
struct Col{float c,top;};
static Col column(float x,float z){
  float big=fb2(x*.075f,z*.075f,F.seed,2),mid=fb2(x*.33f+5,z*.33f+9,F.seed+20,3),sm=fb2(x*1.05f+15,z*1.05f+4,F.seed+30,2);
  Col k;k.top=1;
  if(F.kind==0){float v=big*.55f+mid*1.0f+sm*.28f+F.cover;k.c=v<=0?0:std::min(1.f,v*1.75f);}
  else k.c=cl(.86f+big*.5f+mid*.35f+F.cover);
  return k;}
static float dens(V p,float alt,const Col&k,bool fine){
  float h=(alt-F.base)/F.thick;if(h<=0||h>=1.05f||k.c<=0)return 0;
  const float sc=F.kind==0?.205f:.13f;
  float s=tri(Sh,NS,p.x*sc,alt*sc*1.1f,p.z*sc)-.5f,d;
  if(F.kind==0){
    // a dome over a flat foot, broken into billows
    float dome=k.c-.05f-.95f*std::pow(h,1.25f);
    d=dome+(s-.08f)*(.46f+.34f*cl(h*3))*cl(k.c*3.2f);if(d<=0)return 0;
    d*=ss(0,.045f,h+s*.03f);
  }else{
    d=k.c*ss(0,.16f,h+s*.12f)*(1-ss(.7f,1,h))-.32f+s*.55f;if(d<=0)return 0;
  }
  if(fine){float w=tri(De,ND,p.x*1.05f+alt*.13f,alt*1.05f,p.z*1.05f),w2=tri(De,ND,p.x*3.7f,alt*3.7f,p.z*3.7f);
    float e=mix(1-w,w,cl(h*6));e=(1-e)*.68f+(1-w2)*.32f;d-=e*.36f*(1-cl(d*1.1f));if(d<=0)return 0;}
  return cl(d*2.8f)*(.35f+.65f*cl(h*2.4f));}
static float hg(float c,float g){return (1-g*g)/(4*PI*std::pow(1+g*g-2*g*c,1.5f));}
// out per pixel: light from the sun at each of `ns` heights (share of sunlight / pi), light from the sky (share), gap (what of the clear sky shows).
extern "C" void clouds(int W,int H,int kind,float base,float thick,float cover,float sigma,int seed,const float*suns,int ns,int steps,float cirrus,float*out){
  volumes();F={base,thick,cover,sigma,(uint32_t)seed,kind};
  V sd[8];for(int i=0;i<ns;i++)sd[i]={0,std::sin(suns[i]),std::cos(suns[i])};
  int nc=ns+2;
  #pragma omp parallel for schedule(dynamic,2)
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
    float el;V d=look((i+.5f)/W,(j+.5f)/H,el);float*o=out+nc*(j*W+i);uint32_t rs=hs(i,j,0,99);
    float S[8]={0},A=0,T=1;double wd=0,ws=0;
    V o0{0,Rg+.02f,0};
    float t0=edge(o0,d,Rg+base),t1=edge(o0,d,Rg+base+thick);
    float far=kind==0?70.f:45.f;
    float ph[8][5];for(int s=0;s<ns;s++){float c=dot(d,sd[s]),g=1;for(int n=0;n<5;n++){ph[s][n]=mix(hg(c,.86f*g),hg(c,-.18f*g),.42f);g*=.55f;}}
    if(t0<far){t1=std::min(t1,far+10);float ds=(t1-t0)/steps;ds=std::min(ds,.16f);ds=std::max(ds,.020f);int N=std::min((int)((t1-t0)/ds)+1,900);ds=(t1-t0)/N;
      float t=t0+ds*((rs&0xffff)/65535.f);int empty=0;
      while(t<t1&&T>.004f){V p=o0+d*t;float R=len(p),alt=R-Rg;Col k=column(p.x,p.z);float q=dens(p,alt,k,true);
        if(q<=0){t+=k.c<=0?ds*2.5f:ds;continue;}
        float sg=q*F.sigma,tr=std::exp(-sg*ds);
        // the way to the sun, longer and coarser with each stride
        for(int s=0;s<ns;s++){float od=0,l=.03f,at=0;for(int m=0;m<7;m++){V pp=p+sd[s]*(at+l*.5f);float al=len(pp)-Rg;if(al>F.base+F.thick)break;float dd=dens(pp,al,column(pp.x,pp.z),m<3);od+=dd*l;at+=l;l*=1.75f;}
          od*=F.sigma;float e=0,a=1,b=1;for(int n=0;n<5;n++){e+=b*std::exp(-od*a)*ph[s][n];a*=.40f;b*=.56f;}
          S[s]+=T*(1-tr)*e*PI;}
        float h=cl((alt-F.base)/F.thick);
        float over=0;for(int m=0;m<3;m++){float al=alt+.09f*(1<<m);over+=dens({p.x,p.y,p.z},al,k,false)*.09f*(1<<m);}
        float amb=.24f+.76f*std::exp(-over*F.sigma*.20f);amb*=mix(.62f,1.f,ss(0,.5f,h));
        A+=T*(1-tr)*amb;wd+=T*(1-tr)*t;ws+=T*(1-tr);T*=tr;t+=ds;}
    }
    float D=ws>0?wd/ws:40;
    // far clouds drown in the air between
    float haze=std::exp(-D/(kind==0?34.f:16.f));for(int s=0;s<ns;s++)S[s]*=haze;A*=haze;float K=1-(1-T)*haze;
    if(cirrus>0&&d.y>.02f){float tc=edge(o0,d,Rg+9.2f);V p=o0+d*tc;float x=p.x*.045f,z=p.z*.045f;float wx=fb2(x*.8f,z*.8f,301,3)*1.6f,wz=fb2(x*.8f+9,z*.8f+4,311,3)*1.6f;
      float a=x*.9f+z*.44f+wx,b=-x*.44f+z*.9f+wz*.45f;float fib=fb2(a*.75f,b*4.2f,321,5)*.62f+fb2(a*2.2f+b*.6f,b*9.f,341,4)*.38f;float patch=ss(-.10f,.55f,fb2(x*.5f+3,z*.5f+8,331,3));
      float c=cl((fib+.16f)*1.5f)*patch;c=c*c*cirrus*std::exp(-tc/150);float tau=c*1.1f/std::max(.25f,d.y+.12f),al=1-std::exp(-tau);
      for(int s=0;s<ns;s++){float cc=dot(d,sd[s]);S[s]+=K*al*(.24f+.30f*hg(cc,.75f)*PI)*.9f;}A+=K*al*.35f;K*=1-al*.75f;}
    for(int s=0;s<ns;s++)o[s]=S[s];o[ns]=A;o[ns+1]=K;}
}
