"""Full-scale halls drawn on a local block grid. Entrances face local north."""
import copy
from dataclasses import dataclass
import math
from nbtlib import Compound, Double, Int, List, String


@dataclass(frozen=True)
class Hall:
    half_width: int
    front: int
    back: int
    floor: int
    stair_x: int
    climb: int

    def overlook(self):
        return self.stair_x, self.floor+self.climb+1, self.front+8+self.climb+2


HALLS={
    "ahri":Hall(32,-24,24,4,-28,10), "lux":Hall(29,-25,26,4,25,12),
    "ashe":Hall(30,-25,27,4,-25,10), "garen":Hall(32,-26,25,5,27,14),
    "yasuo":Hall(32,-23,25,4,-27,11), "leona":Hall(32,-26,25,5,27,13),
    "diana":Hall(30,-24,26,4,-26,11), "nami":Hall(31,-27,27,3,26,13),
    "sona":Hall(32,-26,23,3,-28,10), "vi":Hall(32,-25,24,4,28,12),
    "ornn":Hall(33,-26,25,5,-29,14), "zyra":Hall(32,-24,25,4,28,12),
    "thresh":Hall(29,-25,24,4,-25,15), "ezreal":Hall(32,-26,24,3,27,11),
}


def column(s,x,z,bottom,top,shaft,cap,r=1):
    s.fill(x-r,bottom,z-r,x+r,top,z+r,shaft)
    for y in (bottom,bottom+1,top-1):
        s.fill(x-r-1,y,z-r-1,x+r+1,y,z+r+1,cap)


def line(s,start,end,material,r=0):
    """Connected stepped line, for braces, dome ribs and roof crests."""
    dx,dy,dz=(b-a for a,b in zip(start,end))
    steps=max(abs(dx),abs(dy),abs(dz),1)
    last=None
    for i in range(steps+1):
        x,y,z=(int(round(a+d*i/steps)) for a,d in zip(start,(dx,dy,dz)))
        if last is not None and last!=(x,y,z):
            lx,ly,lz=last
            s.fill(min(lx,x)-r,min(ly,y),min(lz,z)-r,max(lx,x)+r,max(ly,y),max(lz,z)+r,material)
        else:s.fill(x-r,y,z-r,x+r,y,z+r,material)
        last=x,y,z


