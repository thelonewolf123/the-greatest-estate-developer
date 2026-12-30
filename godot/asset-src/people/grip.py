"""Closes Lloyd's own hand round a shaft: bends every finger until its skin, as the game bends it,
touches the wood and no more, lays the thumb over the forefinger, and keeps neighbours apart.
Prints the numbers for Hands.CLASP (scripts/people/hands.gd).
  python grip.py .015        radius of the shaft in metres
Order: where the shaft's middle runs (y, z), its slant; spread and three bends for each of four
fingers; the thumb's bend, turn, spread, second and third bend."""
import os, sys
from scipy.optimize import least_squares
import json,struct,numpy as np
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../assets/people/')
def quat(q): x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
class Glb:
    def __init__(s,path):
        f=open(path,'rb').read(); n=struct.unpack('<I',f[12:16])[0]; s.j=json.loads(f[20:20+n]); s.b=f[28+n:]
        s.nodes=s.j['nodes']; s.ix={q.get('name'):i for i,q in enumerate(s.nodes)}; s.par={c:i for i,q in enumerate(s.nodes) for c in q.get('children',[])}
    def acc(s,i):
        a=s.j['accessors'][i]; v=s.j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); t={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1',5120:'i1',5122:'<i2'}[a['componentType']]; c={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; st=v.get('byteStride',0); d=np.dtype(t).itemsize*c
        if st and st!=d: r=np.stack([np.frombuffer(s.b,t,c,o+k*st) for k in range(a['count'])])
        else: r=np.frombuffer(s.b,t,a['count']*c,o).reshape(-1,c)
        r=r.astype(float)
        if a.get('normalized'): r/= {'u1':255,'<u2':65535,'<i2':32767,'i1':127}[t]
        return r
    def local(s,i):
        q=s.nodes[i]; M=np.eye(4); M[:3,:3]=quat(q.get('rotation',[0,0,0,1]))*np.array(q.get('scale',[1,1,1])); M[:3,3]=q.get('translation',[0,0,0]); return M
    def glob(s,i): return s.glob(s.par[i])@s.local(i) if i in s.par else s.local(i)
FING=['index','middle','ring','pinky','thumb']
class Hand:
    """One hand's skin, in the hand bone's own frame."""
    def __init__(s,path=G+'lloyd_arms.glb',side='R'):
        g=Glb(path); H=g.glob(g.ix['hand_'+side]); I=np.linalg.inv(H); s.rel={}; s.side=side
        for f in FING:
            for k in (1,2,3): s.rel[f,k]=g.local(g.ix['%s%d_%s'%(f,k,side)])
        skin=g.j['skins'][0]; names=[g.nodes[i]['name'] for i in skin['joints']]; ibm=g.acc(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        P,W,T,N=[],[],[],[]; n=0
        for m in g.j['meshes']:
            for p in m['primitives']:
                if g.j['materials'][p['material']]['name']!='Skin': continue
                a=p['attributes']; v=g.acc(a['POSITION']); J=g.acc(a['JOINTS_0']).astype(int); w=g.acc(a['WEIGHTS_0']); w=w/w.sum(1,keepdims=True); f=np.zeros((len(v),len(names))); np.add.at(f,(np.arange(len(v))[:,None],J),w); P.append(v); W.append(f); T.append(g.acc(p['indices']).astype(int).reshape(-1,3)+n); N.append(g.acc(a['NORMAL'])); n+=len(v)
        P=np.concatenate(P); W=np.concatenate(W); T=np.concatenate(T); N=np.concatenate(N)
        s.bones=['hand_'+side]+['%s%d_%s'%(f,k,side) for f in FING for k in (1,2,3)]; bi=[names.index(b) for b in s.bones]; on=W[:,bi].sum(1)>.5
        fa=names.index('forearm_'+side); on|=W[:,fa]>.0
        keep=np.where(on)[0]; re=-np.ones(len(P),int); re[keep]=np.arange(len(keep)); T=T[on[T].all(1)]; s.T=re[T]
        w=W[keep][:,bi]; w[:,0]+=1-w.sum(1); s.W=w; ph=np.c_[P[keep],np.ones(len(keep))]; s.N=N[keep]@I[:3,:3].T if 0 else None
        # rest position of every vertex in each bone's own frame (bind pose = rest)
        s.B=np.stack([ph@ibm[i].T for i in bi],1)
        s.rest=s.pose({})
        s.lead=s.W.argmax(1)
    def pose(s,rot):
        """rot[(finger,joint)] = extra 3x3 turn after the rest one; returns skinned points in the hand's frame."""
        M=[np.eye(4)]
        for f in FING:
            A=np.eye(4)
            for k in (1,2,3):
                L=s.rel[f,k].copy()
                if (f,k) in rot: L[:3,:3]=L[:3,:3]@rot[f,k]
                A=A@L; M.append(A)
        s.M=np.stack(M); return np.einsum('vb,bij,vbj->vi',s.W,s.M[:,:3],s.B)
def rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])


