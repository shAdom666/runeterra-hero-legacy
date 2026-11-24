"""Export Ahri's two render meshes. Units are model pixels, +Y down and -Z forward."""
from collections import defaultdict
from math import cos, sin, pi, sqrt
from pathlib import Path

import numpy as np


ATLAS = {
    "face": (0, 0, 512, 512), "fur": (512, 0, 256, 512), "hair": (768, 0, 256, 512),
    "brocade": (0, 512, 384, 384), "orb": (384, 512, 384, 384),
    "ivory": (768, 512, 128, 128), "red": (896, 512, 128, 128),
    "wine": (768, 640, 128, 128), "gold": (896, 640, 128, 128),
    "skin": (768, 768, 128, 128), "ear": (896, 768, 128, 128),
    "boot": (768, 896, 128, 128), "jade": (896, 896, 128, 128),
}


def unit(vector):
    return vector / max(1e-9, np.linalg.norm(vector))


def interp(t, points):
    return float(np.interp(t, [p[0] for p in points], [p[1] for p in points]))


def bezier(points, t):
    a,b,c,d=points
    s=1-t
    return s*s*s*a+3*s*s*t*b+3*s*t*t*c+t*t*t*d


def smooth_profile(rings):
    """Monotone cubic interpolation keeps continuous slopes through the cheek and jaw landmarks."""
    heights,values=rings[:,0],rings[:,1:]
    spans=np.diff(heights)
    secants=np.diff(values,axis=0)/spans[:,None]
    slopes=np.zeros_like(values)
    slopes[0],slopes[-1]=secants[0],secants[-1]
    for i in range(1,len(rings)-1):
        left,right=secants[i-1],secants[i]
        same=left*right>0
        a,b=2*spans[i]+spans[i-1],spans[i]+2*spans[i-1]
        slopes[i,same]=(a+b)/(a/left[same]+b/right[same])
    def sample(y):
        i=max(0,min(len(spans)-1,int(np.searchsorted(heights,y,side="right"))-1))
        t=(y-heights[i])/spans[i]
        h=t*t*(3-2*t)
        return values[i]*(1-h)+values[i+1]*h+spans[i]*t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1])
    return sample


