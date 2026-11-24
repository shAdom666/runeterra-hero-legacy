"""Authored trails, landforms and terraces for the larger mentor districts."""
from dataclasses import dataclass
from functools import lru_cache
import copy
import math
import random
from nbtlib import Byte, Double, Float, Int, List
import estates
import monuments
import precincts


# Local coordinates are relative to the worldgen anchor. A node is (east, south, rise).
# g entrance, c mentor, w/e workshops, h principal building, s scenic stop, a/b smaller gardens.
@dataclass(frozen=True)
class TrailPlan:
    form: str
    scene: str
    nodes: tuple
    links: str


TRAILS = {
    "ahri": TrailPlan("valley","樱溪曲桥",
        ((-62,-48,0),(-8,-3,2),(-57,21,3),(30,-43,1),(32,48,6),(65,0,3),(-24,64,4),(-12,-67,0)),
        "gb bc cw wa ah ce es sh cs"),
    "lux": TrailPlan("stars","折光观测坡",
        ((-57,48,0),(2,5,3),(-57,-11,2),(54,34,4),(39,-51,9),(-14,-58,7),(-63,-53,4),(13,64,1)),
        "gc cw wa as sh ce eb bg eh"),
    "ashe": TrailPlan("ridge","林线哨塔",
        ((-68,37,0),(-24,10,3),(-54,-43,5),(30,36,2),(51,-34,8),(2,-65,10),(-12,66,1),(72,4,4)),
        "gc ca ae eb bh cw ws sh"),
    "garen": TrailPlan("walls","山隘双堡",
        ((-40,-66,0),(2,-21,2),(-54,0,2),(56,-4,3),(16,50,7),(69,42,4),(-58,51,3),(36,-58,1)),
        "gc cw wa ah ch ce es sh eb"),
    "yasuo": TrailPlan("ridge","风竹渡",
        ((-70,-42,0),(-13,-7,3),(-46,43,4),(24,-52,2),(50,43,9),(61,-8,5),(-7,65,6),(-23,-67,1)),
        "gb be ec cw wa ah hs se"),
    "leona": TrailPlan("mesa","日影阶庭",
        ((-63,41,0),(-13,7,3),(-54,-29,5),(48,34,5),(37,-50,11),(5,70,2),(74,-10,7),(-14,-64,7)),
        "gc cw wb bh ce es sg ea ah"),
    "diana": TrailPlan("crescent","弦月幽潭",
        ((-67,38,0),(-52,-16,2),(-12,-51,4),(44,-24,5),(59,36,7),(0,63,3),(-22,66,1),(29,-68,5)),
        "gc cw wb be eh hs sa ag"),
    "nami": TrailPlan("reef","潮眼灯岬",
        ((-72,29,1),(-40,-16,2),(-62,-61,2),(25,-42,2),(69,7,3),(47,55,2),(-3,64,1),(5,-74,2)),
        "gc cw wb be eh hs sa ag"),
    "sona": TrailPlan("valley","半月露天剧场",
        ((-58,-48,0),(-7,-8,2),(-57,10,2),(40,-39,2),(40,41,5),(-20,56,3),(-68,52,2),(70,-3,3)),
        "gc cw wa as sh ce eb bh"),
    "vi": TrailPlan("works","转运货栈",
        ((-72,-26,0),(-26,11,1),(-14,-48,3),(30,49,2),(61,-15,5),(34,-57,3),(-56,59,1),(76,40,3)),
        "gc cw ws sh he ea ac eb"),
    "ornn": TrailPlan("mesa","回火炉坪",
        ((-69,38,0),(-21,32,3),(-40,-18,7),(28,14,6),(55,-42,14),(3,-61,10),(-69,-55,7),(71,52,4)),
        "gc cw wa ws sh ce eb eh"),
    "zyra": TrailPlan("petals","棘冠花丘",
        ((-22,-67,0),(1,-9,2),(-61,-21,1),(56,-31,3),(28,54,5),(-36,53,3),(-72,25,2),(72,17,3)),
        "gc cw wa as sh ce eb bh cs"),
    "thresh": TrailPlan("crescent","残钟渡口",
        ((-69,-27,0),(-27,8,1),(-54,58,2),(0,-44,3),(60,-12,8),(48,46,4),(0,67,2),(-26,-64,1)),
        "gc cw wa as sh he eb bg"),
    "ezreal": TrailPlan("canyon","断柱探方",
        ((-65,44,0),(-28,-5,1),(-54,-53,3),(23,30,2),(58,-41,7),(11,-67,4),(-15,67,1),(72,16,3)),
        "gc cw ws sh hb be ea ag ce"),
}

