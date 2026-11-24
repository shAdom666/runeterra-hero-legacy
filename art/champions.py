"""Build mentor meshes and the HUD atlas. Coordinates use 16 units per block."""
from collections import defaultdict
from math import cos, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from field_art import EXTRA_COLORS, STYLES, add_icons, field_model

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources/assets/runeterra"
COLORS = {
    "skin":"F4BFA2", "tan":"CC9575", "blush":"DF9C8D", "lip":"AF6968", "ivory":"FFF3D8",
    "dark":"202032", "ink":"14202D", "iris":"3988B8", "sky":"8AE4F1", "snow":"EBFAFF",
    "hair":"E6AD47", "honey":"AD732E", "blonde":"FFDC78", "cream":"FFF0AA", "icehair":"C7DCEA",
    "umber":"503521", "brown":"735138", "navy":"1D304A", "blue":"284F82", "azure":"4479A7",
    "cloak":"273763", "ultra":"3B5598", "lilac":"7291CE", "hood":"193E56", "teal":"28627A",
    "deep":"223B49", "fur":"91ACBB", "silver":"B7C9D6", "pearl":"E4EBEF", "metal":"677C91",
    "steel":"879CB0", "slate":"44576E", "gold":"D9AB54", "shine":"FFE0A1", "bronze":"8B6233",
    "leather":"55424A", "boot":"382F38", "frost":"69BDDF", "aqua":"A6F1FF", "gem":"4CB7F5",
    "linen":"D5DFF0", "royal":"233960", "edge":"9EB1CC", "ash":"867160", "rosewood":"9B5F54",
}
CLASSIC_SWATCHES = len(COLORS)
COLORS.update(EXTRA_COLORS)
NAMES = list(COLORS)

def unit(v):
    v = np.asarray(v, dtype=float)
    return v / max(np.linalg.norm(v), 1e-8)