class Mesh:
    def __init__(self, distant):
        self.distant=distant
        self.parts=defaultdict(list)

    def count(self, count):
        return count[int(self.distant)] if isinstance(count,tuple) else count

    def patch(self, part, material, fn, cols, rows, *, uv=None, closed=False, flip=False, facing=None, weight=None):
        cols,rows=self.count(cols),self.count(rows)
        us=np.linspace(0,1,cols+1)
        vs=np.linspace(0,1,rows+1)
        grid=np.array([[fn(u,v) for u in us] for v in vs],dtype=float)
        dv,du=np.gradient(grid,axis=(0,1))
        normals=np.cross(dv,du)
        if closed:
            normals[:,0]=normals[:,-1]=(normals[:,0]+normals[:,-1])*.5
        if facing is not None:
            flip=np.dot(normals.reshape(-1,3).sum(axis=0),facing)<0
        if flip:
            normals=-normals
        normals/=np.maximum(1e-12,np.linalg.norm(normals,axis=2,keepdims=True))
        if np.any(np.linalg.norm(normals,axis=2)<.98):
            raise ValueError(f"Collapsed surface on {part}/{material}")
        x,y,w,h=ATLAS[material]
        vertices=[]
        for i,v in enumerate(vs):
            for j,u in enumerate(us):
                s,t=uv(u,v) if uv else (u,v)
                vertices.append((*grid[i,j],(x+3.5+s*(w-7))/1024,1-(y+3.5+t*(h-7))/1024,
                                 0 if weight is None else weight(v),*normals[i,j]))
        faces=[]
        for i in range(rows):
            for j in range(cols):
                a=i*(cols+1)+j
                q=(a,a+cols+1,a+cols+2,a+1)
                faces.append(tuple(reversed(q)) if flip else q)
        self.parts[part].append((vertices,faces))

    def volume(self, part, material, rings, cols=(20,10), angle=(-pi,pi), *, uv=None):
        rings=np.asarray(rings,float)
        def f(u,v):
            i=min(int(v*(len(rings)-1)),len(rings)-2)
            blend=v*(len(rings)-1)-i
            y,x,z,rx,rz=rings[i]*(1-blend)+rings[i+1]*blend
            a=angle[0]+(angle[1]-angle[0])*u
            return x+rx*sin(a),y,z-rz*cos(a)
        self.patch(part,material,f,cols,len(rings)-1,closed=angle==(-pi,pi),uv=uv)

    def jewel(self,part,material,center,radii,cols=(12,8),rows=(7,4)):
        x,y,z=center
        rx,ry,rz=radii
        def f(u,v):
            a=u*2*pi-pi
            lat=(v-.5)*(pi-.014)
            return x+rx*sin(a)*cos(lat),y+ry*sin(lat),z-rz*cos(a)*cos(lat)
        self.patch(part,material,f,cols,rows,closed=True)

    def tube(self,part,material,points,radius,depth=1,*,cols=(9,5),rows=(10,5),guide=(0,0,1),weight=None):
        points=np.asarray(points,float)
        count=self.count(rows)
        centers=[bezier(points,t) for t in np.linspace(0,1,count+1)]
        frames=[]
        for i in range(count+1):
            t=i/count
            tangent=unit(bezier(points,min(1,t+.001))-bezier(points,max(0,t-.001)))
            if i==0:
                side=np.cross(tangent,guide)
                if np.linalg.norm(side)<.08:
                    side=np.cross(tangent,[0,1,0])
            else:
                previous=frames[-1][0]
                side=previous-np.dot(previous,tangent)*tangent
            side=unit(side)
            frames.append((side,unit(np.cross(side,tangent))))
        def f(u,v):
            i=round(v*count)
            side,normal=frames[i]
            angle=2*pi*u
            return centers[i]+radius(v)*(cos(angle)*side+depth*sin(angle)*normal)
        self.patch(part,material,f,cols,count,closed=True,weight=weight)

    def write(self,path):
        offset=1
        total=0
        with path.open("w",encoding="ascii",newline="\n") as out:
            out.write("# Ahri mentor. OBJ texture w is the tail bend weight.\n")
            for part,surfaces in self.parts.items():
                out.write(f"o {part}\n")
                for vertices,faces in surfaces:
                    for x,y,z,u,v,w,nx,ny,nz in vertices:
                        out.write(f"v {x:.4f} {y:.4f} {z:.4f}\nvt {u:.6f} {v:.6f} {w:.4f}\nvn {nx:.5f} {ny:.5f} {nz:.5f}\n")
                    for q in faces:
                        out.write("f "+" ".join(f"{i}/{i}/{i}" for i in (offset+j for j in q))+"\n")
                    offset+=len(vertices)
                    total+=len(faces)
        print(path.name, len(self.parts),"parts,",total,"quads")


