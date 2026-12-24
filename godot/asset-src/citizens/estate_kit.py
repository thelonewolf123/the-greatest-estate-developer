"""Frontera cast sculpts for the common animation rig. Coordinates in mm, front -Y."""
from math import sin, cos, pi, sqrt, exp, tau
import bpy
import bmesh
from mathutils import Vector


def mesh(name, verts, faces, mat, bone='head', smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata([Vector(v)*.001 for v in verts], [], faces)
    data.materials.append(mat)
    for f in data.polygons:
        f.use_smooth = smooth
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj['bone'] = bone
    if name in ('Iris','Sclera','Catchlight','Lash','Lower lid','Crease','Brow','Mouth','Lower lip'):
        obj.vertex_groups.new(name='detail_'+name).add(list(range(len(verts))),1.0,'REPLACE')
    kit._parts.append(obj)
    return obj


def rings(name, rows, mat, bone='head', n=32, deform=None):
    # Ascending rows of z, x radius, depth, centre y and optional centre x.
    v, f = [], []
    for row in rows:
        z, w, d, y = row[:4]
        for j in range(n):
            a = j*tau/n
            point = (w*sin(a)+(row[4] if len(row)>4 else 0), y-d*cos(a), z)
            v.append(deform(*point,a) if deform else point)
    for k in range(len(rows)-1):
        for i in range(n):
            a, b = k*n+i, k*n+(i+1)%n
            f.append((a,b,b+n,a+n))
    f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    return mesh(name,v,f,mat,bone)


def ball(name, pos, size, mat, bone='head'):
    x,y,z = pos
    w,d,h = size
    return rings(name,[(z+h*sin(i*pi/12),max(.05,w*cos(i*pi/12)),max(.05,d*cos(i*pi/12)),y,x)
                       for i in range(-6,7)],mat,bone,20)


def curve(points, steps=5):
    p = [Vector(x) for x in points]
    for i in range(len(p)-1):
        a,b,c,d = p[max(0,i-1)],p[i],p[i+1],p[min(i+2,len(p)-1)]
        for j in range(steps):
            t = j/steps
            yield (2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)*.5
    yield p[-1]


def sweep(name,points,radii,mat,bone='head',flat=1,axis=(0,-1,0),n=8):
    path=list(curve(points))
    v,f=[],[]
    normal=Vector(axis)
    for i,p in enumerate(path):
        t=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
        side=normal.cross(t).normalized()
        if side.length < .1:
            side=t.orthogonal().normalized()
        normal=t.cross(side).normalized()
        u=i/(len(path)-1)*(len(radii)-1)
        j=min(int(u),len(radii)-2)
        r=radii[j]+(radii[j+1]-radii[j])*(u-j)
        for k in range(n):
            a=k*tau/n
            v.append(p+r*(side*cos(a)+normal*flat*sin(a)))
            if i:
                b=(i-1)*n+k
                c=(i-1)*n+(k+1)%n
                f.append((b,c,c+n,b+n))
    f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    return mesh(name,v,f,mat,bone)


def panel(name,points,mat,bone='chest'):
    p=[Vector(v) for v in points]
    if (p[1]-p[0]).cross(p[2]-p[0]).y>0:
        p.reverse()
    n=len(p)
    return mesh(name,p+[v+Vector((0,3,0)) for v in p],
                [tuple(range(n)),tuple(reversed(range(n,2*n)))]+
                [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],mat,bone,False)


def keep_hands():
    # Keep only the detailed fingers of the common sculpt under the new cuffs.
    for o in list(kit._parts):
        kit._parts.remove(o)
        if o.name=='Skin':
            for sign,side in [(1,'L'),(-1,'R')]:
                bm=bmesh.new()
                bm.from_mesh(o.data)
                bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x*sign<.17 or v.co.z>.984],context='VERTS')
                bm.verts.index_update()
                mesh('Hand',[(v.co.x*1000+sign*13,v.co.y*1000,v.co.z*1000) for v in bm.verts],
                     [tuple(v.index for v in f.verts) for f in bm.faces],skin,'forearm_'+side)
                bm.free()
        bpy.data.objects.remove(o,do_unlink=True)