R=float(sys.argv[1]) if len(sys.argv)>1 else .015
h=Hand(side='R'); seg={(f,k):np.where(h.lead==1+FING.index(f)*3+k-1)[0] for f in FING for k in (1,2,3)}; palm=np.where((h.lead==0)&(h.rest[:,1]>.03)&(h.rest[:,2]<-.005))[0]
d2r=np.pi/180
prior=dict(index=(0,66,66,40),middle=(0,70,68,42),ring=(0,72,68,40),pinky=(0,72,64,38))
x0=[.083,-.041,14.]; 
for f in FING[:4]: x0+=list(prior[f])
x0+=[20.,0.,0.,25.,35.]      # thumb: flex, turn, spread, 2, 3
x0=np.array(x0,float)
def rots(x):
    r={}; k=3
    for f in FING[:4]:
        s,a,b,c=x[k:k+4]*d2r; r[f,1]=rz(s)@rx(-a); r[f,2]=rx(-b); r[f,3]=rx(-c); k+=4
    a,t,s,b,c=x[k:k+5]*d2r; r['thumb',1]=rz(s)@ry(t)@rx(-a); r['thumb',2]=rx(-b); r['thumb',3]=rx(-c); return r
def dist(p,x):
    c=np.array([0,x[0],x[1]]); t=x[2]*d2r; d=np.array([-np.cos(t),np.sin(t),0]); q=p-c; q=q-(q@d)[:,None]*d; return np.linalg.norm(q,axis=1)-R
def soft(v,k=.0012): return -k*np.log(np.exp(-(v-v.min())/k).sum())+v.min()   # smooth minimum
def res(x):
    V=h.pose(rots(x)); D=dist(V,x); o=[]
    for f in FING[:4]:
        for k,w in ((1,.35),(2,1.),(3,1.)): m=D[seg[f,k]].min(); o.append(w*(m+.0022)*1000)
    m=D[palm].min(); o.append(1.5*(m+.0025)*1000)
    m=D[seg['thumb',2]].min(); o.append(1.*(m+.0018)*1000); m=D[seg['thumb',3]].min(); o.append(1.*min(0,m+.0015)*1000)
    m=D[seg['thumb',1]].min(); o.append(.6*min(0,m+.003)*1000)
    c=np.array([0,x[0],x[1]]); t=x[2]*d2r; ax=np.array([-np.cos(t),np.sin(t),0])
    for f in FING:
        for k in (1,2,3):
            if f=='thumb' and k==1: continue
            m=h.M[FING.index(f)*3+k]; q=m[:3,3]+m[:3,1]*.014; e=c-q; e=e-ax*(e@ax); o.append(1.0*max(0,(e@m[:3,2])+R+.004)*1000)      # the bar lies on the inner side of every joint
    # neighbours keep apart, the thumb stays off the fingers
    M=h.M; tip={f:(M[3+FING.index(f)*3][:3]@[0,.022,-.003,1]) for f in FING}; mid={f:(M[2+FING.index(f)*3][:3]@[0,.014,-.004,1]) for f in FING}; kn={f:M[2+FING.index(f)*3][:3,3] for f in FING}
    for a,b,g in (('index','middle',.0205),('middle','ring',.0195),('ring','pinky',.0180)):
        for q in (tip,mid,kn): e=np.linalg.norm(q[a]-q[b]); o.append(.35*min(0,e-g)*1000); o.append(.12*max(0,e-g-.002)*1000)
    for f in ('middle',):
        for q in (tip,mid):
            for t in (tip['thumb'],M[15][:3]@[0,.010,-.003,1]): o.append(.5*min(0,np.linalg.norm(q[f]-t)-.0215)*1000)
    # the thumb lies across the shaft, pointing at the middle finger's tip
    t=x[2]*d2r; ax=np.array([-np.cos(t),np.sin(t),0]); y=M[15][:3,1]; o.append(3.*(y@ax+.30)); q=M[3][:3]@[0,.010,.004+.0145,1]; o+=list(.30*(tip['thumb']-q)*1000)       # its pad on the forefinger's nail
    
    k=3
    for f in FING[:4]:
        a,b,c=x[k+1:k+4]; o+=[.4*max(0,b-94),.4*max(0,a-86),.4*max(0,c-58),.4*max(0,30-c)]; k+=4
    o+=list(.06*(x[3:19]-x0[3:19])*np.tile([3.,1.6,1,1],4)); o+=list(.045*(x[19:]-x0[19:])*[1,1.5,1.5,1,1]); o+=[(x[0]-x0[0])*200,.12*(x[2]-x0[2])]
    return np.array(o)
best=None
for th in ([20,0,0,25,35],[35,-20,10,30,30],[10,20,-20,40,40],[40,10,-30,20,40]):
    s=x0.copy(); s[19:]=th; q=least_squares(res,s,diff_step=1e-3,x_scale=np.r_[.01,.01,10,np.full(21,20.)],max_nfev=80)
    print(th,q.cost)
    if best is None or q.cost<best.cost: best=q
x=best.x; print(np.round(x,4).tolist()); V=h.pose(rots(x)); D=dist(V,x)
for f in FING: print(f,[round(D[seg[f,k]].min()*1000,1) for k in (1,2,3)])
print('palm',round(D[palm].min()*1000,1),'all',round(D.min()*1000,1))
print({f:np.round(h.M[3+FING.index(f)*3][:3]@[0,.026,0,1],3).tolist() for f in FING})