def tails(m):
    # Unique rise and depth for each plume, with a tucked lower pair and a high, offset crown.
    paths=[
        ((-3.2,14.9,7.8),(-13.8,17.0,8.4),(-15.4,10.9,4.1),1.94),
        ((-4.2,12.7,8.1),(-18.0,10.6,12.0),(-15.8,2.8,7.6),2.02),
        ((-3.8,10.2,9.1),(-14.3,4.4,10.8),(-12.4,-3.3,7.4),2.14),
        ((-2.9,9.5,11.8),(-9.5,.2,13.3),(-7.0,-8.0,10.2),2.18),
        ((-1.3,10.9,13.9),(1.7,-3.1,14.9),(6.1,-10.4,12.8),2.25),
        ((2.1,10.6,11.7),(11.4,2.5,12.6),(10.2,-5.9,8.9),2.14),
        ((4.7,11.8,8.0),(15.1,7.0,10.5),(14.5,-.3,7.1),2.12),
        ((3.7,13.6,6.9),(16.2,13.1,8.0),(16.1,5.9,4.5),2.08),
        ((3.3,15.0,6.2),(15.1,19.3,3.6),(11.8,13.4,-3.5),2.08),
    ]
    m.jewel("body","fur",(0,9.18,1.86),(1.74,.95,1.07),cols=(18,10),rows=(8,5))
    for i,(b,c,d,width) in enumerate(paths):
        name=f"tail{i}"
        root=((i-4)*.31+.18*sin(i*2.2),8.49+.23*abs(i-4)+.32*(i%2),1.56+.15*(4-abs(i-4)))
        points=np.array([root,b,c,d])
        def radius(t):
            return .035+.76*(1-t)+width*max(0,sin(pi*t**1.28))**.72
        m.tube(name,"fur",points,radius,.82,cols=(17,7),rows=(23,9),weight=lambda t:t*t*(3-2*t))
        # One or two guard locks break the contour without cutout cards or transparent sorting.
        for j in range(1 if m.distant or i%2 else 2):
            t=.56+.12*j
            tangent=unit(bezier(points,t+.01)-bezier(points,t-.01))
            side=unit(np.cross(tangent,[0,0,1]))*(1 if (i+j)%2 else -1)
            roots=[bezier(points,v)+side*radius(v)*s for v,s in
                   [(t-.11,.64),(t,.86),(t+.10,1.02),(t+.18,1.055)]]
            m.tube(name,"fur",roots,lambda v:.025+.49*(1-v)**.62,.70,cols=(6,4),rows=(5,3),
                   weight=lambda v,t=t:min(1,(t-.11+.29*v))**2*(3-2*min(1,t-.11+.29*v)))


def head(m):
    # The first-release portrait uses one UV row per jaw/forehead ring. Fit the entire
    # surface uniformly under the newer fringe so the painted features keep their proportions.
    portrait=np.array([
        (-8.35,0,.10,.12,.18),(-7.50,0,.10,2.60,2.50),(-6.40,0,.10,3.55,3.14),
        (-5.50,0,0,3.86,3.36),(-4.70,0,-.04,3.90,3.46),(-3.95,0,-.12,3.75,3.38),
        (-3.15,0,-.18,3.37,3.15),(-2.40,0,-.26,3.02,2.94),(-1.60,0,-.44,2.36,2.44),
        (-.86,0,-.75,1.44,1.60),(-.58,0,-.83,.34,.55)])*.84
    portrait[:,0]-=.32
    portrait[:,2]+=.10
    m.volume("head","face",portrait,(25,14),(-pi/2,pi/2),uv=lambda u,v:(.5+.5*sin(pi*(u-.5)),v))
    m.volume("head","hair",portrait,(14,8),(pi/2,3*pi/2))

    hair_profile=np.array([
        (-7.42,.16,.12,.22),(-7.12,1.68,.15,1.59),(-6.42,2.70,.12,2.49),
        (-5.55,3.12,.10,2.88),(-4.72,3.23,.12,2.98),(-3.94,3.19,.12,2.92),
        (-3.26,3.03,.10,2.78),(-2.65,2.84,.00,2.64),(-2.13,2.62,-.13,2.49),
        (-1.64,2.30,-.22,2.31),(-1.12,1.82,-.33,1.99),(-.73,1.24,-.48,1.59),
        (-.49,.63,-.61,.98),(-.41,.22,-.64,.36)])
    skull=smooth_profile(hair_profile)
    def cap(u,v):
        a=(u-.5)*2*pi
        end=-5.62+4.91*((1-cos(a))*.5)**.72+.10*sin(a*3)
        y=-7.42+(end+7.42)*v
        rx,z,rz=skull(y)
        thick=.12+.075*sin(pi*v)
        return (rx+thick)*sin(a),y-.16,(z+.015)-(rz+thick)*cos(a)
    m.patch("head","hair",cap,(36,20),(17,10),closed=True)
    def lock(part,pts,width,thick=.46):
        m.tube(part,"hair",pts,lambda t:.018+width*(.43+.58*max(0,sin(pi*t))**.58)*(1-t)**.52,
               thick,cols=(9,5),rows=(12,6))
    # Three overlapping, swept pieces trace the skull and leave the eyes uncovered.
    lock("head",[(1.0,-7.27,-1.0),(.13,-7.37,-2.49),(-1.75,-5.92,-3.12),(-3.13,-4.12,-1.71)],1.16,.31)
    lock("head",[(1.35,-7.12,-1.12),(.66,-6.65,-2.43),(-.56,-5.47,-3.18),(-2.17,-4.68,-2.48)],.96,.31)
    lock("head",[(1.15,-7.12,-1.12),(2.15,-7.12,-1.76),(2.88,-5.42,-2.39),(3.02,-4.22,-1.51)],.79,.35)
    for s in [-1,1]:
        lock("head",[(s*2.42,-6.0,-1.22),(s*3.92,-4.22,-1.28),
                     (s*2.63,-1.55,-2.40),(s*(3.68 if s<0 else 3.34),1.64,-1.60)],.91,.52)
    for j in range(7):
        q=j-3
        z=3.0-.16*abs(q)
        lock("mane",[(q*.82,-5.5,z-.38),(q*1.11,-.65,z+1.32),
                     (q*.87+1.2,3.75,z+1.24),(q*1.17+1.05,7.64-abs(q)*.61,z+.68)],
             1.11 if abs(q)<3 else .86,.66)
    for s in [-1,1]:
        ear(m,s)
    m.jewel("head","gold",(2.97,-5.29,-1.15),(.52,.47,.28))
    m.jewel("head","jade",(3.04,-5.31,-1.35),(.33,.31,.16))
    for x,y in [(3.26,-4.60),(3.40,-4.18)]:
        m.jewel("head","gold",(x,y,-1.24),(.12,.19,.12),cols=(8,5),rows=(4,3))