def face():
    # Flat cheek planes blend into the bridge, sockets and a narrow angular chin.
    rows=[(1480,6,12,-67),(1484,18,29,-51),(1492,30,44,-38),(1507,46,59,-26),
          (1527,58,72,-15),(1549,68,82,-6),(1574,76,90,0),(1592,78,92,1),
          (1610,78,95,1),(1626,79,97,2),(1658,81,96,4),(1685,77,87,4),
          (1707,65,72,6),(1725,43,49,7),(1734,12,17,4)]
    def relief(x,y,z,a):
        u=abs(x)
        if cos(a)>0:
            y-=min(1,cos(a)*3)*(9*exp(-((u-41)/25)**2-((z-1570)/59)**2)
                        +6*exp(-(x/13)**2-((z-1581)/32)**2)
                        -4*exp(-((u-34)/21)**2-((z-1588)/13)**2))
        return (x*(.955 if knight else 1),y,z)
    rings('Jaw and cheeks',rows,skin,n=64,deform=relief)
    rings('Neck',[(1360,72,52,6),(1428,50,53,6),(1491,45,48,9),(1542,47,44,13)],skin,'chest')
    if not knight:
        # Continuous throat plane through the open shirt collar.
        verts=[]
        for z,w,y in [(1335,1,-127),(1375,24,-117),(1418,39,-101),(1436,40,-82),(1457,38,-48),(1480,34,-36)]:
            for j in range(13):
                u=(j-6)/6
                verts.append((u*w,y+13*u*u,z))
        mesh('Open throat',verts,[(i,i+1,i+14,i+13) for i in range(65) if i%13<12],skin,'chest')
    rings('Bridge',[(1540,3,3,-89),(1544,10,7,-92),(1549,8,11,-95),
        (1554,5,10,-96),(1573,6,7,-94),(1594,8,6,-91),(1613,11,4,-89)],skin)
    for s in [-1,1]:
        ball('Ear',(s*75,-1,1569),(14,15,26),skin)
        ball('Concha',(s*79,-13,1570),(7,3,15),lip)
        sweep('Helix',[(s*75,-14,1553),(s*87,-10,1579),(s*81,-9,1590),(s*71,-12,1584)],[1,3,3,1],skin)
        sweep('Nostril',[(s*5,-99,1546),(s*9,-96,1546),(s*11,-93,1547)],[.25,.85,.12],lip)
        # Almond-shaped sclera with the iris clipped to the actual lid curves.
        def eye(t,v,depth=0):
            a=10+49*t
            y=-94.5+20*t*t-3*sin(pi*t)-depth
            base=1580+(4 if knight else 9)*t + (2*s if not knight else 0)
            return (s*a,y,base+sin(pi*t)**.83*((6.5 if knight else 4.3)*v-(6 if knight else 5)*(1-v)))
        def ribbon(name,fn,mat,m=24):
            v=[fn(i/m,j) for i in range(m+1) for j in (0,1)]
            f=[(i,i+2,i+3,i+1)[::s] for i in range(0,2*m,2)]
            mesh(name,v,f,mat)
        ribbon('Sclera',lambda t,v:eye(t,v),white)
        for r,depth,mat in [(.16,.6,ink),(.132,1.0,iris),(.068,1.4,ink)]:
            def pupil(t,v):
                x=.44+(2*t-1)*r
                span=sqrt(max(0,1-(2*t-1)**2))*r*4.7
                return eye(x,max(0,min(1,.66+span*(2*v-1))),depth)
            ribbon('Iris',pupil,mat)
        glint=eye(.39,.72,2)
        ball('Catchlight',glint,(1.35,.68,1.25),white)
        sweep('Lash',[eye(i/6,1,1.6) for i in range(7)]+[(s*64,-78,1593 if not knight else 1588)],
              [.3,1.1,1.7,1.9,2.3,2.2,1.7,.06],ink)
        sweep('Lower lid',[eye(i/6,0,1.1) for i in range(7)],[.04,.4,.55,.55,.85,.95,.2],lip)
        sweep('Crease',[(x,y+.5,z+5) for x,y,z in (eye(i/6,1,1) for i in range(7))],[.1,.7,.8,.55,.1],lip)
        brow=[(9,-98,1599),(20,-98,1603),(44,-92,1610),(55,-86,1610),(68,-72,1606)] if knight else [
              (8,-99,1594+s*2),(19,-98,1598+s*3),(46,-92,1611+s*4),(55,-86,1614+s*4),(68,-72,1614+s*3)]
        sweep('Brow',[(s*x,y,z) for x,y,z in brow],[1,3.6,3.0,2,.14],brow_mat,flat=.48)
    sweep('Mouth',[(-18,-85,1519),(-12,-88,1520),(0,-89,1520),(12,-88,1520),(18,-85,1519 if knight else 1517)],
          [.16,.84,.78,.84,.25],ink,flat=.66)
    sweep('Lower lip',[(-12,-86,1515),(0,-88,1514),(12,-86,1515)],[.12,1.4,.12],lip)


