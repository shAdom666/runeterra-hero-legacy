"""Large, traversable new-start halls. Original 1.4 templates stay available to saved starts."""
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass

from grand_halls import AIR, principal
from estates import PLANS
from landmarks import DATA, SITES, Site, write_section
from landscapes import HEIGHT, TRAILS, facing, stops
import monuments as m
import precincts


def piers(s, xs, zs, bottom, top, shaft, band, radius=1):
    for x in xs:
        for z in zs:
            m.column(s, x, z, bottom, top, shaft, band, radius)


def slab(s, x, z, rx, rz, y, mat):
    s.fill(x-rx, y, z-rz, x+rx, y, z+rz, mat)


def lantern(s, x, y, z, light):
    s.fill(x, y+1, z, x, y+3, z, "chain")
    s.block(x, y, z, light)


def timber_hall(s, x, z, rx, rz, base, eave, wood, frame, tile, light):
    # The centre bay is open from the lower storey to the underside of the ridge.
    m.stepped_roof(s, x, z, rx, rz, eave, min(12, rz-3), tile, frame)
    columns = list(range(x-rx+4, x+rx-3, 10))
    if columns[-1] != x+rx-4:
        columns.append(x+rx-4)
    for zz in (z-rz+4, z+rz-4):
        piers(s, columns, [zz], base, eave, frame, wood)
        s.fill(x-rx+2, eave-3, zz-1, x+rx-2, eave-2, zz+1, wood)
        for xx in columns:
            for sign in (-1,1):
                m.line(s,(xx, eave-7, zz),(xx+sign*4,eave-3,zz),frame)
            lantern(s,xx+2,eave-7,zz,light)
    for xx in columns[::2]:
        s.fill(xx, eave-1, z-rz+3, xx+1, eave, z+rz-3, frame)
        m.line(s,(xx,eave,z-rz+4),(xx,eave+9,z),frame)
        m.line(s,(xx,eave+9,z),(xx,eave,z+rz-4),frame)


def vessel(s, x, z, rx, rz, floor, spring, rise, skin, spine, glazing, light):
    # Elliptic shell with open ends, transverse ribs, inset windows and two inhabited aisles.
    for dz in range(-rz,rz+1):
        arch=(dz+rz)%9==0 or abs(dz)==rz
        for dx in range(-rx,rx+1):
            span=math.sqrt(max(0,1-(dx/rx)**2))
            h=spring+round(rise*span)
            next_h=spring+round(rise*math.sqrt(max(0,1-(min(rx,abs(dx)+1)/rx)**2)))
            mat=spine if arch else glazing if glazing and abs(dx)<rx//4 else skin
            s.fill(x+dx,min(h,next_h+1),z+dz,x+dx,h+int(arch),z+dz,mat)
        for side in (-1,1):
            xx=x+side*(rx-1)
            if arch:
                m.column(s,xx,z+dz,floor,spring,spine,skin)
                lantern(s,xx-side*2,spring-6,z+dz,light)
            else:
                if glazing and (dz+rz)%9 not in (1,8):
                    s.fill(xx,floor+5,z+dz,xx,spring-4,z+dz,glazing)
                s.fill(xx,floor,z+dz,xx,floor+3,z+dz,skin)
            s.fill(min(xx,xx-side*6),floor-1,z+dz,max(xx,xx-side*6),floor,z+dz,skin)


def drum(s,x,z,rx,rz,base,top,wall,trim,glass,light,cap=0):
    # Stone piers and floor-height glazing alternate around an annular room.
    for dx in range(-rx,rx+1):
        for dz in range(-rz,rz+1):
            r=math.hypot(dx/rx,dz/rz)
            if r>1.02:continue
            if r>.71:
                s.block(x+dx,base,z+dz,wall)
                s.block(x+dx,top,z+dz,trim)
            if r>=1-1.15/min(rx,rz):
                idx=round(math.atan2(dz/rz,dx/rx)*32/math.tau)%4
                for y in range(base+1,top):
                    if abs(dx)<3 and y<base+9:continue
                    band=(y-base)%12
                    if idx==0 or band<2 or band>9:
                        s.block(x+dx,y,z+dz,trim if band==1 else wall)
                    elif glass:s.block(x+dx,y,z+dz,glass)
            if cap and r>=.13:
                y=top+round(cap*math.sqrt(max(0,1-r*r)))
                s.block(x+dx,y,z+dz,glass if glass and (dx+dz)%7 else trim)
    for a in range(8):
        t=math.tau*a/8
        xx=x+round(rx*.83*math.cos(t));zz=z+round(rz*.83*math.sin(t))
        s.block(xx,base,zz,light);s.block(xx,top,zz,light)