def arch(s,x,z,span,bottom,spring,crown,depth,stone,trim):
    """An open voussoir arch. The width is the distance from center to pier."""
    for side in (-1,1):
        column(s,x+side*span,z+depth//2,bottom,spring+1,stone,trim)
    prior=spring
    for dx in range(-span,span+1):
        y=spring+round((crown-spring)*math.sqrt(max(0,1-(dx/span)**2)))
        low=min(y,prior) if dx<=0 else y
        high=y if dx<=0 else max(y,prior)
        s.fill(x+dx,low,z,x+dx,high+2,z+depth-1,stone)
        s.block(x+dx,high+2,z,trim)
        prior=y
    s.fill(x-1,crown,z-1,x+1,crown+3,z+depth-1,trim)


def stepped_roof(s,cx,cz,half,depth,y,rows,wood,edge):
    """Swept hipped eaves with raised corners, brackets and a stepped tile profile."""
    for x in range(-half,half+1):
        for z in range(-depth,depth+1):
            ix,iz=half-abs(x),depth-abs(z)
            row=min(ix,iz)
            if row>rows:continue
            lip=max(0,3-max(ix,iz)//2) if row<3 else 0
            top=y+round(.60*row+.034*row*row)+lip
            side=("west" if x>0 else "east") if ix<iz else ("north" if z>0 else "south")
            s.block(cx+x,top-1,cz+z,edge if row in (0,rows) else wood+"_planks" if wood=="cherry" else edge)
            s.block(cx+x,top,cz+z,wood+"_stairs",facing=side)
    rim_height=y+round(.60*rows+.034*rows*rows)
    s.fill(cx-half+rows+1,rim_height,cz-depth+rows+1,cx+half-rows-1,rim_height,cz+depth-rows-1,wood+"_slab")
    for x in (-half,half):
        for z in (-depth,depth):
            s.block(cx+x,y+4,cz+z,edge)
    return rim_height


def terrace(s,p,d):
    w=d.half_width
    for z in range(d.front,d.back+1):
        cut=max(0,4-min(z-d.front,d.back-z))
        s.fill(-w+cut,1,z,w-cut,d.floor-1,z,p.wall)
        s.fill(-w+cut,d.floor,z,w-cut,d.floor,z,p.path)
        for x in (-w+cut,w-cut):
            s.block(x,d.floor,z,p.trim)
    for z in (d.front,d.back):s.fill(-w+5,d.floor,z,w-5,d.floor,z,p.trim)
    for step in range(d.floor-1):
        z=d.front-d.floor+1+step
        s.fill(-6,1,z,6,step+1,z,p.wall)
        s.fill(-6,step+2,z,6,step+2,z,p.roof+"_stairs",facing="south")
        for x in (-7,7):s.block(x,step+2,z,p.trim)


def gallery(s,p,d):
    x,y,z=d.stair_x,d.floor,d.front+8
    for k in range(d.climb):
        top=y+k+1
        s.fill(x-2,y,z+k,x+2,top-1,z+k,p.wall)
        s.fill(x-2,top,z+k,x+2,top,z+k,p.roof+"_stairs",facing="south")
        s.fill(x-2,top+1,z+k,x+2,top+3,z+k,"air")
        for side in (-3,3):
            s.fill(x+side,y,z+k,x+side,top,z+k,p.wall)
            s.block(x+side,top+1,z+k,p.roof+"_slab")
    landing=z+d.climb;top=y+d.climb
    outer=x-3 if x<0 else x+3
    inner=x+6 if x<0 else x-6
    a,b=sorted((outer,inner))
    s.fill(a,top-1,landing,b,top,landing+6,p.path)
    s.fill(a+1,top+1,landing,b-1,top+3,landing+5,"air")
    for xx in (a,b):
        for zz in (landing,landing+6):column(s,xx,zz,y+1,top-1,p.post,p.trim,0)
    s.fill(a,top+1,landing+6,b,top+1,landing+6,p.roof+"_slab")
    s.fill(outer,top+1,landing,outer,top+1,landing+6,p.roof+"_slab")
    for xx in (a,b):s.block(xx,top+2,landing+6,p.light)


def timbers(s,p,cx,cz,half,depth,base,ceiling):
    for x in (cx-half,cx+half):
        for z in (cz-depth,cz,cz+depth):
            column(s,x,z,base,ceiling,p.post,p.wall)
            for dx in (-2,2):s.fill(x+dx,ceiling-2,z-1,x+dx,ceiling,z+1,p.post)
        s.fill(x-1,ceiling,cz-depth-1,x+1,ceiling+1,cz+depth+1,p.post)
    for z in (cz-depth,cz+depth):
        s.fill(cx-half-2,ceiling,z-1,cx+half+2,ceiling+1,z+1,p.wall)
    # The front stays open. White infill and exposed timber divide the rear into bays.
    for x in range(cx-half+2,cx+half-1):
        s.fill(x,base,cz+depth,x,ceiling-2,cz+depth,"white_terracotta")
        if (x-cx)%6==0:s.fill(x,base,cz+depth-1,x,ceiling-1,cz+depth-1,p.post)
        elif (x-cx)%6 in (2,3,4):s.fill(x,base+3,cz+depth-1,x,base+5,cz+depth-1,"tinted_glass")


def shrine(s,p,d):
    timbers(s,p,0,2,20,13,d.floor+1,15)
    stepped_roof(s,0,2,25,18,17,6,"dark_prismarine","stripped_dark_oak_log")
    timbers(s,p,0,4,13,9,22,28)
    stepped_roof(s,0,4,18,13,30,5,"dark_prismarine","stripped_mangrove_log")
    timbers(s,p,0,5,7,5,33,38)
    stepped_roof(s,0,5,12,9,40,6,"dark_prismarine","stripped_dark_oak_log")
    s.fill(-4,46,5,4,47,5,"cherry_planks")
    for x in (-5,5):
        s.fill(x,47,5,x,49,5,"gold_block")
        s.block(x,50,5,"ochre_froglight")
    for x in (-14,-8,8,14):
        s.fill(x,10,-11,x,14,-11,"chain")
        s.block(x,9,-11,"lantern",hanging="true")
    for x in (-12,12):
        s.fill(x-1,d.floor+1,10,x+1,d.floor+2,12,"cherry_planks")
        s.block(x,d.floor+3,11,"flower_pot")
    s.fill(-5,d.floor,6,5,d.floor,12,"smooth_quartz")
    s.rim(-6,d.floor,5,6,13,"pink_terracotta")
    # Shoji bays flank the open worship hall. Each bay has a timber sill and individual mullions.
    for side in (-1,1):
        for x in range(5,19):
            xx=side*x
            s.fill(xx,5,-9,xx,13,-9,"white_terracotta")
            if x%6==0:s.fill(xx,5,-10,xx,14,-10,"stripped_mangrove_log")
            else:
                s.fill(xx,8,-10,xx,11,-10,"white_stained_glass")
                if x%3==0:s.fill(xx,8,-11,xx,11,-11,"cherry_fence")
        s.fill(side*5,12,-11,side*5,15,-9,"stripped_mangrove_log")
        for z in (-12,0,13):
            s.fill(side*20-2,12,z-1,side*20+2,13,z+1,"cherry_planks")
        for x,z in ((side*15,-18),(side*23,15)):
            s.fill(x-1,5,z-1,x+1,6,z+1,"smooth_quartz")
            s.block(x,7,z,"stripped_mangrove_log");s.block(x,8,z,"ochre_froglight")
            s.fill(x-1,9,z-1,x+1,9,z+1,"dark_prismarine_slab")
    s.fill(-5,13,-10,5,14,-9,"stripped_dark_oak_log",axis="x")
    s.fill(-2,14,-11,2,15,-11,"yellow_terracotta")
    for cx,cz,r,zz,y in ((0,2,21,14,15),(0,4,14,10,28),(0,5,8,6,38)):
        for x in range(cx-r,cx+r+1,4):
            for z in (cz-zz,cz+zz):s.fill(x-1,y-1,z,x+1,y,z,"stripped_mangrove_log",axis="x")
    timbers(s,p,0,5,5,4,45,53)
    stepped_roof(s,0,5,10,8,55,5,"dark_prismarine","stripped_mangrove_log")
    s.fill(-2,60,5,2,61,5,"dark_prismarine")
    for x in (-3,3):
        line(s,(x,61,5),(x+(1 if x>0 else -1),64,5),"gold_block")
    s.block(0,62,5,"ochre_froglight")


def windhall(s,p,d):
    timbers(s,p,-3,0,15,13,d.floor+1,17)
    stepped_roof(s,-3,0,21,17,19,8,"warped","stripped_dark_oak_log")
    s.rim(-14,d.floor,-9,7,10,"stripped_dark_oak_wood")
    for x in (-12,5):
        for z in (-4,6):
            s.fill(x,d.floor+1,z,x,d.floor+4,z,"stripped_spruce_log")
            s.fill(x-1,d.floor+3,z,x+1,d.floor+3,z,"stripped_spruce_log",axis="x")
    for i,(span,ceiling) in enumerate(((7,14),(6,24),(5,34),(3,42))):
        bottom=(d.floor+1,17,27,37)[i]
        timbers(s,p,17,11,span,span,bottom,ceiling)
        stepped_roof(s,17,11,span+2,span+2,ceiling+2,3,"warped","stripped_dark_oak_log")
    timbers(s,p,17,11,3,3,46,54)
    stepped_roof(s,17,11,7,6,56,4,"warped","stripped_dark_oak_log")
    s.fill(17,60,11,17,66,11,"stripped_bamboo_block")
    line(s,(12,64,11),(22,65,11),"white_wool")
    for z in (-15,15):
        s.fill(-17,11,z,10,12,z,"stripped_dark_oak_log",axis="x")
        for x in (-14,-8,4):s.fill(x,7,z,x+1,10,z,"cyan_wool")
    for x in (-13,7):
        for z in (-8,-2,4,10):
            s.fill(x,5,z,x,10,z,"bamboo_fence")
            s.block(x,11,z,"ochre_froglight")


def circular_band(s,cx,cz,r,y,mat,thick=1):
    for x in range(-r,r+1):
        for z in range(-r,r+1):
            if r-thick+.15<=math.hypot(x,z)<r+.6:s.block(cx+x,y,cz+z,mat)


def hoop(s,center,r,axes,mat):
    prev=None
    for i in range(121):
        a=math.tau*i/120
        pt=tuple(round(v+r*(math.cos(a)*u+math.sin(a)*w)) for v,u,w in zip(center,*axes))
        if prev:line(s,prev,pt,mat)
        prev=pt


def observatory(s,p,d):
    for y in range(d.floor+1,11):
        circular_band(s,0,4,19,y,"quartz_bricks",2)
    s.fill(-5,d.floor+1,-16,5,11,-11,"air")
    for i in range(12):
        angle=math.tau*i/12
        x,z=round(18*math.cos(angle)),4+round(18*math.sin(angle))
        if z<-10 and abs(x)<7:continue
        column(s,x,z,d.floor+1,21,"quartz_pillar","smooth_quartz")
    for y,mat in ((20,"smooth_quartz"),(21,"light_blue_terracotta"),(22,"cut_copper")):
        circular_band(s,0,4,19,y,mat,2)
    for i in range(8):
        a=math.tau*i/8
        x,z=round(19*math.cos(a)),4+round(19*math.sin(a))
        line(s,(x,22,z),(round(x*.87),36,4+round((z-4)*.87)),"quartz_pillar")
    column(s,0,4,d.floor+1,33,"quartz_pillar","cut_copper",2)
    s.fill(-2,33,2,2,37,6,"sea_lantern")
    for axes,mat in ((((1,0,0),(0,1,0)),"cut_copper"),(((.28,0,.96),(0,1,0)),"smooth_quartz"),(((1,0,0),(0,.43,.90)),"gold_block")):
        hoop(s,(0,37,4),21,axes,mat)
    s.block(0,59,4,"sea_lantern")
    for x in (-8,8):s.block(x,d.floor+1,-5,"cartography_table")
    for r,mat in ((21,"blue_terracotta"),(17,"polished_deepslate"),(11,"light_blue_terracotta"),(7,"cut_copper")):
        circular_band(s,0,4,r,d.floor,mat,2)
    for i in range(12):
        a=math.tau*i/12;x,z=round(18*math.cos(a)),4+round(18*math.sin(a))
        if z<-10 and abs(x)<7:continue
        for y in (9,17):s.rim(x-1,y,z-1,x+1,z+1,"cut_copper")
    for y in range(29,46):
        r=1+max(0,6-abs(y-37)*2//3)
        for x in range(-r,r+1):
            for z in range(-r,r+1):
                if abs(x)+abs(z)<=r:s.block(x,y,4+z,"sea_lantern" if abs(x)+abs(z)<r else "light_blue_stained_glass")


def sun_temple(s,p,d):
    for tier in range(4):
        w=21-3*tier;y=d.floor+1+2*tier;front=-8+3*tier
        s.fill(-w,y,front,w,y+1,21-2*tier,"cut_sandstone")
        s.rim(-w,y+1,front,w,21-2*tier,"yellow_terracotta")
        s.fill(-5,y,front-1,5,y,front-1,"sandstone_stairs",facing="south")
        s.fill(-5,y+1,front,5,y+1,front,"sandstone_stairs",facing="south")
    for x in (-19,19):
        for z in (-15,0,15):column(s,x,z,d.floor+1,20,"smooth_sandstone","chiseled_sandstone")
    for x in (-11,11):
        for layer in range(35):
            r=2 if layer<10 else 1
            s.fill(x-r,d.floor+1+layer,9-r,x+r,d.floor+1+layer,9+r,"cut_sandstone")
        s.block(x,d.floor+36,9,"gold_block")
    column(s,0,10,d.floor+8,34,"chiseled_sandstone","cut_sandstone",2)
    for dx in range(-17,18):
        for dy in range(-17,18):
            radius=math.hypot(dx,dy)
            if radius<8 or 13<radius<=16:s.fill(dx,43+dy,9,dx,43+dy,10,"gold_block" if radius>7 else "ochre_froglight")
    for i in range(16):
        a=math.tau*i/16
        line(s,(round(15*math.cos(a)),43+round(15*math.sin(a)),9),
               (round(20*math.cos(a)),43+round(20*math.sin(a)),9),"yellow_terracotta")
    for x in (-19,19):
        s.fill(x-1,13,-14,x+1,18,-14,"orange_wool")
        s.block(x,12,-14,"yellow_wool")
    for x in (-12,12):
        s.fill(x-2,6,-18,x+2,7,-14,"chiseled_sandstone")
        s.fill(x-1,8,-17,x+1,8,-15,"glowstone")


def moon_temple(s,p,d):
    s.fill(-13,d.floor-1,-10,13,d.floor-1,13,"clay")
    s.fill(-12,d.floor,-9,12,d.floor,12,"water")
    s.fill(-2,d.floor,-11,2,d.floor,16,"smooth_quartz")
    for x in (-18,18):
        for z in (-12,1,14):column(s,x,z,d.floor+1,19,"polished_basalt","smooth_quartz")
        s.fill(x-2,19,-14,x+2,20,16,"deepslate_tiles")
    for x,h in ((-13,37),(15,47)):
        for y in range(d.floor+1,h):
            r=3 if y<17 else 2 if y<24 else 1
            s.rim(x-r,y,14-r,x+r,14+r,"deepslate_bricks")
        s.fill(x,h,14,x,h+4,14,"smooth_quartz")
    for dx in range(-18,19):
        for dy in range(-18,19):
            if dx*dx+dy*dy<=18**2 and (dx-7)**2+(dy-5)**2>17**2:
                s.fill(dx,43+dy,10,dx,43+dy,11,"smooth_quartz")
    column(s,-4,10,d.floor+1,27,"polished_basalt","deepslate_tiles",1)


def tidegate(s,p,d):
    for side in (-1,1):
        x=side*12
        s.fill(x-6,d.floor-1,-20,x+6,d.floor-1,19,"prismarine_bricks")
        s.fill(x-6,d.floor,-20,x+6,d.floor,19,"water")
        s.rim(x-7,d.floor,-21,x+7,20,"dark_prismarine")
    s.fill(-3,d.floor,-23,3,d.floor,23,"warped_planks")
    s.fill(-21,d.floor,1,21,d.floor,4,"warped_planks")
    for z,span,spring,crown in ((-15,15,13,26),(0,19,21,42),(15,24,28,59)):
        arch(s,0,z,span,d.floor+1,spring,crown,3,"prismarine_bricks","dark_prismarine")
        for side in (-1,1):
            x=side*span
            line(s,(x,d.floor+1,z+6),(x-side*2,spring+3,z+1),"dark_prismarine",1)
            for i in range(0,9,2):
                s.block(x-side*i,spring+round((crown-spring)*math.sqrt(1-((span-i)/span)**2))+1,z-1,"sea_lantern")
        s.fill(-1,crown+3,z+1,1,crown+5,z+1,"oxidized_copper")
        s.block(0,crown+6,z+1,"sea_lantern")
    for x in (-23,23):
        column(s,x,20,d.floor+1,24,"prismarine_bricks","dark_prismarine")
        for k in range(6):
            s.fill(x-2+k//3,25+k,19,x+2-k//3,25+k,21,"light_blue_stained_glass")
        s.block(x,31,20,"sea_lantern")
    # Paired outer galleries carry the eye from the low water gate to the rear trident.
    for side in (-1,1):
        for z1,z2,x1,x2,h1,h2 in ((-15,0,15,19,12,20),(0,15,19,24,20,27)):
            for z in range(z1,z2+1):
                t=(z-z1)/(z2-z1);x=side*round(x1+(x2-x1)*t)
                y=round(h1+(h2-h1)*t+3*math.sin(math.pi*t))
                s.fill(x-1,y,z,x+1,y+1,z,"prismarine_bricks")
                s.block(x,y+2,z,"dark_prismarine_slab")
            x=side*round((x1+x2)/2);z=(z1+z2)//2
            column(s,x,z,d.floor+1,round((h1+h2)/2)+4,"prismarine_bricks","dark_prismarine",0)
        for z in (-20,-9,5,18):
            x=side*4
            s.fill(x,4,z,x,5,z,"prismarine_bricks");s.block(x,6,z,"sea_lantern")
        for z in range(-24,25,5):
            x=side*25
            if x!=d.stair_x:s.fill(x-1,d.floor,z,x+1,d.floor,z,"prismarine_bricks")
        line(s,(0,61,16),(side*5,64,16),"oxidized_copper")
        s.fill(side*5,64,16,side*5,68,16,"oxidized_copper")
        s.block(side*5,69,16,"sea_lantern")
    s.fill(0,64,16,0,70,16,"dark_prismarine");s.block(0,71,16,"sea_lantern")


def longhouse(s,p,d):
    for z in range(-17,22,9):
        for x in (-15,15):column(s,x,z,d.floor+1,17,"stripped_spruce_log","spruce_planks")
        line(s,(-18,18,z),(0,47,z),"stripped_spruce_wood",1)
        line(s,(18,18,z),(0,47,z),"stripped_spruce_wood",1)
        s.fill(-16,17,z,16,18,z,"stripped_spruce_log",axis="x")
    for x in range(-21,22):
        rise=round((21-abs(x))*1.52)
        top=15+rise
        s.fill(x,top-1,-21,x,top-1,24,"spruce_planks")
        s.fill(x,top,-21,x,top,24,"dark_oak_stairs",facing="east" if x<0 else "west")
        if abs(x) in (1,7,14):
            s.fill(x,top+1,-20,x,top+1,23,"snow",layers="2")
    for x in (-16,16):
        for z in range(-17,21):
            s.fill(x,d.floor+1,z,x,12,z,"spruce_planks")
            if z%8 in (2,3,4):s.fill(x,8,z,x,11,z,"light_blue_stained_glass")
    for sign,z in ((-1,-20),(1,23)):
        for side in (-1,1):
            line(s,(side*6,38,z),(0,48,z+sign*2),"stripped_dark_oak_wood")
            line(s,(0,48,z+sign*2),(-side*6,54,z+sign*4),"stripped_spruce_wood")
    for x in (-9,9):
        s.fill(x,d.floor+1,-10,x,d.floor+1,13,"spruce_stairs",facing="east" if x<0 else "west")
    s.rim(-3,d.floor,2,3,9,"cobblestone")
    for z in (4,7):s.block(0,d.floor+1,z,"campfire",lit="true")
    for x in range(-15,16):
        h=43-round(1.5*abs(x))
        for y in range(d.floor+1,h):
            if abs(x)<=4 and y<=13:continue
            s.block(x,y,-16,"stripped_spruce_log" if x%6==0 or y in (11,18) else "spruce_planks")
        if 6<abs(x)<12:s.fill(x,9,-17,x,12,-17,"light_blue_stained_glass")
    line(s,(-14,13,-17),(0,25,-17),"stripped_dark_oak_wood")
    line(s,(0,25,-17),(14,13,-17),"stripped_dark_oak_wood")
    for x in (-7,7):s.fill(x,14,-18,x+1,20,-18,"light_blue_wool")


def tower(s,x,z,r,bottom,top,wall,trim,roof=None):
    for y in range(bottom,top+1):
        for dx in range(-r,r+1):
            for dz in range(-r,r+1):
                dist=max(abs(dx),abs(dz),(abs(dx)+abs(dz))*.67)
                if r-1<dist<=r+.1:
                    if abs(dx)+abs(dz)==r and y%11 in (5,6,7):continue
                    s.block(x+dx,y,z+dz,trim if (y-bottom)%9==0 else wall)
    for dx in range(-r-1,r+2):
        for dz in range(-r-1,r+2):
            dist=max(abs(dx),abs(dz),(abs(dx)+abs(dz))*.67)
            if dist>r+1.1:continue
            s.block(x+dx,top,z+dz,trim)
            if roof:
                lift=2*(r+1-round(dist))
                s.fill(x+dx,top+max(1,lift),z+dz,x+dx,top+lift+2,z+dz,roof)
            elif dist>r-.5 and (dx+dz)%3!=0:s.fill(x+dx,top+1,z+dz,x+dx,top+2,z+dz,wall)
    if roof:s.fill(x,top+2*r+3,z,x,top+2*r+6,z,"lightning_rod")


def keep(s,p,d):
    for x in (-20,20):
        for z in (-13,16):tower(s,x,z,5,d.floor+1,29 if z<0 else 34,p.wall,p.post)
        s.fill(x-1,d.floor+1,-11,x+1,21,14,"stone_bricks")
        for z in range(-10,16,4):s.fill(x-1,22,z,x+1,24,z+1,"polished_andesite")
    arch(s,0,-14,12,d.floor+1,13,19,4,"stone_bricks","polished_diorite")
    s.fill(-19,22,-14,19,23,-12,"stone_bricks")
    for x in range(-18,19,4):s.fill(x,24,-14,x+1,25,-12,"polished_andesite")
    for x in (-15,15):
        s.fill(x-1,12,-16,x+1,20,-16,"blue_wool")
        s.block(x,11,-16,"yellow_wool")
    s.fill(-12,d.floor+1,10,12,23,11,"stone_bricks")
    s.fill(-4,d.floor+1,10,4,15,11,"air")
    s.fill(-14,24,7,14,25,20,"stone_bricks")
    for x in (-9,9):tower(s,x,14,4,25,41,p.wall,"polished_andesite","deepslate_tiles")
    tower(s,0,17,5,25,54,p.wall,"polished_diorite","deepslate_tiles")
    s.fill(0,67,17,0,71,17,"stripped_spruce_log")
    s.fill(1,69,17,7,71,17,"blue_wool");s.fill(5,68,17,7,69,17,"yellow_wool")
    for x in range(-8,9,2):s.fill(x,18,-14,x,21,-14,"iron_bars")
    for x in (-8,8):
        s.fill(x-1,6,3,x+1,6,7,"dark_oak_planks")
        s.block(x,7,5,"lantern")


def factory(s,p,d):
    for x in (-20,20):
        for z in range(-15,20):
            s.fill(x,d.floor+1,z,x,19,z,"bricks")
            if z%9 in (2,3,4,5,6):s.fill(x,9,z,x,16,z,"orange_stained_glass")
        for z in (-14,-4,6,16):column(s,x,z,d.floor+1,20,"cut_copper","polished_tuff")
    for z in (-15,18):
        s.fill(-20,17,z,20,20,z,"bricks")
        for x in (-12,12):column(s,x,z,d.floor+1,19,"bricks","cut_copper")
    for z in range(-17,20):
        saw=(z+17)%9
        y=21+saw//2
        s.fill(-21,y,z,21,y,z,"exposed_cut_copper")
        if saw==8:s.fill(-20,21,z,20,y-1,z,"light_blue_stained_glass")
    for x,z,r,h in ((-16,15,3,49),(12,14,3,62),(21,18,2,43)):
        tower(s,x,z,r,d.floor+1,h,"bricks","cut_copper")
    for x in (-10,10):
        s.fill(x-1,d.floor+1,-10,x+1,14,-8,"cut_copper")
        s.fill(x-1,14,-9,x+1,15,10,"exposed_cut_copper")
    s.fill(-10,15,1,10,16,2,"copper_grate")
    s.fill(4,10,1,4,14,1,"chain");s.fill(3,8,0,5,9,2,"iron_block")
    for x in (-8,8):
        for z in (-5,6):s.block(x,d.floor+1,z,"smithing_table")
    for side in (-1,1):
        for x in range(7,20):
            xx=side*x
            s.fill(xx,d.floor+1,-15,xx,17,-15,"bricks")
            if x%7 in (1,2,3,4,5):s.fill(xx,8,-16,xx,14,-16,"light_blue_stained_glass")
        for z in (-11,-2,7,16):
            s.fill(side*7-3,23,z,side*7+3,24,z+1,"light_blue_stained_glass")
    s.fill(-7,15,-16,7,16,-14,"cut_copper")


def forge(s,p,d):
    for z in (-14,-2,11):
        arch(s,0,z,17,d.floor+1,13,24,3,"polished_blackstone_bricks","polished_basalt")
        for side in (-1,1):
            line(s,(side*21,d.floor+1,z+1),(side*17,15,z+1),"blackstone",1)
    for x in range(-18,19):
        h=15+round(9*math.sqrt(max(0,1-(x/18)**2)))
        for z in range(-12,15):
            if abs(x)<=6 and -7<=z<=5:continue
            s.fill(x,h,z,x,h+1,z,"deepslate_tiles")
    furnaces=((-13,16,4,55),(12,14,5,68),(21,9,3,39))
    for x,z,r,h in furnaces:
        for y in range(d.floor+1,h+1):
            radius=r+1 if y in (h-8,h-7,h-1,h) else r
            s.rim(x-radius,y,z-radius,x+radius,z+radius,
                  "polished_basalt" if y%8 in (0,1) or radius>r else "polished_blackstone_bricks")
        s.fill(x-r+1,h,z-r+1,x+r-1,h,z+r-1,"magma_block")
        s.fill(x-2,d.floor+2,z-r,x+2,d.floor+7,z-r,"shroomlight")
        s.fill(x-2,d.floor+2,z-r-1,x+2,d.floor+7,z-r-1,"orange_stained_glass")
    for side in (-1,1):
        pts=[(side*13,18,-15),(side*21,24,-15),(side*25,31,-14),(side*22,36,-13),(side*18,37,-13)]
        for a,b in zip(pts,pts[1:]):line(s,a,b,"polished_basalt",1)
        for z in range(-9,13):
            s.block(side*7,d.floor-1,z,"shroomlight");s.block(side*7,d.floor,z,"orange_stained_glass")
        s.block(side*10,d.floor+1,0,"anvil")
    s.fill(-3,9,3,3,11,6,"iron_block")
    for x in (-2,2):s.fill(x,12,4,x,25,4,"chain")
    s.fill(-15,26,3,15,27,5,"polished_basalt")
    s.block(0,d.floor+1,4,"smithing_table")
    for side in (-1,1):
        for z in range(-11,14):
            x=side*16
            s.fill(x-3,d.floor+1,z,x+3,13,z,"polished_blackstone_bricks")
            if z%8 in (2,3,4):
                s.fill(x+side*3,8,z,x+side*3,11,z,"shroomlight")
                s.fill(x+side*4,8,z,x+side*4,11,z,"orange_stained_glass")
        x=side*13
        s.fill(x-3,6,-16,x+3,14,-13,"polished_blackstone_bricks")
        s.fill(x-2,8,-17,x+2,12,-17,"shroomlight")
        s.fill(x-2,8,-18,x+2,12,-18,"orange_stained_glass")
        for xx in (x-1,x+1):s.fill(xx,8,-19,xx,12,-19,"iron_bars")
        s.rim(x-4,7,-19,x+4,-13,"polished_basalt")
    s.fill(-6,6,11,6,18,17,"polished_blackstone_bricks")
    s.fill(-3,7,10,3,14,10,"shroomlight");s.fill(-3,7,9,3,14,9,"orange_stained_glass")
    for x in (-3,0,3):s.fill(x,7,8,x,14,8,"iron_bars")
    for x,z,r,h in furnaces:
        for y in (h-12,h-4):
            for dx in range(-r+1,r):
                if dx%3!=1:s.block(x+dx,y,z-r,"magma_block")


def concert(s,p,d):
    # Fan-shaped rows leave the central aisle and both side stairs free.
    for tier,r in enumerate((10,14,18,22,26)):
        for x in range(-r,r+1):
            if abs(x)<3 or abs(x)>22:continue
            z=9-round(math.sqrt(r*r-x*x))
            s.fill(x,d.floor+1,z,x,d.floor+tier,z+1,"cherry_planks")
            s.block(x,d.floor+tier+1,z,"birch_stairs",facing="north")
    s.fill(-19,d.floor+1,8,19,d.floor+3,21,"birch_planks")
    for k in range(3):s.fill(-4,d.floor+k+1,5+k,4,d.floor+k+1,5+k,"birch_stairs",facing="south")
    for i in range(-9,10):
        x=i*2;h=17+round(18*abs(i/9)**1.35)
        s.fill(x,d.floor+4,19,x,h,20,"quartz_pillar")
        s.block(x,h+1,19,"cut_copper")
        s.block(x,d.floor+4,13,"note_block",note=str((i+9)*4%25))
    for side in (-1,1):
        column(s,side*20,10,d.floor+1,34,"stripped_birch_log","calcite")
        line(s,(side*20,34,10),(side*10,49,13),"cherry_planks",1)
        line(s,(side*10,49,13),(0,55,15),"cherry_planks",1)
        for i in (4,8,12,16):
            top=55-round(i*(.6 if i<=10 else .97))
            s.fill(side*i,20,14,side*i,top,14,"chain")
    s.fill(-20,19,14,20,20,15,"stripped_birch_log",axis="x")
    s.block(5,d.floor+4,12,"jukebox")
    for x in range(-18,19):
        y=37+round(14*(1-(abs(x)/18)**2))
        for z in range(12,20):
            s.block(x,y+(z-12)//4,z,"cherry_planks" if x%6==0 or z in (12,19) else "pink_stained_glass")


def dome(s,cx,cz,rx,rz,base,drum,high,glass,frame):
    for x in range(-rx,rx+1):
        for z in range(-rz,rz+1):
            r=math.hypot(x/rx,z/rz)
            if r>1.02:continue
            angle=math.atan2(z/rz,x/rx)
            rib=min(abs(math.sin(angle*6))*r,.99)<.06
            mat=frame if rib else glass
            top=drum+round(high*math.sqrt(max(0,1-r*r)))
            outer=max(math.hypot((abs(x)+1)/rx,z/rz),math.hypot(x/rx,(abs(z)+1)/rz))
            lower=drum+round(high*math.sqrt(max(0,1-outer*outer)))
            s.fill(cx+x,min(lower+1,top),cz+z,cx+x,top,cz+z,mat)
            if outer>=1:
                s.fill(cx+x,base,cz+z,cx+x,drum,cz+z,mat)
            if top in (drum+high//2,drum+high-2):s.block(cx+x,top,cz+z,frame)


def conservatory(s,p,d):
    dome(s,0,5,21,19,d.floor+1,22,31,"glass","oxidized_cut_copper")
    for x in (-18,18):
        dome(s,x,8,10,11,d.floor+1,12,14,"lime_stained_glass","mangrove_log")
        s.fill(x-2,d.floor+1,-3,x+2,10,0,"air")
    s.fill(-5,d.floor+1,-16,5,14,-9,"air")
    arch(s,0,-13,7,d.floor+1,10,15,2,"mud_bricks","mangrove_log")
    for x,z in ((-12,5),(12,7),(-18,11),(18,12)):
        s.fill(x-3,d.floor,z-3,x+3,d.floor,z+3,"moss_block")
        s.fill(x,d.floor+1,z,x,13,z,"mangrove_log")
        s.fill(x-3,12,z-2,x+3,14,z+2,"flowering_azalea_leaves",persistent="true")
        for dx in (-2,2):s.block(x+dx,d.floor+1,z-1,"flowering_azalea")
    s.fill(-1,53,4,1,54,6,"oxidized_cut_copper");s.block(0,55,5,"verdant_froglight")


def belfry(s,p,d):
    for z in (-15,-3,10):arch(s,0,z,13,d.floor+1,14,24,2,"deepslate_bricks","polished_blackstone_bricks")
    for x in (-9,9):
        for z in (4,17):
            column(s,x,z,d.floor+1,50,"deepslate_bricks","chiseled_deepslate")
            tower(s,x,z,2,49,51,"deepslate_bricks","polished_basalt","deepslate_tiles")
    s.rim(-11,29,2,11,19,"chiseled_deepslate")
    s.rim(-11,40,2,11,19,"chiseled_deepslate")
    s.fill(-9,45,9,9,46,11,"stripped_dark_oak_log",axis="x")
    s.fill(0,28,10,0,45,10,"chain")
    for y,r in ((28,1),(27,2),(26,2),(25,3),(24,3),(23,4)):
        s.rim(-r,y,10-r,r,10+r,"exposed_cut_copper")
    s.block(0,22,10,"bell",attachment="ceiling")
    s.fill(-10,50,3,10,50,18,"deepslate_tiles")
    for i in range(21):
        r=9-(9*i//21);cz=11
        s.rim(-r,51+i,cz-r,r,cz+r,"deepslate_tiles")
    s.fill(0,72,11,0,77,11,"polished_blackstone_wall")
    s.block(0,78,11,"soul_lantern")
    for x in (-15,15):
        line(s,(x,d.floor+1,-7),(int(x*.6),23,4),"polished_basalt",1)
        s.fill(x,10,-10,x,16,-10,"chain");s.block(x,9,-10,"soul_lantern",hanging="true")
    s.block(3,d.floor+1,0,"bell",attachment="floor",facing="north")
    for x in (-15,15):
        tower(s,x,-13,2,d.floor+1,22,"deepslate_bricks","polished_basalt","deepslate_tiles")
        for z in (-2,8):
            s.fill(x,6,z,x,14,z+3,"deepslate_bricks")
            s.fill(x,9,z+1,x,13,z+2,"purple_stained_glass")
            s.block(x,8,z+1,"verdant_froglight")


def ruins(s,p,d):
    s.fill(-16,-3,-8,16,d.floor,18,"sandstone")
    s.fill(-15,-2,-7,15,d.floor,17,"air")
    for k in range(d.floor+3):
        s.fill(-4,d.floor-k,-8+k,4,d.floor-k,-8+k,"sandstone_stairs",facing="north")
    for x,z,h in ((-15,10,38),(14,13,51),(20,3,27),(-21,0,22)):
        for y in range(d.floor+1,h+1):
            r=4 if y<11 else 3 if y<22 else 2
            s.fill(x-r,y,z-r,x+r,y,z+r,"chiseled_sandstone" if y%7 in (0,1) else "cut_sandstone")
        s.fill(x-1,h+1,z-1,x+1,h+3,z+1,"orange_terracotta")
    arch(s,0,12,15,-2,23,36,4,"cut_sandstone","chiseled_sandstone")
    s.fill(5,37,11,9,40,13,"air")
    line(s,(-13,37,12),(-4,45,13),"smooth_sandstone",1)
    for x in (-16,16):
        s.fill(x,d.floor+1,-14,x,12,-14,"stripped_acacia_log")
        s.fill(x-3,12,-15,x+3,12,-12,"yellow_wool")
    for x,z in ((-10,1),(9,8),(3,15)):s.block(x,-2,z,"decorated_pot")
    for x,z,h in ((-15,10,29),(14,13,38)):
        for y in range(9,h-2,5):
            s.fill(x-1,y,z-3,x+1,y,z-3,"blue_terracotta")
            s.block(x,y+1,z-3,"yellow_terracotta")


BUILDERS={"ahri":shrine,"lux":observatory,"ashe":longhouse,"garen":keep,"yasuo":windhall,"leona":sun_temple,
          "diana":moon_temple,"nami":tidegate,"sona":concert,"vi":factory,"ornn":forge,"zyra":conservatory,
          "thresh":belfry,"ezreal":ruins}

# One walkable interior stop per hall, including the sun altar, concert stage and excavation floor.
INTERIORS={"ahri":(0,5,7),"lux":(6,5,4),"ashe":(0,5,-5),"garen":(0,6,4),"yasuo":(-3,5,4),
           "leona":(6,14,7),"diana":(0,5,4),"nami":(0,4,7),"sona":(0,7,11),"vi":(0,5,1),
           "ornn":(0,6,0),"zyra":(0,5,4),"thresh":(0,5,3),"ezreal":(0,-2,3)}


def hall(s,p,hero):
    d=HALLS[hero]
    terrace(s,p,d)
    BUILDERS[hero](s,p,d)
    gallery(s,p,d)


def gate(s,p,hero):
    kind=p.gate
    s.fill(-7,1,-12,7,1,11,p.path)
    if kind in ("torii","timber","living"):
        for x in (-13,13):
            column(s,x,0,2,18,p.post,p.trim)
            for z in (-4,4):
                s.fill(x-1,2,z-1,x+1,5,z+1,p.wall)
                line(s,(x,5,z),(x,13,0),p.post)
        s.fill(-17,12,-1,17,13,1,p.post)
        s.fill(-19,17,-2,19,18,2,p.wall)
        if kind=="torii":
            for x in range(-20,21):
                lift=max(0,(abs(x)-13)//2)
                s.fill(x,19+lift,-2,x,19+lift,2,p.post)
                s.fill(x,20+lift,-2,x,20+lift,2,p.roof+"_slab")
            s.fill(-2,14,-1,2,16,1,"stripped_dark_oak_wood")
        elif kind=="living":
            for x in range(-20,21):
                y=19+(abs(x)%8)//4
                s.fill(x,y,-2,x,y+2,2,"flowering_azalea_leaves",persistent="true")
        else:
            stepped_roof(s,0,0,21,6,18,4,p.roof,p.post)
    elif kind=="fort":
        for x in (-14,14):
            tower(s,x,0,4,2,19 if hero=="ornn" else 22,p.wall,p.trim)
            s.fill(x-1,9,-5,x+1,17,-5,"red_wool" if hero=="ornn" else "cyan_wool" if hero=="thresh" else "blue_wool")
        arch(s,0,0,10,2,10,16,4,p.wall,p.trim)
    elif kind=="gantry":
        for x in (-14,14):
            for z in (-3,4):column(s,x,z,2,18,"cut_copper","polished_tuff")
        s.fill(-16,18,-3,16,19,4,"copper_grate")
        for x in range(-15,15,5):
            line(s,(x,20,-3),(x+4,25,-3),"cut_copper")
            line(s,(x,25,-3),(x+4,20,-3),"exposed_cut_copper")
        s.fill(-16,25,-3,16,25,4,"cut_copper")
    else:
        arch(s,0,0,13,2,12,20,4,p.wall,p.trim)
        for x in (-17,17):
            column(s,x,3,2,17,p.post,p.wall)
            s.fill(x-1,18,2,x+1,20,4,p.trim);s.block(x,21,3,p.light)
    for x in (-9,9):
        s.fill(x,2,-7,x,3,-7,p.post);s.block(x,4,-7,p.light)


def workshop_annex(s,p,kind):
    # A side gallery and a working annex give each secondary wing its own elevation.
    x,z=68,50
    s.fill(59,1,z-2,72,1,z+2,p.path)
    s.fill(x-5,1,z-8,x+5,1,z+8,p.path)
    if kind in ("range","sparring","survey","crane"):
        s.frame(x-3,z-4,x+3,z+4,10,p.post)
        s.fill(x-4,10,z-5,x+4,10,z+5,p.wall)
        s.rim(x-4,11,z-5,x+4,z+5,p.roof+"_slab")
        s.fill(x-3,2,z-4,x-3,10,z-4,p.post)
        s.fill(x-3,2,z-5,x-3,10,z-5,"ladder",facing="north")
        s.block(x,11,z,"cartography_table" if kind=="survey" else p.light)
    else:
        for xx in (x-4,x+4):
            for zz in (z-6,z+6):column(s,xx,zz,2,8,p.post,p.wall,0)
        s.hip(x-6,z-8,x+6,z+8,9,p.roof,4)
        if kind in ("smithy","armory","quench"):
            s.block(x,2,z,"anvil");s.block(x+2,2,z+3,"blast_furnace",facing="west")
            s.fill(x+2,3,z+3,x+3,15,z+4,p.wall)
        elif kind in ("scrolls","archive","lenses"):
            s.fill(x+3,2,z-3,x+3,5,z+3,"bookshelf");s.block(x,2,z,"lectern",facing="west")
        elif kind in ("glass","nursery","tidepool"):
            s.fill(x-2,1,z-3,x+2,1,z+3,"moss_block")
            for zz in (-2,0,2):s.block(x,2,z+zz,"flowering_azalea")
        else:
            s.block(x,2,z,"jukebox" if kind=="music" else "barrel")
            s.fill(x+2,2,z-3,x+2,2,z+3,p.roof+"_stairs",facing="east")


PUBLIC_SIZES={"wayfarer_inn":(73,69),"caravan_market":(81,75),"training_yard":(85,75),"guild_library":(77,73)}


def public_inn(s):
    for x in (-15,15):
        s.fill(x,2,-13,x,13,16,"white_terracotta")
        for z in (-12,-4,4,15):s.fill(x,2,z,x,14,z,"stripped_dark_oak_log")
        for z in (-8,1,10):s.fill(x,5,z,x,7,z+2,"glass")
    for z in (-13,16):
        s.fill(-15,2,z,15,13,z,"white_terracotta")
        for x in (-14,-7,0,7,14):s.fill(x,2,z,x,14,z,"stripped_dark_oak_log")
        s.fill(-15,8,z,15,8,z,"dark_oak_planks")
        for x in (-10,-4,4,10):s.fill(x-1,10,z,x+1,12,z,"glass")
    s.fill(-3,2,-13,3,7,-13,"air")
    s.fill(-14,8,-12,14,8,15,"spruce_planks")
    s.gable(-17,-15,17,18,14,"spruce","white_terracotta")
    for x in (-8,8):
        s.gable(x-4,-17,x+4,-7,18,"dark_oak","white_terracotta")
        s.fill(x-1,18,-16,x+1,20,-16,"glass")
    for k in range(7):
        s.fill(9,2+k,-7+k,11,2+k,-7+k,"spruce_stairs",facing="south")
        s.fill(9,3+k,-7+k,11,6+k,-7+k,"air")
    for x in (-11,-5,3,9):
        for dz,part in ((0,"foot"),(1,"head")):
            s.block(x,9,9+dz,"blue_bed",facing="south",part=part)
    s.fill(11,2,10,13,28,12,"bricks")
    for x in (-16,16):column(s,x,-18,2,8,"stripped_spruce_log","spruce_planks")
    s.hip(-19,-21,19,-11,9,"dark_oak",3)
    for x in (-19,19):
        s.fill(x,2,-2,x,2,9,"spruce_fence");s.block(x,3,0,"lantern")
    for side in (-1,1):
        x=side*25
        s.room(x-6,-7,x+6,17,9,"white_terracotta","stripped_spruce_log")
        s.gable(x-8,-9,x+8,19,10,"spruce","white_terracotta")
        for z in (-1,6,12):
            if side<0:
                s.bed(x-4,z,"light_blue")
                s.block(x+4,2,z,"barrel")
            else:
                s.fill(x-4,2,z,x-1,2,z,"oak_fence")
                s.block(x+4,2,z,"hay_block")
        s.block(x-4,5,-8,"lantern",hanging="true")
    for z in (20,28):
        for x in (-12,-4,4,12):column(s,x,z,2,6,"stripped_spruce_log","spruce_planks",0)
    s.hip(-15,18,15,30,7,"dark_oak",3)
    s.fill(-3,2,16,3,6,16,"air")


def public_market(s):
    for x in (-18,18):
        for z in (-18,-6,6,18):column(s,x,z,2,12,"cut_sandstone","smooth_sandstone")
        s.fill(x-3,12,-22,x+3,13,22,"smooth_sandstone")
    for z in (-19,19):
        arch(s,0,z,9,2,8,13,3,"cut_sandstone","chiseled_sandstone")
    colors=("red","light_blue","yellow","green")
    for side in (-1,1):
        for i,z in enumerate((-13,-4,5,14)):
            x=side*12
            s.frame(x-3,z-2,x+3,z+2,5,"stripped_oak_log")
            for xx in range(-4,5):
                s.fill(x+xx,6+int(abs(xx)<2),z-3,x+xx,6+int(abs(xx)<2),z+3,("white" if xx%3==1 else colors[i])+"_wool")
            s.fill(x-2,2,z-1,x+2,2,z-1,"oak_planks")
            s.block(x+2,2,z+1,"barrel")
    for x in (-7,7):
        for z in (-7,7):column(s,x,z,2,13,"quartz_pillar","cut_copper")
    dome(s,0,0,10,10,14,14,9,"light_blue_stained_glass","exposed_cut_copper")
    s.fill(0,23,0,0,27,0,"lightning_rod")
    for side in (-1,1):
        x=side*29
        for z in (-21,-7,7,21):
            for dx in (-5,5):column(s,x+dx,z,2,12,"cut_sandstone","smooth_sandstone",0)
            s.fill(x-4,2,z+1,x-2,2,z+4,"oak_planks")
            s.block(x-3,3,z+2,"loom" if z<0 else "barrel")
            for dx in range(-6,7):
                h=14+max(0,3-abs(dx)//2)
                s.fill(x+dx,h,z-5,x+dx,h,z+5,("white" if dx%4==0 else colors[(z+21)//14])+"_wool")
    for z in (-29,29):
        arch(s,0,z,12,2,12,19,3,"cut_sandstone","smooth_sandstone")
        for x in (-17,17):column(s,x,z,2,14,"chiseled_sandstone","cut_copper")


def public_arena(s):
    for tier in range(5):
        rx,rz=16+tier*2,12+tier*2
        for x in range(-rx,rx+1):
            for z in range(-rz,rz+1):
                rr=math.hypot(x/rx,z/rz)
                if not .90<rr<=1.025 or (abs(x)<4 and z<0) or (abs(z)<2 and x>0):continue
                s.fill(x,2,z,x,2+tier,z,"stone_bricks")
                s.block(x,3+tier,z,"spruce_stairs",facing=("east" if x>0 else "west") if abs(x/rx)>abs(z/rz) else ("south" if z>0 else "north"))
    for x in (-10,10):
        tower(s,x,-18,3,2,16,"stone_bricks","polished_andesite")
    arch(s,0,-19,7,2,8,13,3,"stone_bricks","polished_diorite")
    for x in (-22,22):
        for z in (-10,10):
            column(s,x,z,2,12,"stripped_spruce_log","polished_andesite")
            s.fill(x,13,z,x,20,z,"stripped_spruce_log")
            s.fill(x+1,17,z,x+4,20,z,"blue_wool" if x<0 else "red_wool")
    for tier in range(6):
        rx,rz=26+2*tier,21+2*tier
        for x in range(-rx,rx+1):
            for z in range(-rz,rz+1):
                r=math.hypot(x/rx,z/rz)
                if not .935<r<=1.02 or abs(x)<=4 and z<0 or abs(z)<=2:continue
                top=7+tier
                s.fill(x,2,z,x,top,z,"stone_bricks")
                facing=("east" if x>0 else "west") if abs(x/rx)>abs(z/rz) else ("south" if z>0 else "north")
                s.block(x,top+1,z,"spruce_stairs",facing=facing)
    # A radial stair crosses both bowls to the high, covered judges' stand.
    for z in range(9,32):
        top=2+(z-9)//2
        s.fill(-2,2,z,2,top-1,z,"stone_bricks")
        s.fill(-2,top,z,2,top,z,"stone_brick_stairs" if z%2 else "stone_bricks",
               **({"facing":"south"} if z%2 else {}))
        s.fill(-2,top+1,z,2,top+3,z,"air")
    s.fill(-9,12,31,9,13,34,"stone_bricks")
    for x in (-8,8):column(s,x,32,14,21,"stripped_spruce_log","polished_andesite",0)
    s.hip(-11,28,11,35,22,"dark_oak",3)


def public_library(s):
    for x in (-18,18):
        s.fill(x,2,-15,x,19,17,"calcite")
        for z in (-12,-3,6,15):column(s,x,z,2,20,"quartz_pillar","stone_bricks")
        for z in (-10,-1,8):s.fill(x,8,z,x,15,z+3,"yellow_stained_glass")
    s.fill(-17,2,17,17,19,17,"stone_bricks")
    arch(s,0,-15,12,2,11,17,3,"stone_bricks","calcite")
    for x in (-12,12):
        for z in (-8,2,11):s.fill(x-1,2,z,x+1,7,z+4,"bookshelf")
        s.fill(x-4,10,-11,x+4,10,15,"dark_oak_planks")
        for z in (-9,2,12):s.fill(x+(-3 if x<0 else 3),11,z,x+(-3 if x<0 else 3),15,z+3,"bookshelf")
    s.fill(-15,10,12,15,10,15,"dark_oak_planks")
    for k in range(9):
        s.fill(-7,2+k,2+k,-5,2+k,2+k,"dark_oak_stairs",facing="south")
        s.fill(-7,3+k,2+k,-5,5+k,2+k,"air")
    s.hip(-21,-18,21,20,20,"deepslate_tile",5)
    s.fill(-9,22,-6,9,26,9,"air")
    dome(s,0,2,11,10,24,25,10,"glass","cut_copper")
    for x in (-15,15):column(s,x,-19,2,14,"quartz_pillar","stone_bricks")
    for side in (-1,1):
        x=side*27
        s.room(x-7,-12,x+7,19,13,"calcite","quartz_pillar","yellow_stained_glass")
        s.hip(x-8,-14,x+8,21,14,"deepslate_tile",4)
        for z in (-7,1,9,15):
            s.fill(x+side*5,2,z,x+side*5,9,z+2,"bookshelf")
            s.block(x+side*2,2,z,"lectern",facing="west" if side>0 else "east")
        for xx in range(min(side*18,x),max(side*18,x)+1):
            s.fill(xx,2,-4,xx,6,-1,"air")
            s.fill(xx,7,-5,xx,7,0,"stone_bricks")
    for x in (-19,-10,10,19):column(s,x,-27,2,15,"quartz_pillar","stone_bricks")
    s.hip(-22,-30,22,-19,16,"deepslate_tile",4)
    s.fill(-10,2,23,10,2,28,"polished_diorite")
    for x in (-7,7):s.block(x,3,25,"cartography_table")


PUBLIC_BUILDERS={"wayfarer_inn":public_inn,"caravan_market":public_market,"training_yard":public_arena,"guild_library":public_library}


def public_landmark(site,old,name,stone,floor):
    width,depth=PUBLIC_SIZES[site]
    shell=type(old)(width,depth,stone,floor,prepare=False,centered=True)
    PUBLIC_BUILDERS[site](shell)
    result=type(old)(width,depth,stone,floor)
    cx,cz=width//2,depth//2
    for (x,y,z),state in shell.blocks.items():result.blocks[cx+x,y,cz+z]=state
    furnishings={"smoker","crafting_table","composter","fletching_table","loom","stonecutter","bell","target","hay_block",
                 "grindstone","enchanting_table","cartography_table","bookshelf"}
    ox,oz=cx-old.width//2,cz-old.depth//2
    for (x,y,z),state in old.blocks.items():
        n,_,tag=state
        if n in furnishings or tag is not None and not n.endswith("_sign"):
            result.blocks[x+ox,y,z+oz]=state
    for entity in old.entities:
        placed=copy.deepcopy(entity)
        x,y,z=map(int,entity["blockPos"])
        placed["blockPos"]=List[Int]([ox+x,y,oz+z])
        px,py,pz=map(float,entity["pos"])
        placed["pos"]=placed["nbt"]["Pos"]=List[Double]([ox+px,py,oz+pz])
        result.entities.append(placed)
    result.sign(cx-5,2,[name])
    # Anchor the enlarged civic venue at its center for every rotation. Worldgen replaces
    # the buried marker with the same foundation block when the first piece is placed.
    anchor=Compound(id=String("minecraft:jigsaw"),name=String("runeterra:civic_center"),
                    target=String("minecraft:empty"),pool=String("minecraft:empty"),
                    final_state=String("minecraft:"+stone),joint=String("rollable"),
                    selection_priority=Int(0),placement_priority=Int(0))
    result.block(cx,0,cz,"jigsaw",anchor,orientation="up_north")
    # The four lots have clipped corners and a narrower approach. Keep any column
    # occupied by the roof or stands even when it projects beyond the paving.
    occupied={(x,z) for (x,y,z),(block,_,_) in result.blocks.items() if y>1 and block!="air"}
    for x,z in {(x,z) for x,_,z in result.blocks}-occupied:
        ex,ez=cx-abs(x-cx),cz-abs(z-cz)
        if ex+ez<12 or z<5 and abs(x-cx)>cx-12:
            result.blocks.pop((x,0,z),None)
            result.blocks.pop((x,1,z),None)
    return result