def hairstyle():
    def cap(x,y,z,a):
        drop=105*(1-cos(a))*.5
        return x,y,z-drop*max(0,(1710-z)/64)
    rings('Crown',[(1646,84,101,6),(1688,91,108,5),(1724,77,96,6),
          (1748,49,56,3),(1757,11,16,3)],hair,n=48,deform=cap)
    def lock(pts,w,i,axis=(0,-1,0)):
        sweep('Lock',pts,[w*.55,w,w*.76,w*.37,.2],tones[i%3],flat=.64,axis=axis,n=12)
        # A fine ridge follows the broad surface of each lock.
        if axis==(0,-1,0):
            line=list(curve(pts))
            ridge=[]
            for j,factor in enumerate([.56,1,.77,.38]):
                p=line[round(j*(len(line)-1)/4)]
                ridge.append((p.x,p.y-w*.64*factor,p.z))
            sweep('Strand',ridge,[.1,w*.08,w*.05,.08],tones[2],flat=.55)
    if not knight:
        # Bridge the part to the nape. Leave overlap with both the front
        # quiff and the undercut even when the head is seen from above.
        for i in range(-7,8):
            u=i/7
            lock([(-12+46*u,-43,1754-13*u*u),
                  (63*u-8,9,1772-24*u*u+3*sin(i*2)),
                  (86*u,91-42*u*u,1730-22*u*u),
                  (87*u,109-48*u*u,1651+11*sin(i)),
                  (83*u+9,102-47*u*u,1567+11*cos(i*3))],
                 14+2*cos(i),i,(u,.85,.45))
        for i in range(-7,8):
            u=i/7
            lock([(80*u,100-44*u*u,1660),(86*u,111-47*u*u,1610),
                  (82*u,106-46*u*u,1558),(77*u+7,95-44*u*u,1496+14*sin(i*5))],
                 13,i,(u,1,0))
    for i in range(17):
        a=1.12+i*(tau-2.24)/16
        u,v=sin(a),-cos(a)
        end=1533+16*sin(i*6.8)+(31 if v<.2 else 0)
        lock([(28*u,32*v,1740),(80*u,96*v,1689),(84*u,103*v,1628),
              (76*u+6*sin(i),98*v,end+28),(82*u+11*cos(i),109*v,end)],20,i,(u,v,0))
    if knight:
        # Loose crown whorls and an irregular broken line of fringe.
        for i in range(11):
            a=i*tau/11
            x,y=sin(a),-cos(a)
            lock([(0,0,1742),(24*x,30*y,1766+7*sin(i*2)),(67*x+10*y,70*y,1751),
                  (88*x+8*y,91*y,1726),(105*x,99*y,1714+22*cos(i*3))],17,i,(x,y,0))
        for i,(x,z,bend) in enumerate([(-95,1618,-15),(-77,1584,-19),(-53,1602,-16),
                  (-22,1590,-7),(3,1580,28),(32,1619,-6),(47,1597,17),(72,1585,20),(91,1618,20)]):
            start=x*.48-18
            y=-129+abs(x)*.59
            lock([(start,-34,1746),(start+bend,-78,1731),(x-bend,y,1696),
                  (x+4,y-9,1650),(x-bend*.55,y-4,z)],19+i%3,i)
        for i in range(9):
            x=(i-4)*19
            end=[1607,1575,1617,1596,1623,1594,1635,1582,1612][i]
            y=-118+abs(x)*.36
            lock([(-34+x*.44,-68,1724),(x-30,-109+abs(x)*.33,1692+i%3*14),
                  (x-14,y-5,1661),(x+6,y-3,1638),(x-5,y+4,end)],15+i%4,i)
        for i in range(8):
            s=(-1)**i
            lock([(-14,-42,1743),(s*37,-85,1730-i*6),(s*72,-78,1692-i*5),
                  (s*(86+i*3),-60,1674-i*6),(s*(117+8*sin(i)),-48,1697-i*9+12*sin(i))],13,i)
        lock([(-26,2,1751),(-17,-9,1783),(10,-25,1795),(35,-29,1778),(50,-30,1785)],6,2)
    else:
        for i in range(11):
            a=(i-5)/5
            lock([(-11,-91,1658),(-16+a*46,-81,1711),(-18+a*65,-41,1757-24*a*a+7*sin(i*4)),
                  (a*79,32,1746-23*a*a),(a*87,81,1693-23*a*a)],15,i)
        for i in range(7):
            # Short side swept back above the visible ear.
            h=i*11
            lock([(-10,-87,1651),(11,-98,1661+h),(58,-83,1670+h),
                  (89,-42,1661+h*.73),(83,28,1619+h*.82)],12,i)
        for i in range(7):
            h=i*9
            lock([(-9,-87,1651),(-40,-97,1679+h),(-78-h*.29,-72,1647+h),
                  (-84-h*.26,-56,1588+h*.45),(-65-i*6,-66,1527+h*.28)],15,i)
        lock([(-9,-95,1651),(-41,-109,1663),(-67,-100,1610),(-62,-100,1530),(-37,-72,1476)],16,1)
        for i in range(4):
            lock([(-11,-92,1655),(-41,-104,1669+i*8),(-75-i*4,-87,1626),
                  (-76-i*4,-87,1555-i*3),(-49-i*5,-64,1484-i*3)],10,i)
        lock([(-14,-90,1657),(-26,-110,1685),(-77,-99,1685),(-110,-68,1647),(-126,-51,1596)],8,2)
        lock([(-8,-98,1656),(-8,-106,1635),(1,-111,1602),(9,-110,1579),(16,-105,1567)],4,0)
        lock([(-10,-92,1650),(6,-112,1704),(42,-93,1728),(87,-54,1734),(111,-32,1760)],5,1)
        lock([(-8,-89,1664),(-50,-89,1714),(-86,-79,1706),(-110,-56,1700),(-123,-33,1706)],6,2)