def ear(m,s):
    group="earL" if s<0 else "earR"
    widths=[(0,.70),(.21,1.14),(.42,1.04),(.70,.67),(.90,.30),(1,.022)]
    def section(t):
        return (s*(2.0+1.85*t+.11*sin(pi*t)),-6.22-4.58*t,.24+.60*t,
                interp(t,widths),.88*(1-t)**.78+.025)
    def tilt(point):
        x,y,z=point; x-=s*2.0; z-=.24
        a=-s*.43
        return s*2+x*cos(a)+z*sin(a),y,.24-x*sin(a)+z*cos(a)
    def bowl(t,h):
        return .23*(1-h*h)*sin(pi*t)
    def outer(u,v):
        cx,y,z,rx,rz=section(v)
        a=(u-.5)*2*pi
        return tilt((cx+rx*sin(a),y,z-rz*cos(a)+bowl(v,sin(a))*max(0,cos(a))))
    m.patch(group,"hair",outer,(16,10),(10,6),closed=True,flip=True)
    def inset(u,v):
        t=.10+.76*v
        cx,y,z,rx,rz=section(t)
        h=(2*u-1)*(.04+.76*max(0,sin(pi*v))**.6)
        return tilt((cx+rx*h,y,z-rz*sqrt(1-h*h)+bowl(t,h)-.034))
    m.patch(group,"ear",inset,(8,5),(10,6),facing=(0,0,-1))
    for j in [-1,0,1]:
        x=s*(2.48+.28*j)
        tuft=[(x,-7.02,-.47),(x+s*.10,-7.35,-.52),(x+s*.23,-7.72,-.41),
              (x+s*(.17+.09*j),-8.14+.27*abs(j),-.23)]
        m.tube(group,"fur",[tilt(p) for p in tuft],
               lambda t:.016+.22*(1-t)**.57,.43,cols=(6,4),rows=(5,3))