def battered(s,x,z,rx,rz,low,high,stone,band,light):
    # An inhabited battered bastion, cut by doors and vertical arrow windows.
    for y in range(low,high+1):
        step= min(4,(y-low)//7)
        a,b=rx-step,rz-step
        for dx in range(-a,a+1):
            for dz in range(-b,b+1):
                edge=max(abs(dx)-a,abs(dz)-b)
                bevel=abs(dx)+abs(dz)-a-b+4
                if bevel>0:continue
                if edge<0 and bevel<0 and (y!=high or abs(dx)<a-4 and abs(dz)<b-4):continue
                if abs(dx)<=3 and y<low+9 and abs(dz)>=b-1:continue
                if (dx+dz)%9==0 and (y-low)%11 in (4,5,6):continue
                s.block(x+dx,y,z+dz,band if (y-low)%7==0 else stone)
    for dx in range(-a+3,a-2,4):
        for dz in (-b,b):
            s.fill(x+dx,high+1,z+dz,x+dx+1,high+2,z+dz,band)
    for side in (-1,1):s.block(x+side*(a-1),high,z,light)


def ribs(s,x,z,rx,rz,base,crown,stone,edge,light):
    # A branching fan carries two diagonals of a high canopy.
    for sx in (-1,1):
        for sz in (-1,1):
            xx=x+sx*rx;zz=z+sz*rz;spring=base+(crown-base)//2
            m.column(s,xx,zz,base,spring,stone,edge,1)
            for offset in (-3,3):
                m.line(s,(xx,spring,zz),(xx-sx*5,spring+9,zz),edge,1)
                m.line(s,(xx-sx*5,spring+9,zz),(x+offset,crown,z+sz*3),stone,1)
            lantern(s,xx, spring-4,zz-sz*2,light)


def workroom(s,x,z,y,rx,rz,stone,trim,light,station):
    slab(s,x,z,rx,rz,y,stone)
    for side in (-1,1):
        s.fill(x-rx,y+1,z+side*rz,x+rx,y+1,z+side*rz,trim)
        s.fill(x-2,y+1,z+side*rz,x+2,y+1,z+side*rz,"air")
        s.fill(x+side*(rx-1),y+1,z-2,x+side*(rx-1),y+1,z+2,trim)
        s.block(x+side*(rx-1),y+2,z,station)
        s.block(x+side*(rx-2),y,z+2,light)


@dataclass(frozen=True)
class Circuit:
    title: str
    # Points are (x, floor y, z) in the principal building's own coordinates.
    midway: tuple
    outer: tuple
    summit: tuple
    back: tuple
    return_leg: tuple


def circuit(s,p,hero,c):
    d=m.HALLS[hero]; start=(d.stair_x,d.floor+d.climb,d.front+8+d.climb+3)
    side=1 if d.stair_x>0 else -1
    toe=(side*(d.half_width+12),start[1],start[2])
    nodes=[start,toe,*c.midway,c.outer,*c.summit,*c.back,*c.return_leg,toe]
    centers=[]
    for a,b in zip(nodes,nodes[1:]):
        dx,dy,dz=[j-i for i,j in zip(a,b)]
        length=max(abs(dx),abs(dz))
        assert not (dx and dz) and length and (not dy or abs(dy)<=length-4), (hero,a,b)
        ux,uz=dx//length,dz//length
        for k in range(length+1):
            t=max(0,min(1,(k-2)/max(1,length-4)))
            y=a[1]+round(dy*t)
            centers.append((a[0]+ux*k,y,a[2]+uz*k,ux,uz,dy,k,length))
    stairs=p.roof+"_stairs"
    # Rails go down first so connecting flights open both ends of each landing.
    for x,y,z,ux,uz,dy,k,length in centers:
        if k<3 or k>length-3:continue
        for sign in (-1,1):
            xx=x+sign*uz*3;zz=z-sign*ux*3
            s.block(xx,y,zz,p.trim)
            s.block(xx,y+1,zz,p.roof+"_slab")
            if k%7==0:
                s.block(xx,y+1,zz,p.trim);s.block(xx,y+2,zz,p.light)
    for i,(x,y,z,ux,uz,dy,k,length) in enumerate(centers):
        prev=centers[max(0,i-1)][1];nxt=centers[min(len(centers)-1,i+1)][1]
        gradient=1 if prev<y else -1 if nxt<y else 0
        face={(1,0):"east",(-1,0):"west",(0,1):"south",(0,-1):"north"}
        for w in range(-2,3):
            xx=x+w*uz;zz=z-w*ux
            s.block(xx,y-1,zz,p.wall)
            if gradient:s.block(xx,y,zz,stairs,facing=face[ux*gradient,uz*gradient])
            else:s.block(xx,y,zz,p.light if abs(w)==2 and k%7==0 else p.path)
            s.fill(xx,y+1,zz,xx,y+4,zz,"air")
    return nodes


def shrine(s,p):
    # Three terraces climb into the hill; an 110-block transverse worship hall,
    # a moon porch and the mountain sanctuary share the same timber frame.
    for x in (-39,39):
        battered(s,x,8,13,22,3,22,"mossy_stone_bricks","polished_andesite","ochre_froglight")
    timber_hall(s,0,1,55,21,6,32,"cherry_planks","stripped_mangrove_log","dark_prismarine",p.light)
    timber_hall(s,0,19,38,18,23,48,"cherry_planks","stripped_dark_oak_log","dark_prismarine",p.light)
    timber_hall(s,6,31,21,14,45,66,"stripped_mangrove_log","stripped_dark_oak_log","dark_prismarine",p.light)
    workroom(s,6,28,52,14,9,"cherry_planks",p.post,p.light,"loom")
    m.hoop(s,(6,66,32),12,((1,0,0),(0,1,0)),"smooth_quartz")
    for x in (-33,-17,17,33):
        m.column(s,x,-24,4,26,p.post,"cherry_planks")
        lantern(s,x,21,-22,"ochre_froglight")
    s.fill(-38,25,-24,38,27,-23,"stripped_mangrove_log")


def keep(s,p):
    # The forecourt looks into a defensible undercroft. A switchback climbs the
    # inhabited terrace walls to a second raised court and the off-axis great keep.
    for x,z,rx,rz,y,h in [(-36,-2,15,24,3,29),(38,-6,19,21,4,25),(-25,22,20,15,23,46),(27,22,19,17,24,43)]:
        battered(s,x,z,rx,rz,y,h,p.wall,p.trim,p.light)
    for z in (-12,2,15):
        m.arch(s,2,z,24,4,26,43,3,"stone_bricks","polished_andesite")
    vessel(s,2,8,26,18,19,34,15,"stone_bricks","smooth_stone",None,p.light)
    battered(s,-9,27,18,16,39,69,"stone_bricks","chiseled_stone_bricks",p.light)
    for x,z,r,h in [(-22,36,5,82),(4,36,5,75),(5,16,4,71),(-22,16,4,76)]:
        m.tower(s,x,z,r,40,h,"stone_bricks","smooth_stone")
        s.fill(x,h+1,z,x,h+6,z,"dark_oak_fence")
        s.fill(x+1,h+4,z,x+5,h+6,z,"blue_wool")
    workroom(s,-9,24,55,12,11,"smooth_stone","polished_andesite",p.light,"smithing_table")


def forge(s,p):
    # Three unequal furnace aisles sit beneath a basalt mountain vault. The
    # cross-bridge spans the crucible; two live work levels cut through its ribs.
    vessel(s,-9,4,34,32,4,36,34,"polished_basalt","polished_blackstone_bricks",None,"shroomlight")
    vessel(s,35,12,21,22,5,23,18,"deepslate_tiles","polished_basalt",None,"shroomlight")
    for x,z,r,h in [(-42,19,11,62),(35,20,12,54),(-19,28,8,78)]:
        drum(s,x,z,r,r,5,h,"deepslate_bricks","polished_basalt","orange_stained_glass","shroomlight")
        for y in (19,35,h):m.circular_band(s,x,z,r+2,y,"waxed_cut_copper",2)
    for x in (-25,7):
        for z in (-14,9,30):ribs(s,x,z,12,6,4,57,"polished_basalt","polished_blackstone_bricks","shroomlight")
    workroom(s,-8,21,49,13,6,"polished_blackstone","waxed_cut_copper","shroomlight","anvil")
    for x in (-6,6):
        s.fill(x,57,3,x,66,3,"chain");s.fill(x-1,55,1,x+1,57,5,"iron_block")
    s.fill(-7,53,1,7,55,5,"polished_blackstone")
    for x in (-38,36):
        for z in (-14,0,12):s.block(x,5,z,"shroomlight")



def observatory(s,p):
    # The meridian gallery spans the hollow equatorial sphere. Its smaller partner
    # rotates on a different axis over the entrance, leaving a clear southern sky.
    drum(s,-2,8,42,35,12,39,"quartz_bricks","cut_copper","light_blue_stained_glass",p.light)
    m.dome(s,-2,8,42,35,38,41,32,"light_blue_stained_glass","waxed_cut_copper")
    for x,z,rx,rz,h in [(-40,7,16,18,34),(39,4,14,20,31)]:
        drum(s,x,z,rx,rz,6,h,"smooth_quartz","quartz_pillar","cyan_stained_glass",p.light,10)
    for sx in (-1,1):
        for sz in (-1,1):
            xx=-2+sx*31;zz=8+sz*22
            m.column(s,xx,zz,4,41,"quartz_pillar","cut_copper",2)
            m.line(s,(xx,41,zz),(-2+sx*12,64,8+sz*10),"smooth_quartz",1)
    m.hoop(s,(-2,47,8),34,((1,0,0),(0,.85,.53)),"waxed_cut_copper")
    m.hoop(s,(-2,53,8),27,((0,0,1),(.62,.78,0)),"smooth_quartz")
    workroom(s,0,12,58,11,7,"smooth_quartz","waxed_cut_copper",p.light,"cartography_table")


def icehall(s,p):
    # A long communal roof faces the valley. Clustered gables rise at the far
    # end above the council dais; each gable is a real cross-braced hall.
    timber_hall(s,-7,2,45,24,5,35,"spruce_planks","stripped_dark_oak_log","dark_oak",p.light)
    for x,z,rx,rz,e in [(-27,22,21,19,43),(21,21,26,21,49),(10,29,15,14,63)]:
        timber_hall(s,x,z,rx,rz,12,e,"spruce_planks","stripped_spruce_log","dark_oak",p.light)
    for x in (-43,40):
        for z in (-18,12):
            m.line(s,(x,7,z),(x//2,44,z+5),"stripped_spruce_log",1)
    for dx in (-1,1):
        m.line(s,(9,72,25),(9+dx*13,81,27),"packed_ice",1)
        m.line(s,(9+dx*7,76,26),(9+dx*6,82,26),"bone_block")
    for z in (-15,-4,7):
        for x in (-37,31):
            workroom(s,x,z,6,8,4,"spruce_planks","stripped_spruce_log",p.light,"fletching_table")
    workroom(s,10,24,48,13,7,"spruce_planks","stripped_dark_oak_log",p.light,"smoker")


def wind(s,p):
    # Three different ridge lines stagger up the hillside. The wind bridge has
    # no central pier; paired trusses spring from the rock abutments.
    for x,z,rx,rz,b,e in [(-31,-2,24,19,4,28),(14,11,38,20,13,42),(28,26,23,18,35,61)]:
        timber_hall(s,x,z,rx,rz,b,e,"bamboo_planks","stripped_dark_oak_log","warped",p.light)
        piers(s,[x-rx+5,x+rx-5],[z+rz-5],3,b+1,"mossy_stone_bricks","polished_andesite",2)
    for z in (2,10):
        for x in range(-33,36):
            h=20+round(11*(abs(x)/35)**2)
            s.fill(x,h,z,x,h+1,z,"stripped_dark_oak_log")
            if x%5==0:s.fill(x,h,z,x,32,z,"bamboo_planks")
    for x,z in [(-38,10),(2,22),(39,35)]:
        s.fill(x,22,z,x,64,z,"stripped_bamboo_block")
        m.line(s,(x,63,z),(x+10,59,z+3),"white_wool",1)
    workroom(s,24,23,47,12,6,"bamboo_planks","warped_planks",p.light,"grindstone")


def sundial(s,p):
    # Two occupied pylons flank a rising processional nave. A high western
    # stair leads to the heliostat; its sun disc can be read above both pylons.
    for x,z,rx,rz,low,top in [(-32,-3,21,25,3,37),(32,-3,21,25,3,37),(-24,22,15,15,22,53),(26,24,17,17,22,55)]:
        battered(s,x,z,rx,rz,low,top,"cut_sandstone","chiseled_sandstone",p.light)
    for z in (-19,-6,7,20):
        m.arch(s,0,z,23,4,28,44,3,"smooth_sandstone","cut_sandstone")
    m.hoop(s,(1,59,23),21,((1,0,0),(0,1,0)),"gold_block")
    for x in (-15,17):
        m.line(s,(x,23,26),(x,53,24),"chiseled_sandstone",2)
    for zz in (-10,11):
        s.fill(-46,30,zz,46,31,zz+1,"cut_sandstone")
    workroom(s,0,21,50,13,7,"smooth_sandstone","chiseled_sandstone",p.light,"smithing_table")


def lunar(s,p):
    # Crescent-shaped cloister. Its concave edge overlooks the old water mirror.
    for x in range(-54,54):
        for z in range(-27,43):
            r=math.hypot((x+1)/51,(z-5)/36)
            hollow=math.hypot((x-7)/40,(z+10)/31)
            if r>1 or hollow<1:continue
            high=32+round(16*(z+28)/70)
            edge=r>.95 or hollow<1.06
            for y in (12,29,high):s.block(x,y,z,"smooth_quartz" if edge else "deepslate_bricks")
            if edge and (x+z)%12<2:
                s.fill(x,4,z,x,high,z,"polished_basalt")
                s.block(x,high+1,z,"pearlescent_froglight")
    for x,z,rx,rz,base,high in [(-38,1,14,16,6,43),(24,23,14,15,27,58)]:
        drum(s,x,z,rx,rz,base,high,"deepslate_tiles","smooth_quartz","blue_stained_glass",p.light,10)
    m.hoop(s,(23,61,25),18,((.93,0,.36),(0,1,0)),"smooth_quartz")
    m.hoop(s,(-13,47,33),14,((1,0,0),(0,.8,.6)),"waxed_oxidized_copper")
    workroom(s,18,25,51,10,7,"deepslate_bricks","smooth_quartz",p.light,"lectern")


def ocean(s,p):
    # A continuous wave canopy passes over two water courts and breaks into
    # individual sail ribs toward the landward entrance.
    for x in range(-54,55):
        h=38+round(10*math.cos((x+10)/18))
        for z in range(-22,31):
            y=h+round(13*math.sin((z+20)/53*math.pi)) +round(5*math.sin(x/15+z/24))
            if z>-14 or x%10 in (0,1):
                s.block(x,y,z,"dark_prismarine" if x%10 in (0,1) else "cyan_stained_glass")
            if z in (-14,26) and x%10 in (0,1):
                s.fill(x,5,z,x,y,z,"prismarine_bricks")
        for z in (-13,24):
            if x%10==0:lantern(s,x,30,z,p.light)
    for x,z,rx,rz,h in [(-40,3,13,17,32),(37,15,14,17,46),(-7,26,12,14,64)]:
        drum(s,x,z,rx,rz,4,h,"prismarine_bricks","oxidized_cut_copper","light_blue_stained_glass",p.light,10)
    for x in (-37,33):
        # Fully contained shallow basins, outside the historical routes.
        slab(s,x,11,7,5,18,"prismarine_bricks")
        s.rim(x-7,19,6,x+7,16,"dark_prismarine")
        s.fill(x-6,19,7,x+6,19,15,"water")
        for dx in (-5,5):s.block(x+dx,18,11,p.light)
    workroom(s,-7,24,55,10,7,"dark_prismarine","prismarine_bricks",p.light,"cartography_table")


def amphitheatre(s,p):
    # Raked galleries and an elliptical sounding board widen toward the back
    # of the auditorium. The organ is backed by individually voiced copper pipes.
    for x in range(-56,57):
        for z in range(-25,38):
            r=math.hypot(x/57,(z+9)/46)
            if r>1 or z<-15 or abs(x)<7 and z<5:continue
            if r>.50:
                level=8+3*int((r-.50)*16)
                s.block(x,level,z,"cherry_planks" if (z+x)%9 else "birch_planks")
                if r>.96 and (x+z)%8<2:s.fill(x,3,z,x,level+5,z,"calcite")
            if z>=-6:
                h=42+round(15*r)+round(8*(z+6)/45)
                s.block(x,h,z,"cherry_planks" if x%12 else "pearlescent_froglight")
                if r>.94 and x%8<2:s.fill(x,6,z,x,h,z,"stripped_birch_log")
    for x in range(-30,31,3):
        h=51+round(16*abs(math.sin((x+2)/11)))
        s.fill(x,20,28,x+1,h,30,"waxed_cut_copper")
        s.block(x,h-3,27,"polished_blackstone")
    workroom(s,2,21,46,14,8,"cherry_planks","calcite",p.light,"jukebox")


def assembly(s,p):
    # A foundry train shed, two crane bays and a taller rolling mill have
    # different spans. Glazed vertical sawteeth face the same compass direction.
    for xa,xb,za,zb,eave in [(-53,-24,-23,22,30),(-24,11,-27,34,43),(11,52,-18,31,34),(-20,27,17,40,56)]:
        for zz in range(za,zb+1):
            tooth=(zz-za)%10
            for xx in range(xa,xb+1):
                h=eave+tooth//2
                s.block(xx,h,zz,"oxidized_cut_copper" if xx%10 else "polished_deepslate")
                if tooth==9:s.fill(xx,eave,zz,xx,h-1,zz,"light_blue_stained_glass")
            if (zz-za)%10==0:
                piers(s,[xa+1,xb-1],[zz],4,eave,"bricks","polished_deepslate")
                s.fill(xa,eave-4,zz,xb,eave-3,zz,"cut_copper")
    for x,z,h in [(-44,14,65),(42,23,75)]:
        drum(s,x,z,6,6,5,h,"bricks","polished_blackstone",None,p.light)
    for zz in (-10,22):
        for x in range(-43,45):
            s.block(x,28,zz,"cut_copper");s.block(x,34,zz,"polished_deepslate")
            s.block(x,29+abs(x%10-5),zz,"waxed_cut_copper")
    workroom(s,-6,23,46,11,7,"cut_copper","polished_deepslate",p.light,"smithing_table")


def botanical(s,p):
    # The different biomes of a single glasshouse share a pollination canopy.
    for x,z,rx,rz,base,drum_y,rise,glass in [(-30,-1,25,24,4,24,20,"lime_stained_glass"),
            (25,1,28,20,4,27,23,"pink_stained_glass"),(0,20,24,22,10,40,29,"green_stained_glass")]:
        m.dome(s,x,z,rx,rz,base,drum_y,rise,glass,"mossy_stone_bricks")
        for i in range(8):
            a=math.tau*i/8;xx=x+round((rx-1)*math.cos(a));zz=z+round((rz-1)*math.sin(a))
            m.line(s,(xx,base,zz),(xx,drum_y,zz),"mangrove_log",1)
            m.line(s,(xx,drum_y,zz),(x,drum_y+rise,z),"mangrove_roots")
    for x in (-25,27):
        for z in (-9,5):
            slab(s,x,z,7,3,8,"moss_block")
            for dx in (-5,0,5):s.block(x+dx,9,z,"flowering_azalea")
    for side in (-1,1):
        m.line(s,(side*25,6,23),(side*11,53,20),"mangrove_log",2)
        m.line(s,(side*11,53,20),(side*25,66,24),"flowering_azalea_leaves",1)
    workroom(s,0,21,52,12,8,"mossy_stone_bricks","mangrove_planks",p.light,"composter")


def bells(s,p):
    # A suspended crossing joins two unequal bell houses above a long shadow nave.
    vessel(s,-4,4,25,32,5,34,22,"deepslate_tiles","chiseled_deepslate","tinted_glass",p.light)
    for x,z,rx,rz,h in [(-37,11,15,16,57),(29,20,19,17,72)]:
        battered(s,x,z,rx,rz,4,h-20,"deepslate_bricks","polished_blackstone_bricks",p.light)
        piers(s,[x-rx+4,x+rx-4],[z-rz+4,z+rz-4],h-20,h,"polished_blackstone_bricks","chiseled_deepslate",2)
        m.stepped_roof(s,x,z,rx+1,rz+1,h,7,"deepslate_tile","polished_basalt")
        s.fill(x-1,h-11,z-1,x+1,h,z+1,"chain")
        for y in range(7):
            m.circular_band(s,x,z,7-y//2,h-18+y,"oxidized_cut_copper",2)
        s.block(x,h-19,z,"bell")
    for z in (5,12):
        for x in range(-36,33):
            h=40+round(14*((x+2)/34)**2)
            s.block(x,h,z,"polished_blackstone")
            if x%4==0:s.fill(x,35,z,x,h-1,z,"chain")
    workroom(s,24,19,53,12,8,"deepslate_bricks","warped_planks",p.light,"lectern")


def dig(s,p):
    # Upright strata form an exposed archaeological section. Offset openings line
    # up only along the excavated gallery; a surviving stepped roof covers one end.
    for ix,(x,z,rx,rz,base,h) in enumerate([(-33,0,22,21,4,27),(23,4,29,22,4,35),(-20,22,22,16,17,43),(7,27,16,15,35,57)]):
        battered(s,x,z,rx,rz,base,h,"cut_sandstone","red_sandstone",p.light)
        if ix%2==0:
            for y in range(h-6,h+3):
                s.fill(x-rx,y,z-rz,x-rx+5+(y-h+6),y,z-rz+5,"air")
    for x,z,h in [(-38,-16,36),(-11,1,49),(13,16,62)]:
        m.arch(s,x,z,15,5,h-12,h,4,"smooth_sandstone","chiseled_sandstone")
    for x,z,h in [(-42,14,48),(36,-10,26),(32,23,63)]:
        m.line(s,(x,3,z),(x+5,h,z+2),"cut_sandstone",2)
        s.fill(x+1,h,z-1,x+8,h+2,z+5,"red_sandstone")
    workroom(s,7,23,43,11,6,"cut_sandstone","stripped_acacia_log",p.light,"cartography_table")


CIRCUITS = {
    "ahri":Circuit("千灯月见山宫",(),(-44,33,26),((6,52,26),(6,52,32)),((42,40,32),(42,27,-14)),((-44,14,-14),)),
    "garen":Circuit("峭壁王冠城",(),(44,35,28),((-9,55,28),(-9,55,22)),((-39,40,22),(-39,21,-17)),((44,19,-17),)),
    "ornn":Circuit("山心铸炉城",(),(-45,38,24),((-8,49,24),(-8,49,18)),((36,39,18),(36,23,-18)),((-45,19,-18),)),

    "lux":Circuit("天穹子午仪",((41,25,-20),),(-27,48,-20),((-27,58,12),(0,58,12)),((0,42,35),(41,29,35)),()),
    "ashe":Circuit("霜脊万梁王庭",(),(-42,30,22),((10,48,22),(10,48,27)),((42,38,27),(42,24,-16)),((-42,14,-16),)),
    "yasuo":Circuit("云渡三重剑山",((-44,23,13),),(-17,32,13),((-17,32,23),(24,47,23)),((46,49,23),(46,29,-16)),((-44,15,-16),)),
    "leona":Circuit("列日登神阶",((44,25,-21),),(-30,42,-21),((-30,50,21),(0,50,21)),((0,50,32),(44,32,32)),()),
    "diana":Circuit("双月回湾圣所",((-42,23,15),),(-15,34,15),((-15,34,25),(18,51,25)),((43,44,25),(43,27,-16)),((-42,15,-16),)),
    "nami":Circuit("鲸脊潮汐宫",((43,23,-17),),(16,34,-17),((16,55,24),(-7,55,24)),((-40,40,24),(-40,36,36)),((43,30,36),)),
    "sona":Circuit("千席弦海剧场",(),(-44,31,21),((2,46,21),(2,46,29)),((39,38,29),(39,23,-16)),((-44,13,-16),)),
    "vi":Circuit("皮城万铆总装坞",((44,27,23),),(15,33,23),((-6,46,23),(-6,46,14)),((-43,30,14),(-43,21,-15)),((44,16,-15),)),
    "zyra":Circuit("三境母株天宫",(),(44,32,21),((0,52,21),(0,52,29)),((-37,42,29),(-37,25,-17)),((44,16,-17),)),
    "thresh":Circuit("渡夜十二钟座",((-41,27,-17),),(-13,41,-17),((-13,53,19),(24,53,19)),((24,53,29),(-41,34,29)),()),
    "ezreal":Circuit("断层日历神城",((44,24,15),),(22,32,15),((22,35,23),(7,43,23)),((-40,33,23),(-40,22,-19)),((44,14,-19),)),
}
BUILDERS = {
    "ahri": shrine, "lux": observatory, "ashe": icehall, "garen": keep,
    "yasuo": wind, "leona": sundial, "diana": lunar, "nami": ocean,
    "sona": amphitheatre, "vi": assembly, "ornn": forge, "zyra": botanical,
    "thresh": bells, "ezreal": dig,
}


def create(hero):
    p=PLANS[hero];d=m.HALLS[hero];plan=CIRCUITS[hero]
    def empty():
        return Site(165,165,p.wall,p.path,footing=6,prepare=False,centered=True)
    base=empty()
    precincts.great_hall(base,p,hero,principal(p,hero,False))
    vintage=empty()
    previous=principal(p,hero,True)
    precincts.great_hall(vintage,p,hero,previous)
    shell=empty()
    BUILDERS[hero](shell,p)
    # Replace the former central crown. All earlier templates remain intact on disk.
    after=empty()
    after.blocks.update(vintage.blocks)
    for (x,y,z),v in previous.blocks.items():
        if y>d.floor+d.climb+6 and abs(x)<31 and -27<z<29 and v[0]!="air":
            after.block(x,y,z,"air")
    # Maintain the historic stair and its headroom, including the upper work balcony.
    sign=1 if d.stair_x>0 else -1
    upper=d.floor+d.climb
    end_z=d.front+8+d.climb+2
    original_stops=[m.INTERIORS[hero],*precincts.wing_stops(hero)]
    for (x,y,z),block in shell.blocks.items():
        if abs(x-d.stair_x)<=3 and d.front+5<=z<=end_z+5 and y<=upper+4:continue
        if abs(z-end_z)<=3 and 11<=sign*x<=d.half_width+16 and upper-1<=y<=upper+4:continue
        if any(abs(x-a)<=2 and abs(z-c)<=2 and b-1<=y<=b+3 for a,b,c in original_stops):continue
        if abs(x)<=6 and d.front-6<=z<=0 and y<=d.floor+6:continue
        after.blocks[x,y,z]=block
    route_layer=empty()
    nodes=circuit(route_layer,p,hero,plan)
    # Cross the threshold at grade and branch into the original stair foot.
    # Keep this low arcade open beneath any new pylon placed against the facade.
    foot = d.front + 6
    wing_x=-sign*(d.half_width+8)
    for x in range(min(wing_x,d.stair_x)-1,max(wing_x,d.stair_x)+2):
        for z in range(foot-1,foot+2):
            route_layer.block(x,d.floor,z,p.path if x%8 else p.light)
            route_layer.fill(x,d.floor+1,z,x,d.floor+4,z,"air")
    for z in range(d.front,foot+1):
        for x in range(-2,3):
            route_layer.block(x,d.floor,z,p.path)
            route_layer.fill(x,d.floor+1,z,x,d.floor+4,z,"air")
    for z in range(foot,-5):
        for x in range(wing_x-1,wing_x+2):
            route_layer.block(x,d.floor,z,p.light if z%8==0 else p.path)
            route_layer.fill(x,d.floor+1,z,x,d.floor+4,z,"air")
    # Local terrain can intrude through explicit air in the original platform.
    # Reserve both upper workshop positions and the entire three-wide connection.
    for xx in range(14,d.half_width+14):
        for zz in range(end_z,end_z+3):
            route_layer.block(sign*xx,upper,zz,p.light if xx%7==0 and zz==end_z else p.path)
            route_layer.fill(sign*xx,upper+1,zz,sign*xx,upper+4,zz,"air")
    if hero == "thresh":
        # The belfry sits low against a hillside. Keep natural stone from closing
        # the three approach treads, the nave aisle and the original tower stair.
        for z in range(d.front-d.floor-1, m.INTERIORS[hero][2]+2):
            tread = min(d.floor, max(1, z-d.front+d.floor+1))
            route_layer.fill(-3,tread+1,z,3,tread+4,z,"air")
        for k in range(-2,d.climb+3):
            tread = d.floor + min(d.climb,max(0,k+1))
            z = d.front + 8 + k
            route_layer.fill(d.stair_x-1,tread+1,z,d.stair_x+1,tread+4,z,"air")
    after.blocks.update(route_layer.blocks)
    # The original landing has a workshop on its inward side; keep that destination distinct.
    # A real standing area at each summit looks out over the high nave.
    x,y,z=plan.summit[0]
    for dx in range(-2,3):
        for dz in range(-2,3):
            after.block(x+dx,y,z+dz,p.path if (dx,dz)!=(2,2) else p.light)
            after.fill(x+dx,y+1,z+dz,x+dx,y+4,z+dz,"air")
    return base,after,shell,nodes,route_layer,previous


def export(heroes=None):
    for site,hero,*_ in SITES:
        if hero not in BUILDERS or heroes is not None and hero not in heroes:continue
        p=PLANS[hero];node=stops(TRAILS[hero])["h"]
        base,after,shell,nodes,route,previous=create(hero)
        path=DATA/f"worldgen/structure/{site}.json"
        cfg=json.loads(path.read_text());tiles=defaultdict(list)
        for x,y,z in base.blocks.keys()|after.blocks.keys():
            state=after.blocks.get((x,y,z),AIR)
            if state==base.blocks.get((x,y,z),AIR) and (x,y,z) not in route.blocks:continue
            wx,wz=node.point(x,z);wy=node.rise+6+y
            assert -136<=wx<=135 and -136<=wz<=135 and 0<=wy<HEIGHT,(hero,(x,y,z),(wx,wy,wz))
            tx=(wx+8)//16*16-8;tz=(wz+8)//16*16-8
            name,props,nbt=state
            tiles[tx,tz].append(((wx-tx,wy,wz-tz),(name,facing(props,node.rotation),nbt)))
        cfg["monumental"]=True
        cfg["main_hall"]=[dict(x=x,z=z,width=16,depth=16) for x,z in sorted(tiles)]
        directory=DATA/f"structure/precincts/{site}/megastructures"
        keep=set()
        for (x,z),records in sorted(tiles.items()):
            target=directory/f"{x}_{z}.nbt";keep.add(target)
            write_section(target,[16,HEIGHT,16],records,[])
        for obsolete in set(directory.glob("*.nbt"))-keep:obsolete.unlink()
        path.write_bytes((json.dumps(cfg,indent=2,ensure_ascii=False)+"\n").replace("\n","\r\n").encode())
        physical={pos for pos,v in shell.blocks.items() if v[0]!="air" and after.blocks.get(pos)==v}
        physical.update(pos for pos,v in after.blocks.items() if v[0]!="air" and
                        pos in previous.blocks)
        bb=[max(a)-min(a)+1 for a in zip(*physical)]
        print(hero,bb[0],bb[2],bb[1],max(q[1] for q in nodes)-m.HALLS[hero].floor,
              len(tiles),sum(len(a) for a in tiles.values()),flush=True)


if __name__=="__main__":
    export(set(sys.argv[1:]) or None)