def equip(lp, role):
    global kit, knight, skin, lip, ink, white, iris, hair, tones, brow_mat
    kit=lp
    knight=role=='javier'
    skin=lp.mat('Complexion','#f4ceb6' if knight else '#e6ad89',.68)
    lip=lp.mat('Lip','#ae6d60')
    ink=lp.mat('Ink','#322534' if knight else '#301c19')
    white=lp.mat('EyeWhite','#fffbf4')
    iris=lp.mat('Iris','#439cc4' if knight else '#99653a',.3)
    brow_mat=lp.mat('Brow','#53687b' if knight else '#49221a')
    tones=[lp.mat('Tress'+str(i),c,.49) for i,c in enumerate(
        ['#83b5d2','#afdbef','#d7f4fc'] if knight else ['#4d251e','#713526','#99513b'])]
    hair=tones[0]
    keep_hands()
    face()
    start=len(kit._parts)
    hairstyle()
    for strand in kit._parts[start:]:
        for v in strand.data.vertices:
            z=v.co.z
            v.co.z -= max(0,z-1.65)*(.28 if knight else .14)
            if knight:
                v.co.x *= 1.08
                v.co.z-=max(0,1.68-z)*.10
            else:
                v.co.z-=max(0,z-1.72)*.24
    costume()