def costume(m):
    m.volume("body","skin",[(-1.39,0,.03,.84,.94),(-.32,0,.09,.94,.90),
                            (.73,0,.05,1.08,1.02),(1.36,0,.07,1.73,1.11)])
    jacket=np.array([(.23,0,.04,1.35,1.02),(.79,0,.06,3.08,1.32),
                     (1.44,0,.04,3.56,1.63),(2.65,0,-.03,3.37,1.89),
                     (3.72,0,-.05,3.12,1.82),(5.05,0,.02,2.71,1.52),
                     (6.34,0,.05,2.34,1.28),(7.49,0,.08,2.55,1.46),
                     (8.64,0,.13,2.95,1.65),(10.04,0,.20,3.26,1.82)])
    m.volume("body","brocade",jacket,(24,14))
    def front(x,y,layer):
        z,rx,rz=[np.interp(y,jacket[:,0],jacket[:,j]) for j in (2,3,4)]
        return x,y,z-rz*sqrt(max(.01,1-(x/rx)**2))-layer
    # Crossed physical lapels follow the jacket. Their fine gold edges have separate geometry.
    m.patch("body","ivory",lambda u,v:front((2*u-1)*(1.07*(1-v)+.025),.30+3.38*v,.055),
            (10,6),(9,5),facing=(0,0,-1))
    for s in [1,-1]:
        length=2.98 if s>0 else 6.13
        def lapel(u,v):
            y=.38+length*v
            span=1.56 if s>0 else 3.00
            x=s*(1.41-span*v+.10*sin(pi*v))+(u-.5)*(1.02-.22*v)
            return front(x,y,.105 if s>0 else .155)
        m.patch("body","ivory",lapel,(4,2),(15,8),facing=(0,0,-1))
        m.patch("body","gold",lambda u,v:tuple(np.array(lapel(.83+u*.15,v))-[0,0,.016]),
                2,(12,7),facing=(0,0,-1))
    m.volume("body","ivory",[(-.15,0,.08,1.13,1.03),(.26,0,.09,1.23,1.12),
                              (.67,0,.08,1.58,1.22)],(18,10))
    m.volume("body","wine",[(6.46,0,.04,2.50,1.43),(6.7,0,.05,2.55,1.46),
                            (7.48,0,.08,2.68,1.57),(8.23,0,.11,2.92,1.71)],(24,12))
    for y,rx,rz in [(6.52,2.56,1.48),(7.04,2.68,1.55),(8.05,2.94,1.73)]:
        m.volume("body","gold",[(y,0,.07,rx,rz),(y+.10,0,.07,rx+.019,rz+.013)],(24,12))
    m.jewel("body","gold",(-.34,7.48,-1.64),(.76,.66,.27))
    m.jewel("body","jade",(-.34,7.46,-1.86),(.45,.43,.18))
    for s in [-1,1]:
        x=-.34+s*.51
        m.tube("body","gold",[(x,7.5,-1.80),(x+s*1.3,6.56,-1.79),
                              (x+s*1.42,8.20,-1.72),(x,7.72,-1.82)],
               lambda t:.10,.83,cols=(6,4),rows=(10,6))
    def pleats(u,v):
        a=(u-.5)*2*pi
        fold=.125*cos(a*12+v*.6)*v
        return ((2.61+1.19*v+fold)*sin(a),8.08+(5.24+.22*cos(a*12))*v,
                .10-(1.49+.73*v+fold)*cos(a))
    m.patch("body","ivory",pleats,(48,24),(8,4),closed=True)
    for s in [-1,1]:
        def panel(u,v,lining=False):
            leading=.12+.99*v**.83
            a=s*(leading+(pi-.035-leading)*u)
            fold=(.23*cos(a*5-.6*v)+.12*cos(a*8+.2))*v
            rx=3.06+2.09*v+fold
            rz=1.99+1.52*v+fold
            if lining:
                rx-=.085; rz-=.085
            length=5.25+3.20*(1-cos(a))*.5+1.18*sin(a)**2+.55*s*sin(a*.5)
            return rx*sin(a),8.17+v*length,.21-rz*cos(a)+.56*v*v*(1-cos(a))
        m.patch("body","brocade",panel,(17,9),(10,6),flip=s<0)
        m.patch("body","wine",lambda u,v:panel(u,v,True),(13,8),(6,4),flip=s>0)
        for t,width,mat in [(0,.027,"gold"),(.042,.022,"red"),(.936,.021,"gold"),(.975,.021,"gold")]:
            edge=t<.1
            def trim(u,v):
                p=np.array(panel(t+width*u,v) if edge else panel(u,t+width*v))
                p[[0,2]]*=1.007
                return p
            m.patch("body",mat,trim,(2,2) if edge else (16,8),(10,6) if edge else (2,2),flip=s<0)
    # Slim sashes fall in front of the split skirt and carry a separate waist pivot.
    for s in [-1,1]:
        def sash(u,v):
            x=-.34+s*(.14+.95*v+.52*sin(v*pi))+(u-.5)*(.48+.18*v)
            return np.array([x,7.83+(6.52+.89*s)*v,-1.95-.66*v-.13*sin(v*pi)])
        group="sashL" if s<0 else "sashR"
        m.patch(group,"red",sash,(4,2),(11,6),facing=(0,0,-1))
        m.patch(group,"wine",lambda u,v:sash(u,v)+[0,0,.095],2,(11,6),facing=(0,0,1))
        for edge in [0,1]:
            m.patch(group,"red",lambda u,v:sash(edge,v)+[0,0,.095*u],1,(11,6),facing=(2*edge-1,0,0))
        m.patch(group,"gold",lambda u,v:sash(.76+.14*u,v)-[0,0,.016],
                2,(11,6),facing=(0,0,-1))