class Mesh:
    def __init__(self,distant=False):
        self.distant=distant
        self.groups = defaultdict(list)
        self.group = "body"
        self.pos, self.normal = {}, {}

    @staticmethod
    def index(table, value):
        key = tuple(round(float(x), 4) for x in value)
        return table.setdefault(key, len(table) + 1)

    def quad(self, points, normals, color):
        points = np.asarray(points, dtype=float)
        if np.dot(np.cross(points[1]-points[0], points[2]-points[0]), np.sum(normals,axis=0)) < 0:
            points, normals = points[::-1], normals[::-1]
        swatch=NAMES.index(color)+1
        self.groups[self.group].append("f " + " ".join(
            f"{self.index(self.pos,p)}/{swatch}/{self.index(self.normal,n)}" for p,n in zip(points,normals)))

    def shells(self, rows, colors, wrap=True):
        for k in range(len(rows)-1):
            a,b=rows[k],rows[k+1]
            for j in range(len(a) if wrap else len(a)-1):
                n=(j+1)%len(a)
                corners=[a[j],b[j],b[n],a[n]]
                self.quad([v[0] for v in corners],[v[1] for v in corners],colors[k] if isinstance(colors,list) else colors)

    def loft(self, levels, color, count=16, arc=(0,2*pi)):
        # Each level is y, x radius, z radius, x offset, z offset.
        rows=[]
        if self.distant: count=max(5,count//2)
        closed=abs(arc[1]-arc[0]-2*pi)<.001
        for i,(y,rx,rz,x,z) in enumerate(levels):
            top=levels[max(0,i-1)]; bottom=levels[min(len(levels)-1,i+1)]
            row=[]
            for j in range(count if closed else count+1):
                t=arc[0]+(arc[1]-arc[0])*j/count
                radial=np.array([sin(t)/max(rx,.02),0,-cos(t)/max(rz,.02)])
                slope=(bottom[1]-top[1])*sin(t)**2/max(rx,.02)+(bottom[2]-top[2])*cos(t)**2/max(rz,.02)
                radial[1]=-slope/max(bottom[0]-top[0],.01)
                row.append(((x+rx*sin(t),y,z-rz*cos(t)),unit(radial)))
            rows.append(row)
        self.shells(rows,color,closed)

    def oval(self,x,y,z,rx,ry,rz,color,n=14,rings=8):
        self.loft([(y-ry*cos(pi*i/rings),max(.002,rx*sin(pi*i/rings)),max(.002,rz*sin(pi*i/rings)),x,z)
                   for i in range(rings+1)],color,n)

    def tube(self,points,color,n=8,flat=1):
        if self.distant: n=max(4,n//2)
        rows=[]
        for i,(x,y,z,r) in enumerate(points):
            pos=np.array([x,y,z])
            tangent=unit(np.array(points[min(len(points)-1,i+1)][:3])-np.array(points[max(0,i-1)][:3]))
            ref=(0,0,1) if abs(tangent[2])<.93 else (0,1,0)
            u=unit(np.cross(tangent,ref));v=unit(np.cross(tangent,u))
            row=[]
            for j in range(n):
                t=j*2*pi/n
                row.append((pos+r*(u*cos(t)+v*sin(t)*flat),unit(u*cos(t)+v*sin(t)/flat)))
            rows.append(row)
        self.shells(rows,color)

    def plate(self,points,depth,front,edge=None):
        front_points=np.array(points,dtype=float);back=front_points+[0,0,depth]
        c=front_points.mean(axis=0)
        for i,p in enumerate(front_points):
            j=(i+1)%len(points);q=front_points[j]
            self.quad([c,p,q,q],[(0,0,-1)]*4,front)
            self.quad([c+[0,0,depth],back[i],back[j],back[j]],[(0,0,1)]*4,edge or front)
            n=unit([((p+q)*.5-c)[0],((p+q)*.5-c)[1],0])
            self.quad([p,back[i],back[j],q],[n]*4,edge or front)

    def write(self,name,swatches=None):
        lines=["# Original Runeterra mentor. Regenerate with art/champions.py."]
        lines.extend("v %.4f %.4f %.4f"%p for p in self.pos)
        lines.extend("vn %.4f %.4f %.4f"%p for p in self.normal)
        for i in range(swatches or len(NAMES)):
            lines.append("vt %.5f %.5f"%((i%8*8+4)/64,1-(i//8*8+4)/64))
        for group,faces in self.groups.items(): lines.extend(["o "+group,*faces])
        (ROOT/"models/entity"/(name+".obj")).write_text("\n".join(lines)+"\n",encoding="ascii")

def band(m,rows,c,n=20):
    m.loft([(y,rx,rz,0,z) for y,rx,rz,z in rows],c,n)

def classic_face(m,male,skin,brow_color,iris="iris"):
    m.group="head";xscale=1.1 if male else 1
    rows=[(-6.65,.15,.22,.03),(-6.4,1.55,1.65,.04),(-5.8,2.34,2.05,.04),(-4.8,2.52,2.22,.04),
          (-3.65,2.45,2.18,-.02),(-2.7,2.27,1.99,-.11),(-1.7,1.92 if male else 1.68,1.67,-.14),
          (-.98,1.27 if male else .82,1.04,-.20),(-.84,.42,.52,-.1)]
    m.loft([(y,rx*xscale,rz,0,z) for y,rx,rz,z in rows],skin,24)
    m.oval(0,-.50,.08,1.03,1.18,1.02,skin)
    for side in (-1,1):
        eye_x=side*.94*xscale
        m.oval(side*2.38*xscale,-3.25,.05,.40,.67,.35,skin)
        m.oval(eye_x,-3.68,-2.031,.67 if male else .74,.32 if male else .43,.20,"ivory",16)
        m.oval(eye_x,-3.675,-2.20,.28,.28 if male else .35,.105,iris,12)
        m.oval(eye_x,-3.65,-2.28,.145,.21,.055,"ink",10)
        m.oval(eye_x-.1,-3.80,-2.36,.105,.11,.038,"snow",10)
        m.tube([(eye_x-.64,-3.67,-2.06,.02),(eye_x-.30,-3.93,-2.19,.105),
                (eye_x+.12,-3.99,-2.23,.11),(eye_x+.65,-3.72,-2.04,.045)],"dark",7)
        m.tube([(side*.38,-4.05 if male else -4.23,-2.18,.11 if male else .055),
                (side*.8,-4.28 if male else -4.42,-2.19,.18 if male else .095),
                (side*1.32,-4.45,-2.04,.14),(side*1.70,-4.32,-1.80,.025)],brow_color)
    m.tube([(0,-3.72,-2.06,.035),(0,-3.37,-2.17,.085),(0,-3,-2.23,.14),
            (0,-2.91,-2.19,.045)],skin,10,.80)
    m.oval(0,-2.98,-2.23,.19 if male else .16,.12,.15,skin)
    m.tube([(-.53,-2.25,-1.96,.022),(-.22,-2.19,-2.05,.069),(0,-2.22,-2.07,.065),
            (.22,-2.18,-2.05,.052),(.52,-2.26,-1.96,.018)],"rosewood" if male else "lip",8,.64)
    m.oval(0,-2.12,-2.016,.26,.065,.06,"blush",12)
    return rows

def head(m,h):
    male=h=="garen";xscale=1.1 if male else 1
    rows=classic_face(m,male,"tan" if male else "skin",{"lux":"honey","ashe":"steel","garen":"umber"}[h])
    hair,light,shadow={"lux":("hair","blonde","honey"),"ashe":("icehair","snow","fur"),"garen":("umber","brown","umber")}[h]
    if h!="ashe":
        m.loft([(-7.04,.10,.12,0,.10),(-6.8,1.73,1.65,0,.05),(-6.08,2.48*xscale,2.1,0,.05),
                (-5.4,2.62*xscale,2.30,0,.10),(-5.05,2.62*xscale,2.28,0,.10)],hair,22)
        m.loft([(-6.76,1.34,1.31,0,.1),(-5.95,2.40*xscale,2.16,0,.1),(-4.4,2.59*xscale,2.31,0,.1),
                (-2.4,2.35*xscale,2.17,0,.25),(-1.18,1.88,1.66,0,.38)],shadow,20,(.96,2*pi-.96))
    # Curving, individually tapered locks create a different outline in profile as well as from the front.
    for s in [-1,1]:
        for i in range(0 if h=="ashe" else 4):
            start=-1.08+i*.4 if s==1 else -.45+i*.36
            tip=-3.96-i*.18 if male else -2.35+i*.53
            m.tube([(start,-6.70,-1.14,.24),(s*(.50+i*.28),-6.19,-1.93,.52),
                    (s*(1.12+i*.24),-5.38,-2.12+i*.09,.52),(s*(1.51+i*.26),-4.66,-1.89+i*.13,.36),
                    (s*(1.58+i*.31),tip,-1.73+i*.20,.018)],light if i%3==0 else hair,8,.47)
        if not male:
            for i in range(4):
                m.tube([(s*(1.80+i*.07),-4.82,-.34+i*.56,.30),(s*(2.20+i*.07),-2.8,-.63+i*.62,.45),
                        (s*(2.10+i*.28),-.10,-.82+i*.71,.49),(s*(2.38+i*.30),1.5,-1.18+i*.86,.36),
                        (s*(1.76+i*.52),2.6+i*.52,-1.05+i*.93,.025)],light if i%2==0 else hair,8,.68)
    if h=="ashe":
        # A continuous hood with a raised opening over the forehead and a low hem at the nape.
        levels=np.array(rows)
        rows=[]; seam=[]
        for v,rx,rz in [(0,.04,.08),(.14,1.62,1.57),(.32,2.45,2.36),(.54,2.88,2.75),(.79,3.07,2.96),(1,3.22,3.04)]:
            ring=[]
            for j in range(32):
                t=2*pi*j/32;front=cos(t)
                hem=-5.46+3.52*(1-front)+2.25*sin(t)**2
                yy=-7.74+(hem+7.74)*v
                clearance=.4*sin(pi*v)
                cloth_x,cloth_z=rx+clearance,rz+clearance
                if levels[0,0]<=yy<=levels[-1,0]:
                    cloth_x=max(cloth_x,np.interp(yy,levels[:,0],levels[:,1])+.62)
                    cloth_z=max(cloth_z,np.interp(yy,levels[:,0],levels[:,2])+.70)
                pt=(cloth_x*sin(t),yy,.18-cloth_z*front)
                ring.append((pt,unit([sin(t),-.75*(1-v),-front])))
                if v==1:seam.append((*pt,.104))
            rows.append(ring)
        m.shells(rows,["teal","hood","hood","hood","teal"])
        m.tube(seam+[seam[0]],"silver",7)
        m.plate([(0,-6.92,-2.04),(.41,-6.17,-2.60),(0,-5.64,-2.83),(-.41,-6.17,-2.60)],.18,"silver","frost")
        for s in [-1,1]:
            m.tube([(s*.35,-7.48,-.48,.028),(s*1.49,-6.91,-1.66,.052),(s*2.09,-5.54,-1.97,.055),
                    (s*2.70,-3.46,-1.28,.045)],"teal",6)
    elif h=="lux":
        m.tube([(-2.40,-4.9,.35,.20),(-2.10,-6.12,.26,.22),(-1.15,-6.84,.05,.22),(0,-6.99,.02,.23),
                (1.18,-6.82,.08,.22),(2.12,-6.04,.24,.22),(2.48,-4.91,.35,.20)],"navy",10)
    if h!="ashe":
        # Side-swept fringe crosses the hairline instead of ending in a horizontal edge.
        for j in range(4):
            offset=j*.26
            m.tube([(-1.78+offset,-6.39,-1.48,.18),(-1.11+offset,-6.05,-2.04,.42),
                    (-.59+offset,-5.53,-2.32,.43),(.10+offset,-5.04,-2.38,.34),
                    (.63+offset,-4.73+j*.045,-2.20,.16),(.89+offset,-4.56+j*.04,-2.13,.018)],
                   light if j==1 else hair,9,.58)
    if male:
        for s in [-1,1]:
            m.tube([(s*2.54,-4.02,-.78,.35),(s*2.49,-3.0,-.69,.32),(s*2.17,-2.42,-.61,.08)],"umber",8,.62)
    if h=="lux":
        # Back locks curl away from the cloak and taper past the shoulder blades.
        for i in range(11):
            t=(i-5)*.22
            m.tube([(2.28*sin(t),-5.48,.38+1.77*cos(t),.48),
                    (2.60*sin(t),-3.24,.52+1.98*cos(t),.66),
                    (2.79*sin(t+.08),-.72,.72+1.95*cos(t),.61),
                    (3.13*sin(t+.17),1.69,1.13+2.13*cos(t),.44),
                    (3.53*sin(t+.23),3.62+.43*cos(i),1.38+2.15*cos(t),.03)],
                   "blonde" if i%3==0 else "hair",9,.62)

def costume(m,h):
    male=h=="garen";ice=h=="ashe"
    cloth="ultra" if male else "hood" if ice else "blue"
    trim="silver" if ice else "gold";metal="steel" if male else "silver"
    m.group="body"
    broad=1.22 if male else 1
    band(m,[(.10,1.12,1.1,0),(.72,3.18*broad,1.66,0),(2.3,3.64*broad,2.04,0),(4.8,3.22*broad,1.91,0),
            (7.0,2.39*broad,1.46,0),(9.4,2.63*broad,1.56,.13),(11.7,2.72*broad,1.64,.13)],cloth)
    # Sculpt the breastplate separately from the fabric underneath it.
    band(m,[(.78,2.05*broad,1.65,-.08),(1.48,3.52*broad,2.15,-.09),(2.96,3.74*broad,2.32,-.09),
            (4.43,3.31*broad,2.14,-.10),(5.23,2.67*broad,1.74,-.10)],
         ["slate" if ice else metal,"teal" if ice else "silver","hood" if ice else "pearl","deep" if ice else metal])
    for s in [-1,1]:
        m.plate([(s*.04,1.53,-1.65),(s*2.71*broad,.84,-1.26),(s*3.17*broad,2.43,-1.42),
                 (s*2.41*broad,4.57,-1.78),(s*.60,5.35,-1.94),(s*.03,4.21,-2.05)],.58,"deep" if ice else "pearl",metal)
        m.tube([(s*3.09*broad,1.31,-1.49,.12),(s*1.53,2.14,-2.27,.15),(s*.05,2.93,-2.52,.075)],trim)
        if h!="ashe":
            for j in range(3):
                xx=s*(.21+j*.36);yy=2.73-j*.18
                m.plate([(xx,yy,-2.53),(s*(1.87+j*.39),yy-.98,-2.20+j*.08),
                         (s*(1.22+j*.36),yy-.14,-2.39+j*.07),(xx,yy+.35,-2.53)],.07,"gold" if j==0 else "shine",trim)
        else:
            m.tube([(s*1.81,1.56,-2.12,.095),(s*1.10,3.37,-2.29,.12),(s*.36,4.79,-2.01,.08)],"silver",7)
    for yy in [5.28,5.92,6.55]:
        band(m,[(yy,2.79*broad,1.81,-.06),(yy+.27,2.81*broad,1.85,-.06),(yy+.51,2.52*broad,1.65,-.06)],"deep" if ice else metal)
    band(m,[(7.37,2.49*broad,1.61,.04),(7.53,2.65*broad,1.72,.04),(8.22,2.67*broad,1.71,.04),(8.38,2.54*broad,1.60,.04)],["bronze","leather",trim])
    m.oval(0,7.85,-1.69,.67,.53,.22,trim,10);m.oval(0,7.82,-1.89,.34,.30,.14,"gem",9)
    if h=="lux":
        band(m,[(8.48,2.58,1.65,.04),(9.63,2.83,1.79,.07),(11.64,3.42,1.97,.13),(13.67,3.85,2.19,.17)],
             ["royal","blue","linen"])
        m.plate([(-1.69,8.54,-1.55),(1.58,8.54,-1.55),(1.84,12.57,-1.89),(0,14.38,-2.03),(-1.82,12.57,-1.89)],.26,"ivory","gold")
        m.plate([(0,9.72,-1.91),(.54,11.57,-2.04),(0,12.50,-2.17),(-.54,11.57,-2.04)],.08,"gold","shine")
    for s in [-1,1]:
        m.plate([(s*.08,8.34,-1.71),(s*2.57*broad,8.20,-1.03),(s*3.21*broad,13.52,-.77),
                (s*1.55,15.0 if ice else 13.97,-1.82),(s*.4,12.66,-1.89)],.38,cloth,"navy")
        m.tube([(s*.24,8.35,-1.80,.11),(s*.69,11.83,-1.90,.13),(s*1.55,14.48 if ice else 13.74,-1.88,.09)],trim)
        if h=="garen":
            m.plate([(s*.12,8.39,-1.81),(s*1.30,8.32,-1.63),(s*1.61,14.42,-1.80),(s*.47,16.05,-1.99)],.24,"royal","gold")
        if ice:
            m.tube([(s*2.18,8.52,-1.67,.08),(s*2.08,10.83,-1.77,.11),(s*1.64,12.23,-1.91,.06)],"frost",7)
    m.group="cape"
    for s in [-1,1]:
        m.plate([(s*.02,.42,1.22),(s*3.57*broad,1.28,1.01),(s*3.97*broad,7.44,2.58),
                 (s*4.46*broad,17.62,3.84),(s*2.28,19.22 if ice else 17.93,4.03),(s*.04,17.18,3.83)],.28,cloth,"teal" if ice else "lilac")
        m.tube([(s*3.50*broad,1.5,1.38,.11),(s*3.94*broad,8,2.92,.13),(s*4.36*broad,17.48,4.06,.13),(s*2.29,18.76 if ice else 17.55,4.22,.07)],trim)
    m.group="body"
    if ice or male:
        band(m,[(-.38,1.21,1.07,.10),(.12,2.42,1.73,.09),(.69,3.05*broad,2.05,.08),(1.56,2.92*broad,2.07,.04)],
             ["teal" if ice else "ultra","hood" if ice else "blue","deep" if ice else "ultra"])
    m.oval(0,1.4,-1.94,.58,.57,.22,trim,10)
    for s in [-1,1]:
        m.group="left" if s<0 else "right"
        shoulder=3.6*broad;hand=(5.12 if s<0 else 4.36)*broad
        m.tube([(s*shoulder,1.62,.04,.94),(s*(shoulder+.37),4.23,.07,.91),
                (s*(hand-.12),6.46,-.16,.76),(s*hand,8.34,-.64,.65),(s*hand,9.79,-.88,.62)],cloth,11)
        width=2.15 if male else 1.24
        for i in range(2 if male else 1):
            cx=s*(shoulder+.12+i*.10);yy=.05+i*.91
            m.loft([(yy-.20,.25,.34,cx,.04),(yy+.05,width*.67,1.09,cx,.03),
                    (yy+.69,width+.12,1.66,cx,.05),(yy+1.34,width+.23,1.77,cx,.06),
                    (yy+1.58,width+.18,1.69,cx,.07)],["pearl",metal,"teal" if ice else "silver",trim],14)
        if male:
            m.plate([(s*(shoulder-.74),.94,-1.62),(s*(shoulder+.15),.57,-1.66),(s*(shoulder+1.15),.94,-1.42),
                     (s*(shoulder+.18),1.72,-1.81)],.15,"gold","bronze")
        m.tube([(s*(hand-.13),6.83,-.24,.81),(s*hand,7.15,-.34,.93),(s*hand,8.4,-.74,.74)],metal,9)
        glove="leather" if male or ice else "linen"
        m.oval(s*hand,9.32,-.79,.68,.84,.58,glove)
        m.oval(s*(hand-.48),9.37,-1.09,.31,.48,.31,glove,10)
        for f in range(3):
            m.oval(s*(hand-.31+f*.28),9.82,-.99,.18,.41-.04*abs(f-1),.26,glove,10)
        m.group="bootL" if s<0 else "bootR"
        xx=s*(1.69 if male else 1.47)
        m.tube([(xx,9.59,.1,1.23),(xx,12.4,.15,1.37),(xx,15.78,.1,.96),(xx,18.49,.1,1.0),(xx,22.1,.06,.77)],"navy" if not ice else "deep",12,.91)
        m.tube([(xx,15.86,-.04,1.01),(xx,16.69,-.10,1.20),(xx,18.58,.02,1.11),(xx,21.75,.03,.86),(xx,22.79,-.22,.89)],"slate" if male else "boot",12)
        m.plate([(xx,15.85,-1.08),(xx+1,16.72,-.66),(xx+.67,18.89,-.91),(xx,20.21,-1.12),(xx-.69,18.82,-.91),(xx-1,16.72,-.66)],.27,metal,trim)
        m.loft([(20.80,.91,.81,xx,.06),(21.84,.93,1.02,xx,-.10),(22.64,1.04,1.49,xx,-.43),
                (23.34,1.11,1.75,xx,-.61),(23.78,1.10,1.76,xx,-.62),(23.89,.83,1.43,xx,-.61)],
               ["slate" if male else "leather","slate" if male else "leather",metal if male else "leather","boot","boot"],16)
        for yy in [18.32,20.35]:
            m.tube([(xx-.79,yy,-.44,.09),(xx,yy+.31,-1.07,.13),(xx+.78,yy,-.43,.09)],trim,7)

def weapon(m,h):
    m.group="weapon"
    if h=="lux":
        m.tube([(-5.13,20.85,-1.09,.13),(-5.13,19.81,-1,.36),(-5.13,5.1,-1,.29),(-5.13,-4.72,-1,.34)],"silver",12)
        for yy in [18.8,12.3,6.5,-3.8]:
            m.oval(-5.13,yy,-1,.47,.32,.45,"gold",12)
        for s in [-1,1]:
            m.tube([(-5.13,-3.72,-1,.36),(-5.13+s*1.12,-4.8,-1,.38),(-5.13+s*1.49,-6.15,-1,.36),
                    (-5.13+s*.87,-7.57,-1,.25),(-5.13+s*.18,-8.01,-1,.035)],"gold",9)
    elif h=="ashe":
        for direction in [-1,1]:
            raw=[(-5.38,0,.51),(-6.21,2.23,.68),(-7.58,4.36,.74),(-8.01,6.77,.58),(-7.42,8.71,.39),(-6.42,10.02,.05)]
            m.tube([(x,9.35+direction*y,-1.40,r) for x,y,r in raw],"frost",7,.68)
            m.tube([(x-.30,9.35+direction*y,-1.71,r*.36) for x,y,r in raw],"snow",6,.75)
            m.plate([(-7.47,9.35+direction*4.12,-1.68),(-9.18,9.35+direction*6.70,-1.63),
                     (-8.06,9.35+direction*6.17,-1.82),(-7.46,9.35+direction*6.99,-1.54)],.31,"aqua","frost")
            m.tube([(-6.42,9.35+direction*10.02,-1.40,.055),(-4.42,9.35,-1.42,.058)],"snow",5)
    else:
        cx=-6.10
        m.tube([(cx,6.11,-1.10,.35),(cx,9.52,-1.1,.39),(cx,11.12,-1.12,.40)],"leather",10)
        m.oval(cx,6.17,-1.10,.61,.60,.58,"gold",10)
        m.plate([(cx-2.53,10.51,-1.43),(cx-.69,10.83,-1.58),(cx,11.30,-1.66),(cx+.90,10.73,-1.51),
                 (cx+2.54,10.41,-1.37),(cx+1.97,11.56,-1.5),(cx+.51,12.15,-1.62),(cx-.59,12.15,-1.62),(cx-2.09,11.6,-1.49)],.82,"gold","bronze")
        for s in [-1,1]:
            m.plate([(cx,11.55,-1.84),(cx+s*1.15,11.89,-1.35),(cx+s*1.04,19.87,-1.36),
                    (cx,23.50,-1.62),(cx,18.1,-1.91)],.48,"pearl" if s<0 else "steel","slate")
            m.plate([(cx+s*.09,12.17,-1.92),(cx+s*.53,12.74,-1.80),(cx+s*.19,13.65,-1.92),
                     (cx+s*.08,19.88,-1.84)],.045,"shine" if s<0 else "gold","steel")
        m.oval(cx,11.35,-1.76,.48,.47,.20,"gem",9)

def equipment(m,h):
    if h=="ashe":
        m.group="body"
        strap=[(-2.82,1.12,-1.53,.23),(-1.45,2.96,-2.33,.28),(.3,5.35,-2.14,.27),(2.29,7.61,-1.16,.25)]
        m.tube(strap,"leather",8,.52)
        m.group="cape"
        m.tube([(-1.58,11.1,3.14,.53),(-1.54,10.63,3.32,.88),(2.43,1.57,3.15,.98),(2.59,1.16,3.13,1.06)],"leather",12)
        m.tube([(2.41,1.59,3.15,1.06),(2.65,1.06,3.14,1.09)],"silver",12)
        for i in range(5):
            xx=2.21+.33*i; zz=3.17+.43*cos(i*2.1); yy=-2.64+.41*sin(i*1.85)
            m.tube([(xx,1.38,zz,.072),(xx+1.16,yy-.36,zz,.073)],"ivory",6)
            m.plate([(xx+.72,yy+1.37,zz),(xx+.39,yy+.59,zz),(xx+.79,yy-.36,zz),
                     (xx+1.29,yy-.56,zz),(xx+1.12,yy+.36,zz)],.13,"frost","snow")
    elif h=="garen":
        m.group="right"
        for j in range(3):
            x=4.22+j*.37;y=.12+j*.39
            m.plate([(x-.83,y+.88,-1.72),(x+.33,y+.35,-1.88),(x+2.03,y-.70,-1.33),
                     (x+1.55,y+.49,-1.55),(x+.46,y+1.25,-1.88)],.42,"shine","bronze")
        m.group="body"
        m.plate([(-2.74,.21,-1.48),(-1.28,.67,-2.15),(.54,.61,-2.22),(3.18,-.02,-1.38),
                 (2.15,1.63,-2.21),(-.68,2.16,-2.53),(-2.83,1.30,-1.71)],.41,"blue","ultra")
    else:
        m.group="weapon"
        for s in [-1,1]:
            for j in range(3):
                x=-5.13+s*(.70+.15*j);y=-5.42-.46*j
                m.plate([(x,y,-1.23),(x+s*.88,y-.65,-1.35),(x+s*(2.06-.22*j),y-1.68,-1.03),
                         (x+s*1.02,y-.37,-1.19),(x+s*.14,y+.32,-1.19)],.21,"shine","gold")
        m.group="gem"
        m.loft([(-7.42,.02,.02,-5.13,-1),(-6.38,.69,.58,-5.13,-1),(-5.91,.73,.60,-5.13,-1),
                (-4.68,.02,.02,-5.13,-1)],["snow","aqua","gem"],6)

def icons():
    sheet=Image.new("RGB",(64,(3+len(STYLES))*16))
    for row,(hi,mid,base) in enumerate([("#fff1a7","#e8ab42","#3e3159"),("#d5fcff","#68c7fa","#153457"),("#ffe4a3","#c8a46f","#233756")]):
        for col in range(4):
            im=Image.new("RGB",(16,16),base); d=ImageDraw.Draw(im)
            d.rectangle((0,0,15,15),outline=mid)
            def line(points,fill=hi,width=1): d.line(points,fill=fill,width=width)
            def star(x,y,r):
                d.polygon([(x,y-r),(x+1,y-1),(x+r,y),(x+1,y+1),(x,y+r),(x-1,y+1),(x-r,y),(x-1,y-1)],fill=hi)
            if row==0:
                if col==0: line([(2,13),(12,3)],mid,3); d.ellipse((6,4,13,11),outline=hi);star(11,4,3)
                elif col==1: d.polygon([(8,2),(13,5),(11,11),(8,14),(4,10),(3,5)],outline=hi);line([(5,6),(8,4),(10,6)],mid);star(8,8,2)
                elif col==2: d.ellipse((2,4,13,12),outline=mid);star(8,8,5)
                else: line([(1,12),(14,3)],mid,4);line([(2,12),(14,3)],hi);star(5,10,4)
            if row==1:
                if col in (0,1,3):
                    for off in ([-3,1,4] if col==0 else [-5,0,5] if col==1 else [0]):
                        end=(min(14,12+off),max(2,4+off));start=(max(2,3+off),min(14,12+off)) if col==0 else (3,13)
                        line([start,end],mid,2);ex,ey=end;line([(ex-3,ey+1),end,(ex-1,ey+3)])
                    if col==3: d.polygon([(5,10),(8,5),(13,2),(11,8),(6,12)],outline=hi)
                else: d.polygon([(1,5),(6,7),(8,5),(10,6),(14,3),(12,9),(9,9),(7,13),(6,10),(3,9)],fill=mid);line([(3,5),(6,7),(8,6)],hi)
            if row==2:
                if col==1: d.polygon([(3,3),(8,4),(13,3),(12,10),(8,14),(4,10)],outline=hi);line([(8,5),(8,11)],mid,2)
                elif col==2: d.arc((1,3,14,13),25,325,fill=mid,width=2);line([(3,12),(12,3)],hi,2);line([(8,3),(13,3),(12,7)])
                elif col==0: line([(2,13),(12,3)],hi,2);line([(3,8),(7,12)],mid,2);star(12,3,2)
                else: d.polygon([(7,2),(10,2),(9,10),(7,14),(6,10)],fill=hi);line([(3,6),(7,7),(11,6)],mid,2)
            sheet.paste(im,(col*16,row*16))
    add_icons(sheet)
    sheet.save(ROOT/"textures/gui/champion_spells.png")

if __name__=="__main__":
    palette=Image.new("RGB",(64,64)); draw=ImageDraw.Draw(palette)
    for i,key in enumerate(NAMES):
        x,y=i%8*8,i//8*8;draw.rectangle((x,y,x+7,y+7),fill="#"+COLORS[key])
    palette.save(ROOT/"textures/entity/champion_palette.png")
    for hero in ("lux","ashe","garen"):
        for distant in (False,True):
            model=Mesh(distant);head(model,hero);costume(model,hero);weapon(model,hero);equipment(model,hero)
            model.write(hero+("_distant" if distant else ""), CLASSIC_SWATCHES)
    for hero,style in STYLES.items():
        for distant in (False,True):
            model=Mesh(distant);field_model(model,hero,style,classic_face)
            model.write(hero+("_distant" if distant else ""))
    icons()