def costume():
    cloth=kit.mat('Coat','#2e5891' if knight else '#986337',.65)
    shade=kit.mat('Facing','#1b3864' if knight else '#6f452c')
    line=kit.mat('Piping','#9eaec6' if knight else '#bf8653')
    linen=kit.mat('Linen','#faf6f1',.8)
    folds=kit.mat('Shirt fold','#cac3c3')
    pants=kit.mat('Breeches','#203958' if knight else '#372929')
    boot=kit.mat('BootLeather','#142942' if knight else '#241d21',.37)
    sole=kit.mat('Sole','#14141c')
    brass=kit.mat('Fastenings','#bed0db' if knight else '#91603a',.36,.55)
    vest=cloth if knight else kit.mat('Waistcoat','#60362b')
    # Shaped waist, broad shoulders and deep V opening.
    rings('Doublet',[(930,149,95,0),(961,151,99,0),(1020,139,94,0),
        (1070,130,89,0),(1130,125,85,-1),(1210,140,94,-5),(1300,163,108,-3),
        (1350,179,108,0),(1390,184,99,3),(1416,171,85,2),(1433,123,74,0),
        (1441,53,48,0)],vest,'spine')
    # Open skirt with a curved hem, tapering to tails behind the knees.
    v,f=[],[]
    for j,(z,w,d,gap) in enumerate([(1433,154,96,.4),(1370,192,111,.46),
            (1280,169,121,.55),(1180,145,105,.61),(1080,146,101,.67),
            (985,176,123,.74),(866,210,157,.88),(715,235,186,1.05),(600,253,209,1.18)]):
        if knight:
            gap = [.22,.27,.15,.04,.03,.14,.94,1.38,1.55][j]
            if j>=5:
                w=w*.99
                d+=30
        for i in range(49):
            a=gap+(tau-2*gap)*i/48
            pleat=max(0,(1050-z)/450)
            x=(w+pleat*8*sin(9*a))*sin(a)
            y=-(d+pleat*9*sin(11*a))*cos(a)+pleat*83
            v.append((x,y,z+pleat**2*(48*cos(a*4)+30*cos(a))))
            if j and i:
                k=len(v)-1
                f.append((k-50,k-1,k,k-49))
    coat=mesh('Cutaway',v,f,cloth,'spine')
    mod=coat.modifiers.new('Lining','SOLIDIFY')
    mod.thickness=.004
    kit._apply_mod(coat,mod)
    for edge in [0,48]:
        sweep('Edge',[v[edge+i*49] for i in range(9)],[1.7,1.5],line if knight else shade,'spine')
    rings('Waist',[(870,106,62,0),(918,148,84,0),(967,146,91,0)],pants,'hips')
    for side,s in [('L',1),('R',-1)]:
        def mirror(points):
            return [(s*x,y,z) for x,y,z in points]
        def cut(name,pts,mat,bone='chest'):
            panel(name,mirror(pts),mat,bone)
        def seam(pts,width,mat,bone='chest'):
            sweep('Stitch',mirror(pts),[width,width],mat,bone)
        upper='upper_arm_'+side
        lower='forearm_'+side
        thigh='thigh_'+side
        shin='shin_'+side
        foot='foot_'+side
        def section(name,rows,material,bone):
            slim = .89 if knight and bone.startswith(('thigh','shin','foot','forearm','upper_arm')) else 1
            rings(name,[(z,w*slim,d*slim,y,x*s) for z,w,d,y,x in rows],material,bone,n=24)
        section('Shoulder',[(1137,38,45,-7,196),(1155,54,54,-6,197),
                (1170,55,62,-4,196),(1183,51,57,-7,194),(1200,57,63,-3,193),
                (1265,60,68,0,188),(1346,66,75,1,176),(1388,64,77,0,170),
                (1415,56,65,0,166),(1427,36,45,0,166),(1431,18,19,0,164)],cloth,upper)
        section('Sleeve',[(968,41,44,-16,224),(981,44,49,-14,223),
               (1015,43,46,-12,219),(1080,51,55,-10,211),(1122,54,61,-7,204),
               (1146,51,55,-9,201),(1160,56,57,-5,200),(1196,45,50,-4,196)],cloth,lower)
        section('Turnback',[(944,39,43,-21,228),(951,43,46,-20,227),
                (989,44,48,-14,224)],cloth if knight else linen,lower)
        section('Cuff trim',[(948,44,47,-20,227),(953,44,47,-20,227)],line if knight else folds,lower)
        for i in range(3):
            ball('Cuff button',(s*(263-i),-35,997+14*i),(4,4,4),brass,lower)
        if knight:
            # Set the waistband behind the cutaway edge.
            seam([(34,-101,961),(60,-90,959),(108,-70,952)],1,shade,'spine')
        section('Thigh',[(483,48,53,-3,90),(506,59,64,-5,90),
                (534,56,61,-4,90),(555,60,66,1,90),(596,61,63,1,90),
                (714,71,74,3,86),(845,79,89,1,81),(920,83,96,0,77),
                (957,77,90,1,76),(985,59,78,2,77)],pants,thigh)
        section('Breeches',[(226,52,56,5,90),(254,57,59,3,90),
              (283,52,56,-2,90),(311,61,63,3,90),(373,58,63,6,90),
              (435,51,57,6,90),(467,53,55,1,90),(483,58,60,2,90),
              (501,55,59,-4,90),(533,56,61,1,90)],pants,shin)
        section('Boot shaft',[(69,48,56,0,90),(108,50,57,4,90),
            (132,47,54,6,90),(155,44,51,9,90),(189,46,53,6,90),
            (234,54,58,5,90),(260,56,62,4,90)],boot,shin)
        trim=pants if knight else kit.mat('Folded hem','#594944')
        section('Hem',[(229,54,60,3,90),(241,62,68,5,90),
              (277,65,69,4,90),(283,60,66,4,90)],trim,shin)
        section('Heel',[(1,47,49,13,90),(30,48,52,12,90)],sole,foot)
        section('Sole',[(4,49,119,-60,90),(11,55,124,-61,90),
            (21,55,123,-61,90)],sole,foot)
        section('Vamp',[(20,54,122,-61,90),(43,54,118,-59,90),
              (56,51,102,-47,90),(68,49,81,-27,90),(92,49,63,-5,90),
              (125,46,54,4,90)],boot,foot)
        if not knight:
            for j in range(5):
                seam([(71,-91+j*7,68+j*7),(109,-91+j*7,68+j*7)],1.7,sole,foot)
        if knight:
            cut('Peaked facing',[(0,-120,1294),(97,-122,1280),(151,-81,1274),
                (107,-93,1429),(55,-93,1449)],shade)
            seam([(49,-96,1448),(106,-96,1429),(151,-85,1274),
                  (97,-125,1280),(0,-123,1294)],1.8,line)
            seam([(108,-110,1349),(123,-105,1310),(104,-121,1326),
                  (114,-114,1337),(125,-107,1311)],1.2,line)
            cut('Stock',[(0,-116,1289),(47,-108,1351),(53,-76,1465),(0,-84,1476)],linen)
            cut('Pointed waist',[(0,-107,1060),(127,-89,1036),(121,-96,924),
                (14,-112,950),(0,-113,994)],cloth,'spine')
        else:
            cut('Notch lapel',[(53,-99,1428),(126,-87,1370),(102,-110,1344),
                  (133,-98,1328),(72,-104,1144),(62,-113,1280)],cloth)
            seam([(53,-102,1428),(126,-91,1370),(102,-114,1344),
                  (133,-102,1328),(72,-108,1144)],1.5,line)
            cut('Shirt',[(0,-119,1236),(65,-112,1357),(53,-91,1438),(0,-94,1352)],linen)
            cut('Collar',[(0,-121,1336),(30,-117,1375),(99,-117,1365),
                (55,-80,1459),(41,-87,1412)],linen)
            cut('Turned collar',[(40,-115,1394),(55,-82,1462),(48,9,1468),(61,30,1419)],linen)
            cut('Waistcoat point',[(0,-108,1061),(106,-81,1047),(123,-80,979),
                (47,-110,923),(0,-110,966)],vest,'spine')
            seam([(57,-98,1250),(68,-90,1140),(75,-90,1025)],1.6,shade,'spine')
            for j in range(3):
                seam([(12,-122,1261+17*j),(-12,-122,1276+17*j)],1.7,ink)
    if knight:
        rings('Standing collar',[(1417,65,63,0),(1481,52,55,0)],linen,'chest')
        for i in range(-2,3):
            x=i*17
            sweep('Cravat',[(x*.31,-103,1452),(x*.65,-131,1403),
                  (x,-147+abs(i)*6,1368),(x*1.22,-143,1310+abs(i)*18)],
                  [8,15,14,10],linen if i%2==0 else folds,'chest',flat=.64)
        ball('Tie knot',(0,-106,1442),(26,22,28),linen,'chest')
        sweep('Front seam',[(0,-117,1291),(0,-101,1160),(0,-109,1024)],[1,1],shade,'spine')
    else:
        for z,y in [(984,-108),(1051,-108),(1117,-92),(1180,-100),(1236,-111)]:
            ball('Waistcoat button',(0,y,z),(7,4,7),brass,'spine')
        # The shovel is a separate prop driven by the wrist or camera.