def arm(m,s):
    raised=s<0
    name="armL" if raised else "armR"
    root=(s*3.08,1.42,.11)
    elbow=(s*(4.92 if raised else 4.19),5.70 if raised else 5.82,.16 if raised else .14)
    m.jewel(name,"skin",(s*3.25,1.93,.11),(.80,1.03,.84))
    m.tube(name,"skin",[root,(s*3.80,2.28,.17),(s*4.05,4.3,.12),elbow],
           lambda t:.67+.16*sin(pi*t)-.10*t,.94,cols=(12,7),rows=(9,5))
    upper=np.array([root,(s*3.80,2.28,.17),(s*4.05,4.3,.12),elbow])
    for t0,t1,material,thick in [(.42,.55,"wine",.88),(.515,.55,"gold",.90)]:
        band=[bezier(upper,t) for t in np.linspace(t0,t1,4)]
        m.tube(name,material,band,lambda t:thick,.95,cols=(12,7),rows=2)
    wrist=(-6.63,4.70,-1.77) if raised else (5.31,9.34,-1.28)
    pts=np.array([elbow,(-5.58,5.90,-.32) if raised else (4.51,7.11,-.17),
                  (-5.89,5.10,-1.10) if raised else (5.10,8.23,-.88),wrist])
    def sleeve(t):return .77+.77*t**1.14+.10*sin(pi*t)
    m.tube(name,"brocade",pts,sleeve,.89,cols=(16,9),rows=(9,5))
    end=pts[-1]; tangent=unit(end-pts[-2])
    wide=unit(np.cross(tangent,[0,0,1])); normal=unit(np.cross(wide,tangent))
    def rim(u,v):
        a=2*pi*u
        return end+wide*cos(a)*(1.55-.62*v)+normal*sin(a)*(1.38-.59*v)+tangent*(.06-.12*v)
    m.patch(name,"ivory",rim,(16,9),2,closed=True)
    def band(u,v):
        t=.925+.046*v; center=bezier(pts,t); a=2*pi*u
        return center+(sleeve(t)+.026)*(cos(a)*wide+.89*sin(a)*normal)
    m.patch(name,"gold",band,(16,9),2,closed=True)
    palm=(-7.01,4.64,-2.17) if raised else (5.48,9.68,-1.48)
    m.jewel(name,"skin",palm,(.65,.29,.51) if raised else (.44,.59,.34))
    for j in range(4):
        size=[.66,.80,.75,.57][j]
        if raised:
            base=np.array([-7.25,4.61,-2.56+.22*j])
            path=[base,base+[-.28,-.03,0],base+[-size*.78,-.07,-.035],base+[-size,-.27,-.04]]
        else:
            base=np.array([5.13+.19*j,9.93,-1.51])
            path=[base,base+[.04,.25,-.11],base+[.07,size*.8,-.14],base+[.04,size,-.21]]
        m.tube(name,"skin",path,lambda t:.045+.105*(1-t)**.60,.86,cols=(6,4),rows=(4,3))
    base=np.array(palm)
    path=[base,base+[.10,-.03,-.40],base+[-.03,-.17,-.58],base+[-.22,-.26,-.62]] if raised else [
        base,base+[-.32,.03,-.17],base+[-.43,.23,-.26],base+[-.43,.44,-.29]]
    m.tube(name,"skin",path,lambda t:.07+.13*(1-t),.9,cols=(7,4),rows=(5,3))