KEYS = "gcwehsab"
RADII = {"g":(43,32),"c":(51,45),"w":(41,42),"e":(42,41),"h":(58,49),"s":(44,39),
         "a":(36,31),"b":(37,32),"u":(39,36),"v":(40,34)}
ORIGIN = 136
TILE = 16
HEIGHT = 104
DIRECTIONS = ("north","east","south","west")


def turn(x,z,n):
    return ((x,z),(-z,x),(-x,-z),(z,-x))[n]


@lru_cache(maxsize=None)
def facing(props,rotation):
    rotated={}
    for key,value in props:
        if key in DIRECTIONS:
            key=DIRECTIONS[(DIRECTIONS.index(key)+rotation)%4]
        if key=="facing" and value in DIRECTIONS:
            value=DIRECTIONS[(DIRECTIONS.index(value)+rotation)%4]
        elif key=="axis" and rotation%2 and value in ("x","z"):
            value="z" if value=="x" else "x"
        elif key=="shape" and rotation%2 and value in ("north_south","east_west"):
            value="east_west" if value=="north_south" else "north_south"
        elif key=="rotation":
            value=str((int(value)+rotation*4)%16)
        rotated[key]=value
    return tuple(sorted(rotated.items()))


@dataclass(frozen=True)
class Stop:
    x:int
    z:int
    rise:int
    rotation:int

    def point(self,dx,dz):
        u,v=turn(dx,dz,self.rotation)
        return self.x+u,self.z+v


def direction(dx,dz):
    return (1 if dx>0 else 3) if abs(dx)>abs(dz) else (2 if dz>0 else 0)