def shovel():
    steel=kit.mat('Spade steel','#9e938a',.43,.63)
    iron=kit.mat('Handle','#615450',.53,.43)
    def local(t,x=0,d=0):
        return (x,d,t+210)
    def rod(a,b,r,m):
        sweep('Shovel',[a,b],[r,r],m,'chest',n=16)
    rod(local(-455),local(437),15,iron)
    rod(local(316),local(452),20,steel)
    for s in [-1,1]:
        sweep('D handle',[local(-447),local(-488,54*s),local(-516,77*s),local(-616,77*s)],
              [15,13,12,11],steel,'chest')
    rod(local(-616,-84),local(-616,84),14,iron)
    v,f=[],[]
    for i,(t,w) in enumerate([(396,102),(419,122),(490,114),(550,95),(593,60),(619,24),(623,1)]):
        for j in range(17):
            u=(j-8)/8
            v.append(local(t,u*w,-23*u*u+10*exp(-u*u*32)))
            if i and j:
                k=len(v)-1
                f.append((k-18,k-17,k,k-1))
    blade=mesh('Concave blade',v,f,steel,'chest')
    mod=blade.modifiers.new('Steel thickness','SOLIDIFY')
    mod.thickness=.006
    kit._apply_mod(blade,mod)


def finish(body, knight):
    """Blend coat weights across torso joints and add two subtle facial controls."""
    body.shape_key_add(name='Basis')
    blink=body.shape_key_add(name='Blink')
    react=body.shape_key_add(name='Reaction')
    blink.value=react.value=0.0
    names={g.index:g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        groups=[names[g.group] for g in v.groups]
        x,y,z=v.co*1000
        if 'spine' in groups:
            # Tail follows the hips. Lapels follow shoulder rotation.
            influence=max(0,min(1,(z-1120)/145))
            hips=max(0,min(1,(1100-z)/112))
            for name,w in [('chest',influence),('hips',hips),('spine',1-influence-hips)]:
                if w>0:
                    body.vertex_groups[name].add([v.index],w,'REPLACE')
                else:
                    body.vertex_groups[name].remove([v.index])
        detail=next((g[7:] for g in groups if g.startswith('detail_')),None)
        if not detail:
            continue
        if detail in ('Brow','Mouth','Lower lip'):
            raised=react.data[v.index].co
            if detail=='Brow':
                raised.z+=(.003 if knight else (.007 if x>0 else .002))
            elif not knight:
                raised.z+=.006*min(1,abs(x)/18)**2
        else:
            closed=blink.data[v.index].co
            t=(abs(x)-10)/49
            closed.z=(1578+(4 if knight else 9)*t+(0 if knight else (2 if x>0 else -2)))*.001
            if detail=='Lash':
                closed.z+=(z-1584)*.00052
            elif detail=='Lower lid':
                closed.z-=.0004
            else:
                closed.y+=.019
    for g in list(body.vertex_groups):
        if g.name.startswith('detail_'):
            body.vertex_groups.remove(g)
