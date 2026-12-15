"""The Cherry-Moon Causeway and Amber Excavation, outside legacy galleries."""
from math import hypot

from road_deck import lay_deck


def build_court(hero, route):
    cherry = hero == 'ahri'
    frame, roof, trim, glass, deck, light = (
        ('stripped_cherry_log', 'dark_oak_planks', 'cherry_planks',
         'pink_stained_glass', 'smooth_quartz', 'pearlescent_froglight') if cherry
        else ('cut_sandstone', 'weathered_cut_copper', 'orange_terracotta',
              'yellow_stained_glass', 'smooth_sandstone', 'ochre_froglight'))
    road, floors = lay_deck(route, deck, trim, frame, light)
    limit = 29 if cherry else 58
    art = {}

    def valid(x,y,z):
        return -136<=x<limit and -136<=z<=135 and 0<=y<=83

    def put(x,y,z,material):
        lane=floors.get((x,z))
        if valid(x,y,z) and (lane is None or not lane[0]-2<=y<=lane[0]+4):
            art[x,y,z]=(material,(),None)

    def box(x0,x1,y0,y1,z0,z1,material):
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                for z in range(z0,z1+1):
                    put(x,y,z,material)

    def tread(x0,x1,z0,z1,y,material):
        box(x0,x1,y-2,y-2,z0,z1,frame)
        box(x0,x1,y-1,y-1,z0,z1,material)
        box(x0,x1,y,y+3,z0,z1,'air')

    if cherry:
        # Twin portals give the gate-house a traversable volume, not just a facade.
        for px in (-4,4):
            for pz in (23,35):
                box(px-1,px+1,12,29,pz-1,pz+1,frame)
                box(px-1,px+1,19,20,pz-2,pz+2,trim)
                box(px-2,px+2,28,29,pz-1,pz+1,trim)
                for z in (pz-2,pz+1):
                    box(px-1,px,24,26,z,z+1,glass)
                    box(px-1,px,25,25,z,z+1,light)
            box(px-1,px+1,29,30,22,36,frame)
            for z in (24,34):
                box(px-1,px+1,27,28,z,z,trim)
        # The eaves climb toward the central ridge but curl toward distant corners.
        for cx,half_x,half_z,base in ((0,7,10,30),(0,5,8,35)):
            for dx in range(-half_x,half_x+1):
                for dz in range(-half_z,half_z+1):
                    shoulder=min(half_x-abs(dx),half_z-abs(dz))
                    corner=max(0,abs(dx)-half_x+2)*max(0,abs(dz)-half_z+3)
                    top=base+min(4,shoulder)+(corner+2)//3
                    put(cx+dx,top,29+dz,trim if shoulder==0 else roof)
                    if shoulder<=1 or dx%4==0:
                        put(cx+dx,top-1,29+dz,frame)
            box(cx-2,cx+2,base-2,base-1,22,36,frame)
        # A gilded half-panel around a luminous moon is readable from the west.
        for up in range(-8,9):
            for side in range(-8,9):
                r=hypot(up,side)
                if 6.1<=r<=7.9:
                    for x in (-2,-1):
                        put(x,38+up,29+side,light if (up+side)%3==0 else deck)
                elif 3.8<=r<6.1 and hypot(up-1,side-3)>5.2:
                    put(-1,38+up,29+side,glass)
        for s in (-1,1):
            for x in (-22,-15,-10,11,17,23):
                z=29+s*4
                box(x,x,15,21,z,z,frame)
                put(x,22,z,light)
                put(x,23,z,glass)
        tread(-10,-6,22,26,21,trim)
        tread(-9,-7,26,28,21,trim)
        for x in range(-10,-5):
            put(x,21,22,'cherry_fence')
        for x in (-10,-6):
            for z in range(23,27):
                put(x,21,z,'cherry_fence')
        # The lower crossing overlooks a sunken glass mosaic. No free fluids.
        for x in range(11,26):
            for z in range(23,36):
                u,v=x-18,z-29
                edge=max(abs(u)-7,abs(v)-6,abs(u)+abs(v)-11)
                if edge>0:
                    continue
                crescent=hypot(u,v)<=4.7 and hypot(u-2,v+1)>3.8
                put(x,15,z,frame if edge==0 else 'black_concrete')
                put(x,16,z,deck if edge==0 else light if crescent else 'magenta_stained_glass')
                if edge<0:
                    put(x,17,z,glass if crescent else 'purple_stained_glass')
                elif (x+z)%5==0:
                    put(x,17,z,light)
        for x in (-46,-36,-24,-12,0,12):
            box(x,x,15,18,40,40,frame)
            put(x,19,40,light)
    else:
        # Three receding strata north of the actual east-west gallery approach.
        for tier in range(3):
            hx,hz=17-4*tier,12-3*tier
            bottom=15+tier*4
            for x in range(34-hx,35+hx):
                for z in range(-38-hz,-37+hz):
                    rim=max(abs(x-34)-hx,abs(z+38)-hz)
                    landing=abs(x-34)<=5 and z>=-39
                    if landing:
                        continue
                    if rim>=-1 or tier==0 and (x-34)%6==0:
                        for y in range(bottom,bottom+4):
                            put(x,y,z,trim if y==bottom+(0 if tier%2 else 2) else frame)
                    put(x,bottom+3,z,roof if rim==0 else deck)
            for x in (34-hx+2,34+hx-2):
                for z in (-38-hz+1,-38+hz-2):
                    for y in range(bottom-2,bottom+5):
                        width=max(1,2-(y-bottom+2)//4)
                        box(x-width,x+width,y,y,z-1,z+1,frame if y%4 else trim)
        # A wide continuous stair draws the visitor up from the bottom platform.
        for j in range(18):
            z=-24-j
            level=17+min(12,round(j*12/17))
            tread(29,39,z,z,level,deck)
            for x in (28,40):
                box(x,x,14,level,z,z,frame)
                put(x,level,z,light if j%4==1 else roof)
        tread(24,44,-46,-41,29,deck)
        for x,z in ((25,-44),(43,-44)):
            box(x-1,x+1,27,37,z-2,z+1,frame)
            box(x-2,x+2,28,28,z-2,z+1,trim)
            box(x-2,x+2,37,38,z-1,z+1,roof)
            put(x,35,z+2,light)
        box(25,43,37,39,-45,-43,frame)
        box(24,44,40,40,-46,-42,roof)
        box(31,37,38,39,-42,-42,trim)
        # Amber survey forum between descending avenues; bedding reads in section.
        for x in range(10,31):
            for z in range(-19,-8):
                edge=min(x-10,30-x,z+19,-9-z)
                level=17+max(0,3-edge)
                if z<=-18 and abs(x-20)<=2:
                    level=17
                tread(x,x,z,z,level,deck)
                if edge<3:
                    for y in range(13,level-1):
                        put(x,y,z,trim if y%3==1 else frame)
                if edge==0 and (x+z)%7==0:
                    put(x,level,z,light)
        for x in (14,20,26):
            for y in range(17,22):
                put(x,y,-13,frame)
            put(x,22,-13,light)
            put(x,23,-13,glass)
        for x in (-24,-16,-8,0,8,16,24):
            for z in (-25,-19):
                box(x,x,14,19,z,z,frame)
                put(x,20,z,light)
    art.update({(x,y,z):state for (x,y,z),state in road.items() if valid(x,y,z)})
    return art
