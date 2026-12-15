"""Wind Gate and Seed Vault, staged outside the two original galleries."""
from math import atan2, cos, pi, sin, sqrt

from road_deck import lay_deck


def build_court(hero, route):
    wind = hero == 'yasuo'
    frame, roof, seam, glazing, deck, lamp = (
        ('stripped_dark_oak_log', 'dark_prismarine', 'bamboo_block',
         'cyan_stained_glass', 'spruce_planks', 'ochre_froglight') if wind else
        ('dark_oak_wood', 'orange_stained_glass', 'red_stained_glass',
         'lime_stained_glass', 'jungle_planks', 'shroomlight'))
    road, floors = lay_deck(route, deck, 'bamboo_mosaic' if wind else 'mossy_stone_bricks', frame, lamp)
    limit = 65 if wind else 19
    reserved = set() if wind else {(-53, 10, -21)}
    detail = {}

    def valid(x, y, z):
        return -136 <= x < limit and -136 <= z <= 135 and 0 <= y <= 86 and (x,y,z) not in reserved

    def put(x, y, z, name):
        lane = floors.get((x, z))
        if valid(x, y, z) and (lane is None or not lane[0] - 2 <= y <= lane[0] + 4):
            detail[x,y,z] = (name, (), None)

    def line(a, b, name):
        dx,dy,dz = (b[i]-a[i] for i in range(3))
        size = max(abs(dx),abs(dy),abs(dz),1)
        for i in range(size+1):
            put(a[0]+round(dx*i/size), a[1]+round(dy*i/size), a[2]+round(dz*i/size), name)

    def platform(x0, x1, z0, z1, level):
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                put(x,level-2,z,frame)
                put(x,level-1,z,lamp if (x+3*z)%13==0 else deck)
                for y in range(level,level+4):
                    put(x,y,z,'air')

    if wind:
        # Three dark, differently pitched hipped roofs over a southward wind axis.
        # The original road stays visible from beneath and never becomes a tunnel.
        for y,hx,hz in ((31,14,7),(38,11,6),(45,8,4)):
            for u in range(-hx,hx+1):
                for v in range(-hz,hz+1):
                    edge = min(hx-abs(u),hz-abs(v))
                    eave = max(0,abs(u)-(hx-3))*max(0,abs(v)-(hz-2))
                    top = y + min(4,edge) + (eave+1)//2
                    put(24+u,top,v,seam if edge==0 else roof)
                    if edge <= 1 or u%5==0:
                        put(24+u,top-1,v,frame)
            for x in (24-hx+2,24+hx-2):
                for z in (-hz+2,hz-2):
                    low=18 if y==31 else y-7
                    for h in range(low,y):
                        put(x,h,z,lamp if h==y-3 else frame)
                        if h<y-4 and y==31:
                            put(x+(1 if x>24 else -1),h,z,seam)
            for x in range(24-hx+3,24+hx-2):
                for z in (-hz+2,hz-2):
                    put(x,y-2,z,frame)
        for s in (-1,1):
            for j in range(10):
                x=24+s*(7+j//3); z=-7-j
                for y in range(20,25+min(2,j//4)):
                    if (y+j)%4!=0:
                        put(x,y,z,seam)
                put(x,20,z,frame)
                if j%3==0:
                    put(x,26,z,lamp)
        # The balcony is attached to the north carriageway along three worked risers.
        for z in range(5,9):
            platform(37,41,z,z,22+min(3,z-5))
        platform(34,44,9,14,25)
        for x in (34,44):
            for z in (9,14):
                for y in range(15,28):
                    if y<24 or y>=25:
                        put(x,y,z,frame)
                put(x,28,z,lamp)
        for x in range(34,45):
            put(x,25,14,'spruce_fence')
        for x in (34,44):
            for z in range(9,14):
                put(x,25,z,'spruce_fence')
        line((39,25,12),(39,31,12),frame)
        put(39,31,12,lamp)
        for (dx,dy) in ((1,0),(0,-1),(-1,0),(0,1)):
            line((39+dx,31+dy,12),(39+4*dx,31+4*dy,12),seam)
            line((39+2*dx,31+2*dy,12),(39+4*dx-dy,31+4*dy+dx,12),'white_wool')
        # Bamboo shortcut posts leave an unambiguous view of the lit footpath.
        for x,z in ((4,-5),(14,5),(20,17),(29,17),(34,23)):
            for y in range(15,24):
                put(x,y,z,frame if y<22 else seam)
            put(x,24,z,lamp)
    else:
        # Join three elliptical shells before putting glass on their exterior.
        # This leaves a single continuous room, rather than glass walls between petals.
        petals=(( -15,12,11,9,24),(-25,7,9,9,14),(-5,18,9,8,17))
        def cell(x,z,h):
            return any(((x-cx)/rx)**2+((z-cz)/rz)**2+(h/height)**2<=1
                       for cx,cz,rx,rz,height in petals)
        for x in range(-35,5):
            for z in range(-3,27):
                if cell(x,z,0):
                    put(x,18,z,frame)
                    put(x,19,z,lamp if (x+2*z)%19==0 else deck)
                    for y in range(20,24):
                        put(x,y,z,'air')
                for h in range(1,25):
                    if not cell(x,z,h):
                        continue
                    edge=any(not cell(x+dx,z+dz,h+dy) for dx,dz,dy in
                             ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1)))
                    if not edge or (x<=-28 and abs(z-7)<=2 and h<=6):
                        continue
                    angle=atan2((z-12)/9,(x+15)/11)
                    rib=abs(sin(4*angle))<0.18
                    color=frame if rib or h==1 else glazing if h<7 else roof if h<16 else seam
                    put(x,19+h,z,color)
        for x in range(-41,-27):
            level=19+int(x>=-37)
            platform(x,x,5,9,level)
        for z in range(4,12):
            platform(-40,-36,z,z,19)
        for x,z in ((-32,4),(-32,10),(-9,16),(-8,21)):
            for y in range(20,24):
                put(x,y,z,frame)
            put(x,24,z,lamp)
        for x,z in ((-24,13),(-23,15),(-19,18),(-7,20),(-4,18)):
            for j in (-1,0,1):
                put(x+j,20,z,'moss_block')
            put(x,21,z,'flowering_azalea')
        # Pointed seed husk beside the low route, visible through the root arch.
        for yy in range(14):
            radius=max(0,4-abs(yy-5)//2)
            for u in range(-radius,radius+1):
                for v in range(-radius,radius+1):
                    if abs(u)+abs(v)==radius:
                        put(-55+u,15+yy,18+v,roof if (u+v)%3 else seam)
            put(-55,15+yy,18,lamp)
        for sign in (-1,1):
            line((-60,11,18+sign*5),(-57,22,18+sign*3),frame)
            line((-57,22,18+sign*3),(-55,28,18),frame)
        for z in range(4,11):
            level=floors.get((-48,z),(16,''))[0]
            for u in range(-6,7):
                y=level+6+round(4*sqrt(max(0,1-(u/6)**2)))
                put(-48+u,y,z,frame if z in (4,7,10) else glazing)
                if abs(u)==6:
                    for h in range(level-5,y):
                        put(-48+u,h,z,frame)
                if u in (-3,3) and z in (4,10):
                    put(-48+u,y-1,z,lamp)
    detail.update({(x,y,z):state for (x,y,z),state in road.items() if valid(x,y,z)})
    return detail