def stops(plan):
    # Fit the authored valleys to the full block lattice. Give the projecting wings
    # of the residence their own setback, independent of its compass orientation.
    xs,zs,_=zip(*plan.nodes)
    def spread(value,axis):
        return round((value-min(axis))*202/(max(axis)-min(axis)))-101
    positions={key:(spread(x,xs),spread(z,zs),h) for key,(x,z,h) in zip(KEYS,plan.nodes)}
    links=plan.links.split()
    result={}
    for key,(x,z,h) in positions.items():
        edge=next(edge for edge in links if key in edge)
        other=edge.replace(key,"")
        tx,tz,_=positions[other]
        dx,dz=tx-x,tz-z
        if key=="g": dx,dz=-dx,-dz
        rotation=direction(dx,dz)
        if key=="h":
            rx,rz=(40,54) if rotation%2 else (54,40)
            x=max(-134+rx,min(134-rx,x));z=max(-134+rz,min(134-rz,z))
        result[key]=Stop(x,z,h,rotation)
    # Select two open shoulders for the outer streets, respecting the rotated building
    # footprints. Each joins two different places, making a circuit through the town.
    bounds={"g":(22,14),"c":(17,17),"w":(25,17),"e":(25,17),"h":(53,39),
            "s":(18,18),"a":(11,11),"b":(11,11),"u":(17,17)}
    for key in "uv":
        best=None
        for x in range(-105,106,7):
            for z in range(-105,106,7):
                if max(abs(x),abs(z))<77:continue
                gaps=[]
                for existing,n in result.items():
                    rx,rz=bounds[existing]
                    if n.rotation%2:rx,rz=rz,rx
                    gaps.append(math.hypot(max(0,abs(x-n.x)-rx-18),max(0,abs(z-n.z)-rz-18)))
                score=min(gaps)-.08*abs(math.hypot(x,z)-113)
                if best is None or score>best[0]:best=(score,x,z)
        _,x,z=best
        near=sorted((n for k,n in result.items() if k in KEYS),key=lambda n:math.hypot(n.x-x,n.z-z))
        result[key]=Stop(x,z,(near[0].rise+near[1].rise)//2,direction(near[0].x-x,near[0].z-z))
    return result


def streets(plan,points):
    links=plan.links.split()
    for key in "uv":
        node=points[key]
        near=sorted(KEYS,key=lambda k:math.hypot(points[k].x-node.x,points[k].z-node.z))
        links.extend(key+k for k in near[:2])
    return links


def pond(s,p,cx,cz,rx,rz,phase=0):
    for dx in range(-rx-2,rx+3):
        for dz in range(-rz-2,rz+3):
            theta=math.atan2(dz/rz,dx/rx)
            edge=1+.12*math.sin(3*theta+phase)+.07*math.cos(5*theta-phase)
            dist=math.hypot(dx/rx,dz/rz)
            if dist<edge:
                s.block(cx+dx,0,cz+dz,"clay" if (dx+dz)%5 else p.light)
                s.block(cx+dx,1,cz+dz,"water")
            elif dist<edge+.18:
                s.block(cx+dx,1,cz+dz,"gravel" if (dx-dz)%4 else p.trim)


def lookout(s,p,cx,cz,h):
    s.frame(cx-3,cz-3,cx+3,cz+3,h,p.post)
    s.fill(cx-4,h,cz-4,cx+4,h,cz+4,p.wall)
    s.rim(cx-4,h+1,cz-4,cx+4,cz+4,p.roof+"_slab")
    s.fill(cx-3,2,cz-3,cx-3,h,cz-3,p.post)
    s.fill(cx-3,2,cz-4,cx-3,h,cz-4,"ladder",facing="north")
    s.block(cx-3,h+1,cz-4,"air")
    s.block(cx,h+1,cz,p.light)


def scenery(s,p,hero):
    # The paths meet these clearings on the north side, around (50, 35).
    if hero in ("ahri","yasuo","nami","diana"):
        pond(s,p,50,52,15,10,{"ahri":.4,"yasuo":1.9,"nami":2.6,"diana":4.5}[hero])
        deck="warped_planks" if hero=="nami" else "cherry_planks" if hero=="ahri" else p.path
        for z in range(36,67):
            cx=50+round(2.7*math.sin((z-36)*math.pi/23))
            s.fill(cx-2,1,z,cx+2,1,z,deck)
            if z in (41,48,55,62):
                s.block(cx+3,1,z,p.post);s.post(cx+3,z,3,p.post);s.block(cx+3,4,z,p.light)
        if hero=="nami":
            lookout(s,p,39,45,10);lookout(s,p,61,59,7)
        elif hero=="ahri":
            for x,z in ((38,44),(62,56),(41,63)): estates.tree(s,x,z,"cherry")
        elif hero=="yasuo":
            for x,z,h in ((37,43,9),(39,45,6),(62,55,8),(60,57,11),(40,61,7)):
                s.post(x,z,h,"bamboo_block")
        else:
            for dx in range(-6,7):
                for dy in range(-6,7):
                    if dx*dx+dy*dy<31 and (dx-2)**2+(dy-2)**2>20:
                        s.block(50+dx,9+dy,64,"smooth_quartz")
            s.post(48,64,6,p.post)
    elif hero in ("lux","leona"):
        for x in range(34,67):
            for z in range(36,66):
                r=math.hypot(x-50,z-51)
                if abs(r-12)<.7 or abs(r-7)<.65:
                    s.block(x,1,z,p.trim)
        if hero=="lux":
            for x,z,step in ((39,44,1),(61,51,-1),(45,60,1)):
                s.post(x,z,5,"quartz_pillar")
                for i in range(4):
                    s.fill(x+i*step,5+i,z,x+i*step,6+i,z+1,"cut_copper" if i<3 else "light_blue_stained_glass")
        else:
            for i in range(9):s.fill(50,2,54-i,51,10-i,54-i,"cut_sandstone")
            for i in range(12):
                t=i*math.pi/6
                s.block(50+round(12*math.cos(t)),2,51+round(12*math.sin(t)),"chiseled_sandstone")
    elif hero in ("ashe","garen"):
        lookout(s,p,40,51,12)
        if hero=="garen":
            lookout(s,p,61,55,10)
            s.fill(43,9,52,59,9,53,"stone_bricks")
            for x in (45,56):s.fill(x,5,52,x+1,8,52,"blue_wool")
        else:
            for x,z in ((59,45),(62,51),(55,62)):estates.tree(s,x,z,"pines")
            s.block(51,2,55,"fletching_table")
    elif hero=="sona":
        for r in (7,11,15):
            for n in range(-6,7):
                t=n*.17
                x,z=50+round(math.sin(t)*r),44+round(math.cos(t)*r)
                if abs(x-50)>1:s.block(x,2+(r-7)//4,z,"birch_stairs",facing="south")
                if r>7 and abs(x-50)>1:s.fill(x,2,z,x,1+(r-7)//4,z,"cherry_planks")
        for x in range(44,57,2):s.block(x,2,42,"note_block",note=str(x-39))
        s.block(57,2,43,"jukebox")
    elif hero=="vi":
        for dx in (-5,3):
            s.fill(50+dx,1,35,50+dx,1,65,"polished_andesite")
            for z in range(35,66):s.block(50+dx,2,z,"rail",shape="north_south")
        s.frame(37,46,62,59,10,"cut_copper")
        s.fill(37,11,51,62,11,52,"copper_grate")
        s.fill(45,7,51,45,10,51,"chain");s.block(45,6,51,"iron_block")
        for x in (39,59):s.block(x,2,61,"barrel",facing="up")
    elif hero=="ornn":
        for dx in range(-13,14):
            for dz in range(-13,14):
                r=math.hypot(dx,dz)
                if 5<r<8 or 10<r<11:
                    s.block(50+dx,0,51+dz,"shroomlight");s.block(50+dx,1,51+dz,"orange_stained_glass")
        for x,z,h in ((40,55,10),(57,58,15)):
            s.fill(x-1,2,z-1,x+1,h,z+1,"polished_blackstone_bricks")
            s.rim(x-2,h,z-2,x+2,z+2,"chiseled_polished_blackstone")
            s.block(x,h+1,z,"magma_block");s.block(x,2,z-3,"blast_furnace",facing="north")
        s.block(49,2,50,"anvil")
    elif hero=="zyra":
        for i in range(7):
            t=2*math.pi*i/7;x,z=50+round(12*math.cos(t)),51+round(10*math.sin(t))
            s.post(x,z,5,"mangrove_log")
            s.fill(x-2,6,z-2,x+2,6,z+2,"flowering_azalea_leaves",persistent="true")
            for dx,dz in ((-2,1),(1,2),(2,-1)):s.block(x+dx,2,z+dz,"flowering_azalea")
        s.frame(47,48,53,56,8,"mangrove_log");s.hip(45,46,55,58,9,"mangrove",3)
    elif hero=="thresh":
        for i in range(9):
            t=-1+i*.53;x,z=50+round(13*math.cos(t)),51+round(11*math.sin(t));h=5+i%3
            s.post(x,z,h,"polished_basalt");s.fill(x-1,h,z,x+1,h,z,"dark_oak_log",axis="x")
            s.block(x+1,h-1,z,"soul_lantern",hanging="true")
        s.block(48,2,53,"bell",attachment="floor",facing="north")
    else:
        estates.quarry(s,p,52,42,11,18);lookout(s,p,39,51,8)
        for x,z in ((45,63),(61,58),(58,39)):s.block(x,2,z,"decorated_pot")


def module(key,hero,core,meeting):
    p=estates.PLANS[hero]
    if key=="c":
        return core,(core.width//2,core.depth//2),(0,-(core.depth//2)-2),(meeting[0]-core.width//2,2,meeting[1]-core.depth//2)
    if key in ("g","h"):
        s=type(core)(113,113,p.wall,p.ground,footing=6,prepare=False,centered=True)
        if key=="g":
            monuments.gate(s,p,hero)
            return s,(0,0),(0,10),(0,2,-10)
        design=monuments.HALLS[hero]
        precincts.great_hall(s,p,hero)
        return s,(0,0),(0,design.front-design.floor-4),(0,design.floor+1,design.front+4)
    if key in "uv":
        s=type(core)(45,45,p.wall,p.ground,footing=6,prepare=False,centered=True)
        (precincts.hall_block if key=="u" else precincts.market_street)(s,p,hero)
        return s,(0,0),(0,-16),(0,2,-2)
    s=type(core)(100,100,p.wall,p.ground,footing=6,prepare=False)
    pivot=(50,50)
    if key in "we":
        k=p.wings[0 if key=="w" else 1]
        estates.wing(s,p,50,36,k);portal=(0,-16);visit=(0,-1 if k=="dig" else 2,0)
        monuments.workshop_annex(s,p,k)
        if k=="survey":visit=(-5,2,-1)
    elif key=="s":
        scenery(s,p,hero);portal=(0,-17);visit=(0,2,-13)
    else:
        estates.yard(s,p,50,43,p.yards[0 if key=="a" else 3]);portal=(0,-10);visit=(0,2,-9)
    return s,pivot,portal,visit


def signed_hash(x,z,seed):
    return ((x*73856093)^(z*19349663)^(seed*83492791)) & 0xffffffff


def landforms(plan,points,seed):
    land={}
    # Narrow the banks gradually near the last native reference chunk. Keeping this
    # deformation on the terrain leaves the building bays and stairs at full scale.
    def bank(v):
        if abs(v)<=118:return v
        return (1 if v>0 else -1)*(118+round(17*math.tanh((abs(v)-118)/17)))
    for i,(key,node) in enumerate(points.items()):
        rx,rz=RADII[key]
        angle=(math.atan2(node.z,node.x)*.55+i*.39+seed*.21)
        if plan.form in ("ridge","canyon"):rx+=4;rz-=2
        if plan.form=="reef":rx-=2;rz-=1
        ca,sa=math.cos(angle),math.sin(angle)
        reach=math.ceil(max(rx,rz)*1.24)
        for x in range(node.x-reach,node.x+reach+1):
            for z in range(node.z-reach,node.z+reach+1):
                dx,dz=x-node.x,z-node.z
                u,v=(ca*dx+sa*dz)/rx,(-sa*dx+ca*dz)/rz
                a=math.atan2(v,u)
                if plan.form in ("walls","mesa","works"):
                    r=max(abs(u)*.94,abs(v)*.93,(abs(u)+abs(v))*.66)
                    edge=1+.055*math.sin(3*a+i)+.045*math.cos(5*a+seed)
                else:
                    r=math.hypot(u,v)
                    edge=1+.12*math.sin(3*a+i*.6)+.075*math.cos((6 if plan.form=="petals" else 5)*a+seed)+.04*math.sin(8*a+i)
                score=edge-r
                if score<0:continue
                pos=bank(x),bank(z)
                if score<=land.get(pos,(-1,))[0]:continue
                lift=max(0,node.rise-round(3*max(0,1-score/.25))) if node.rise>2 else node.rise
                land[pos]=(score,lift,key)
    return land


def trails(plan,points,modules,seed):
    road={}; lamps=[]
    for idx,edge in enumerate(streets(plan,points)):
        a,b=edge
        aa,bb=points[a],points[b]
        x0,z0=aa.point(*modules[a][2]);x3,z3=bb.point(*modules[b][2])
        dist=math.hypot(x3-x0,z3-z0)
        if dist<1:continue
        nx,nz=(z0-z3)/dist,(x3-x0)/dist
        bend=(1 if (seed+idx)%2 else -1)*min(dist*.25,10+(idx*3+seed)%11)
        ad=turn(0,1 if a=="g" else -1,aa.rotation);bd=turn(0,1 if b=="g" else -1,bb.rotation)
        reach=min(dist*.32,14)
        x1,z1=x0+ad[0]*reach+nx*bend,z0+ad[1]*reach+nz*bend
        x2,z2=x3+bd[0]*reach+nx*bend,z3+bd[1]*reach+nz*bend
        steps=max(24,math.ceil((dist+2*abs(bend)+reach)*1.8))
        for j in range(steps+1):
            t=j/steps;u=1-t
            x=u**3*x0+3*u*u*t*x1+3*u*t*t*x2+t**3*x3
            z=u**3*z0+3*u*u*t*z1+3*u*t*t*z2+t**3*z3
            ramp=t*t*(3-2*t)
            half=round(2*(aa.rise+(bb.rise-aa.rise)*ramp))
            width=(5.4 if "c" in edge or "g" in edge or "h" in edge else 3.5)+.4*math.sin(t*7+idx)
            verge=1.6 if plan.form=="reef" else 3.6+1.2*math.sin(t*8+idx+seed)
            for xx in range(math.floor(x-width-verge),math.ceil(x+width+verge)+1):
                for zz in range(math.floor(z-width-verge),math.ceil(z+width+verge)+1):
                    d=math.hypot(xx-x,zz-z)-width
                    if d<=verge and d<road.get((xx,zz),(99,))[0]:road[xx,zz]=(d,half)
            if j in (steps//3,2*steps//3):
                tangent_x=3*u*u*(x1-x0)+6*u*t*(x2-x1)+3*t*t*(x3-x2)
                tangent_z=3*u*u*(z1-z0)+6*u*t*(z2-z1)+3*t*t*(z3-z2)
                length=math.hypot(tangent_x,tangent_z) or 1
                side=(1 if j==steps//3 else -1)*(width+1.4)
                lamps.append((round(x-side*tangent_z/length),round(z+side*tangent_x/length)))
    return road,lamps


@dataclass
class District:
    canvas: object
    ground: dict
    survey: list
    piers: list
    entry: tuple
    mentor: tuple
    visits: list
    sign: tuple


def scatter(canvas,hero,p,land,ground,reserved,road,seed):
    """Place small groups in the clearings, away from doorways and paths."""
    rng=random.Random(seed*137)
    occupied=set(reserved)
    occupied.update(pos for pos,(edge,_) in road.items() if edge<1)
    options=sorted(land)
    rng.shuffle(options)
    count=0
    for x,z in options:
        if count>=116:break
        if land[x,z][0]<.08 or (x,z) not in ground:continue
        radius=rng.choice((3,4,5))
        ring={(x+dx,z+dz) for dx in range(-radius,radius+1) for dz in range(-radius,radius+1)}
        if not ring.issubset(ground) or not ring.isdisjoint(occupied):continue
        h=ground[x,z]
        prop=type(canvas)(15,15,p.wall,p.ground,prepare=False)
        if hero in ("ahri","sona","ashe","garen","zyra") and radius>=4:
            estates.tree(prop,7,7,"cherry" if hero in ("ahri","sona","zyra") else "pines")
            if hero=="zyra":
                prop.blocks={pos:("flowering_azalea_leaves",props,tag) if n=="cherry_leaves" else
                             ("mangrove_log",props,tag) if n=="cherry_log" else (n,props,tag)
                             for pos,(n,props,tag) in prop.blocks.items()}
        elif hero=="yasuo":
            for dx,dz in ((-1,1),(0,-1),(2,0),(1,2)):
                prop.post(7+dx,7+dz,rng.randrange(4,11),"bamboo_block")
        elif hero in ("nami","lux","leona","diana","thresh"):
            stone={"nami":"prismarine","lux":"calcite","leona":"cut_sandstone","diana":"tuff","thresh":"basalt"}[hero]
            for dx,dz in ((-1,0),(0,0),(1,1),(2,0)):
                prop.post(7+dx,7+dz,rng.randrange(2,5),stone)
            if count%3==0:prop.block(7,5,7,p.light);prop.block(7,4,7,stone)
        elif hero in ("ornn","vi","ezreal"):
            mat={"ornn":"blackstone","vi":"tuff","ezreal":"sandstone"}[hero]
            for i in range(rng.randrange(3,7)):
                dx,dz=rng.randrange(-2,3),rng.randrange(-2,3)
                prop.post(7+dx,7+dz,rng.randrange(2,5),mat)
            if hero=="ornn" and count%3==0:
                prop.block(7,2,8,"deepslate_copper_ore")
                prop.block(7,3,8,"raw_copper_block")
        else:
            flower={"ahri":"allium","sona":"azure_bluet","ashe":"fern","garen":"cornflower","zyra":"flowering_azalea"}[hero]
            for dx,dz in ((-1,0),(0,1),(1,-2),(2,1)):
                prop.block(7+dx,2,7+dz,flower)
        for (u,y,v),state in prop.blocks.items():
            xx,zz=x+u-7,z+v-7
            # The bottom of a boulder or clump of flowers follows the local slope.
            lift=ground[xx,zz] if radius<=3 else h
            if y==2 and lift>ground[xx,zz]:
                for i in range(2+ground[xx,zz],2+lift):
                    canvas.blocks[xx+ORIGIN,i,zz+ORIGIN]=(p.ground,(),None)
            canvas.blocks[xx+ORIGIN,y+lift,zz+ORIGIN]=state
        occupied.update(ring)
        count+=1


def build(hero,name,core,meeting,stone):
    plan=TRAILS[hero];p=estates.PLANS[hero]
    seed=list(TRAILS).index(hero)+1
    points=stops(plan)
    modules={key:module(key,hero,core,meeting) for key in points}
    land=landforms(plan,points,seed)
    road,lamps=trails(plan,points,modules,seed)
    pads={};reserved=set()
    for key,node in points.items():
        piece,(px,pz),_,_=modules[key]
        xs=[x-px for x,y,z in piece.blocks];zs=[z-pz for x,y,z in piece.blocks]
        for dx in range(min(xs)-1,max(xs)+2):
            for dz in range(min(zs)-1,max(zs)+2):
                pos=node.point(dx,dz)
                pads[pos]=node.rise
                land.setdefault(pos,(.35,node.rise,key))
                reserved.add(pos)
        if key in ("g","s","h"):
            # Level the entry and the scenic landing so approach slabs terminate before the door.
            if key=="h":
                start=modules[key][2][1]-2
                end=monuments.HALLS[hero].front
            else:start,end=(-17,13) if key=="g" else (-18,-10)
            for dx in range(-3,4):
                for dz in range(start,end):
                    pos=node.point(dx,dz)
                    road[pos]=(-2,node.rise*2);pads[pos]=node.rise;reserved.add(pos)
    canvas=type(core)(2*ORIGIN+1,2*ORIGIN+1,p.wall,p.ground,footing=6,prepare=False)
    ground={};piers=[];bridges=[]
    var={
        "ahri":"moss_block","lux":"moss_block","ashe":"coarse_dirt","garen":"coarse_dirt",
        "yasuo":"moss_block","leona":"sandstone","diana":"grass_block","nami":"prismarine_bricks",
        "sona":"moss_block","vi":"tuff","ornn":"tuff","zyra":"mud","thresh":"soul_sand","ezreal":"brown_terracotta",
    }[hero]
    slab={"nami":"warped_slab","yasuo":"bamboo_mosaic_slab","ashe":"spruce_slab",
          "sona":"birch_slab","zyra":"mud_brick_slab","ornn":"polished_blackstone_brick_slab",
          "vi":"polished_tuff_slab","leona":"cut_sandstone_slab","ezreal":"cut_sandstone_slab",
          "diana":"polished_deepslate_slab","thresh":"polished_deepslate_slab","lux":"smooth_quartz_slab",
          "ahri":"polished_andesite_slab","garen":"stone_brick_slab"}[hero]
    soil="dirt" if p.ground in ("grass_block","podzol","moss_block") else stone
    for x,z in sorted(land.keys()|road.keys()):
        edge,half=road.get((x,z),(99,0))
        bridge=hero=="nami" and (x,z) not in land
        if bridge and edge>0:continue
        outer_rise=max(0,half//2-max(0,math.floor(edge*.75)))
        strength,base,_=land.get((x,z),(0,outer_rise,None))
        if (x,z) in pads:half=2*pads[x,z]
        elif edge>1.6:half=base*2
        elif edge>0:half=round(half+(2*base-half)*edge/1.6)
        rise=half//2
        ground[x,z]=rise
        u,v=x+ORIGIN,z+ORIGIN
        assert -8<=(x+8)//TILE<=8 and -8<=(z+8)//TILE<=8,(hero,x,z)
        texture=signed_hash(x,z,seed)%17
        patch=math.sin(.27*x+.09*z+seed)+.7*math.cos(.21*z-.1*x)
        if edge<=0:
            accent={"ahri":"andesite","ornn":"polished_basalt","ezreal":"smooth_sandstone","garen":"cracked_stone_bricks"}.get(hero,p.path)
            surface=accent if texture==2 else p.path
        elif hero=="nami" and strength<.27 and patch>-.25:
            surface="smooth_sandstone" if patch>.32 else "calcite"
        else:surface=var if patch>.62 and texture<15 else p.ground
        if not bridge:
            # Rock faces support the sloping rim, including the exposed side of a headland.
            bottom=-5 if strength<.19 or (x%8==0 and z%8==0) else -1
            for y in range(bottom,1+rise):
                canvas.blocks[u,y,v]=(stone if y<rise-1 or strength<.12 else soil,(),None)
        else:bridges.append((x,z))
        canvas.blocks[u,1+rise,v]=(surface,(),None)
        if half%2 and edge<=0:
            canvas.blocks[u,2+rise,v]=(slab,(),None)
        if hero=="nami" and not bridge and x%12==3 and z%12==5:
            piers.append([x,-1,z])
    # Use a staggered series of piles on narrow stretches of deck across open water.
    piles=set()
    for x,z in bridges:
        cell=(x//6,z//6)
        if cell not in piles:
            piles.add(cell);piers.append([x,ground[x,z],z])
    scatter(canvas,hero,p,land,ground,reserved,road,seed)
    for x,z in lamps:
        if (x,z) not in ground or (x,z) in reserved or road.get((x,z),(99,))[0]<.2:continue
        h=ground[x,z]
        for y in (2,3,4):canvas.block(x+ORIGIN,y+h,z+ORIGIN,p.post)
        canvas.block(x+ORIGIN,5+h,z+ORIGIN,p.light)
    locations={}
    for key,node in points.items():
        piece,(px,pz),portal,(dx,y0,dz)=modules[key]
        for (x,y,z),(block,props,tag) in piece.blocks.items():
            xx,zz=node.point(x-px,z-pz)
            canvas.blocks[ORIGIN+xx,node.rise+y,ORIGIN+zz]=(block,facing(props,node.rotation),tag)
        xx,zz=node.point(dx,dz)
        locations[key]=(xx,node.rise+y0,zz)
        if key in "gcwehs":
            xx,zz=node.point(-4,-6) if key=="g" else node.point(portal[0]-4,portal[1]-1)
            if (xx,zz) not in ground:continue
            label={"g":name,"c":"导师庭院","w":p.names[0],"e":p.names[1],"h":p.names[2],"s":plan.scene}[key]
            lines=[label,"沿主径可达导师庭院"] if key=="g" else [label]
            plaque=type(core)(1,1,p.wall,p.ground,prepare=False)
            plaque.sign(0,0,lines)
            n,props,data=plaque.blocks[0,2,0]
            sign_y=2+ground[xx,zz]
            canvas.blocks[xx+ORIGIN,sign_y,zz+ORIGIN]=(n,facing(props,node.rotation),data)
            if key=="g":entry_sign=(xx,sign_y,zz)
    x,y,z=locations["c"]
    canvas.inhabit(ORIGIN+x,y,ORIGIN+z,"runeterra:"+hero,Invulnerable=Byte(1),Health=Float(40))
    canvas.entities[0]["nbt"]["Rotation"][0]=Float((180+90*points["c"].rotation)%360)
    assert all(canvas.blocks.get((ORIGIN+x,dy,ORIGIN+z),("air",))[0]=="air" for dy in (y,y+1)),hero
    survey=[[16*round(node.x/16),node.rise,16*round(node.z/16)] for node in points.values()]
    visits=[locations[k] for k in "wehsuv"]
    for dx,dy,dz in [monuments.HALLS[hero].overlook(),monuments.INTERIORS[hero],*precincts.wing_stops(hero)]:
        ux,uz=points["h"].point(dx,dz)
        visits.append((ux,dy+points["h"].rise,uz))
    return District(canvas,ground,survey,piers,locations["g"],locations["c"],visits,entry_sign)


def export_sections(layout,canvas,ground,origin,height,write):
    cx,cz=origin
    groups={};columns={};peaks={}
    for x,z in ground:
        tile=((x+8)//TILE,(z+8)//TILE)
        columns.setdefault(tile,[]).append((x,z))
    for (u,y,v),state in canvas.blocks.items():
        x,z=u-cx,v-cz
        assert (x,z) in ground and 0<=y+6<height,(layout,x,y,z)
        tile=((x+8)//TILE,(z+8)//TILE)
        groups.setdefault(tile,{})[x,y,z]=state
        peaks[x,z]=max(peaks.get((x,z),0),y)
    occupants={}
    for entity in canvas.entities:
        x,_,z=map(int,entity["blockPos"])
        occupants.setdefault(((x-cx+8)//TILE,(z-cz+8)//TILE),[]).append(entity)
    sections=[]
    for tile in sorted(columns,key=lambda a:(a[1],a[0])):
        cols=columns[tile];records=groups.pop(tile)
        left=min(x for x,z in cols);top=min(z for x,z in cols)
        w=max(x for x,z in cols)-left+1;d=max(z for x,z in cols)-top+1
        entities=[]
        for source in occupants.pop(tile,[]):
            resident=copy.deepcopy(source)
            ex,ey,ez=map(float,source["pos"]);mx,my,mz=map(int,source["blockPos"])
            local=List[Double]([ex-cx-left,ey+6-canvas.footing,ez-cz-top])
            resident["pos"]=resident["nbt"]["Pos"]=local
            resident["blockPos"]=List[Int]([mx-cx-left,my+6-canvas.footing,mz-cz-top])
            entities.append(resident)
        for x,z in cols:
            rise=ground[x,z]
            for y in range(2+rise,min(height-6,max(peaks[x,z]+2,13,rise+6))):
                records.setdefault((x,y,z),("air",(),None))
        packed=(((x-left,y+6,z-top),state) for (x,y,z),state in records.items())
        write(f"{layout}/{left}_{top}",[w,height,d],packed,entities)
        sections.append(dict(x=left,z=top,width=w,depth=d))
    assert not occupants
    return sections