def legs(m):
    for s in [-1,1]:
        name="legL" if s<0 else "legR"
        x=s*1.48; offset=.30*s
        m.volume(name,"skin",[(10.65,x,.10,1.16,1.18),(12.93,x,.08,1.20,1.17),
                             (15.14,x+s*.09,offset,1.02,1.01),(17.29,x+s*.17,offset,.83,.82)],(16,9))
        rings=[(14.62,x+s*.08,offset,1.15,1.10),(15.15,x+s*.10,offset,1.09,1.05),
               (17.23,x+s*.17,offset,.86,.88),(18.57,x+s*.23,offset+.14,.99,.98),
               (20.50,x+s*.28,offset+.12,.85,.91),(22.34,x+s*.34,offset,.61,.73),
               (22.98,x+s*.39,offset-.17,.66,.88),(23.44,x+s*.43,offset-.53,.83,1.32),
               (23.76,x+s*.47,offset-.77,.85,1.55)]
        m.volume(name,"boot",rings,(16,9))
        for y,dx,z,rx,rz in [rings[0],rings[5]]:
            m.volume(name,"gold",[(y,dx,z,rx+.035,rz+.033),(y+.15,dx,z,rx+.031,rz+.028)],(16,9))
        m.volume(name,"wine",[(23.69,x+s*.47,offset-.77,.86,1.56),(23.97,x+s*.47,offset-.77,.88,1.59),
                              (24,x+s*.47,offset-.77,.030,.030)],(16,9))
        m.jewel(name,"gold",(x+s*.09,15.03,offset-1.06),(.22,.36,.075),cols=(8,5),rows=(5,3))


def soul_orb(m):
    center=np.array([-7.04,2.76,-2.18])
    m.jewel("orb","orb",center,(1.12,1.12,1.12),cols=(18,10),rows=(12,7))
    for s in [-1,1]:
        def arc(u,v):
            a=s*(.48+3.62*v)
            r=1.26+.21*sin(pi*v)
            w=(u-.5)*(.021+.095*sin(pi*v))
            return center+[r*cos(a),.46*sin(a)+w+.20*s,r*.75*sin(a)-.39*cos(a)]
        m.patch("orb","jade",arc,2,(16,8))
    m.jewel("orb","ivory",center+[-.99,-.58,-.58],(.13,.13,.13),cols=(7,4),rows=(4,3))


if __name__=="__main__":
    assets=Path(__file__).resolve().parents[2]/"src/main/resources/assets/runeterra/models/entity"
    for distant,file in [(False,"ahri.obj"),(True,"ahri_distant.obj")]:
        mesh=Mesh(distant)
        tails(mesh)
        head(mesh)
        costume(mesh)
        arm(mesh,-1)
        arm(mesh,1)
        legs(mesh)
        soul_orb(mesh)
        mesh.write(assets/file)
