"""Two original arrival courts for the keep and the music pavilion."""
from road_deck import lay_deck


def build_keep(route):
    blocks, floors = lay_deck(route, 'stone_bricks', 'smooth_stone', 'andesite', 'ochre_froglight')

    def put(x,y,z,name):
        # Preserve the walker's floor, headroom and banked corner treads.
        f=floors.get((x,z))
        if f and f[0]-2 <= y < f[0]+4:
            return
        blocks[x,y,z] = (name, (), None)

    def sentry(cx,cz,height,door_side):
        # Hollow sentry room. Both its sill and the centre of the adjoining
        # road are level. Give the paired towers different rooflines.
        for dx in range(-3,4):
            for dz in range(-3,4):
                x,z=cx+dx,cz+dz
                wall=max(abs(dx),abs(dz))==3
                for y in range(8,14):
                    if wall or y==13:put(x,y,z,'andesite')
                for y in range(14,height+1):
                    door=dz==door_side*3 and abs(dx)<=1 and y<=17
                    slit=abs(dx)==3 and dz==0 and y in (17,18,22,23)
                    if door or slit or (not wall and y<height):
                        mat='air'
                    else:
                        mat='chiseled_stone_bricks' if y in (14,height-1) else 'stone_bricks'
                    put(x,y,z,mat)
                if wall and (dx+dz)%3!=0:
                    put(x,height+1,z,'polished_andesite')
        put(cx,height-1,cz,'ochre_froglight')
        put(cx-2,14,cz,'barrel')
        put(cx+2,14,cz,'spruce_stairs')
        for z in range(min(cz+3*door_side,91),max(cz+3*door_side,91)+1):
            for x in range(cx-1,cx+2):
                put(x,13,z,'smooth_stone')
                for y in range(14,18):put(x,y,z,'air')

    sentry(-51,83,27,1)
    sentry(-51,99,32,-1)
    for z in range(86,97):
        soffit=20+max(0,3-abs(z-91)//2)
        for x in range(-53,-48):
            for y in range(soffit,26):
                put(x,y,z,'stone_bricks' if x!=-53 else 'polished_andesite')
            if x in (-53,-49) and z%3:put(x,26,z,'stone_bricks')
    # Ochre pennants carried away from the road on the western tower.
    for y in range(33,42):put(-51,y,99,'dark_oak_fence')
    for dx in range(1,8):
        for y in range(38+dx//4,42):
            put(-51-dx,y,99,'yellow_wool' if dx in (2,6) else 'blue_wool')

    # A shield standard at the inner turn is readable from the opposite ramp.
    for y in range(21,43):put(-11,y,103,'stripped_dark_oak_log')
    shield=('.........', '..#####..', '..#####..', '..#####..',
            '...###...', '....#....', '.........')
    for row,pattern in enumerate(shield):
        for col,pixel in enumerate(pattern):
            put(-12-col,41-row,103,'white_wool' if pixel=='#' else 'blue_wool')
    put(-11,43,103,'gilded_blackstone')

    # The west crossing rests on piers with real open arches beneath the deck.
    for x in range(-45,-25):
        y=floors[x,109][0]
        for z in (106,112):
            put(x,y-1,z,'polished_andesite')
            put(x,y,z,'stone_bricks')
            if x%4 in (0,1):put(x,y+1,z,'chiseled_stone_bricks')
            gap=abs((x+46)%8-4)
            for h in range(y-2-gap,y-1):put(x,h,z,'stone_bricks')
            if gap==4:
                for h in range(11,y-2):put(x,h,z,'andesite')
    # The runners take cover inside the retaining wall rather than climbing the parapet.
    for x in range(-34,-27):
        y=floors[x,99][0]
        for z in (97,101):
            if x%3==0:
                for h in range(y-3,y+5):put(x,h,z,'stone_bricks')
        for z in range(97,102):
            put(x,y+4,z,'polished_andesite')
            if x%4==0:put(x,y+5,z,'chiseled_stone_bricks')
    for x,z in ((-46,91),(-25,99)):
        y=floors[x,z][0]
        blocks[x,y-1,z]=('gilded_blackstone',(),None)
    return blocks


def build_pavilion(route):
    blocks,floors=lay_deck(route,'birch_planks','stripped_cherry_wood','dark_oak_planks','pearlescent_froglight')

    def put(x,y,z,name):
        f=floors.get((x,z))
        if f and f[0]-2 <= y < f[0]+4:
            return
        blocks[x,y,z]=(name,(),None)

    # Mark the path split with an instrument small enough to read from ground level.
    for x in range(-18,-11):
        put(x,13,91,'stripped_cherry_wood')
    for x in (-18,-12):
        for y in range(14,19):put(x,y,91,'cherry_wood')
    for x in range(-17,-12):
        put(x,18,91,'stripped_cherry_wood')
        if x%2:
            for y in range(14,18):put(x,y,91,'chain')
    put(-15,12,91,'pearlescent_froglight')

    # Four contiguous seating tiers, opening towards the eastern soundboard.
    # The stepped ends bend towards the orchestra and meet the western aisle.
    for row in range(4):
        for z in range(53+row,76-row):
            curve=max(0,abs(z-64)-5)//3
            x=-23-2*row+curve
            y=14+row
            for dx in (0,1):
                for h in range(10,y):put(x+dx,h,z,'dark_oak_planks')
                put(x+dx,y-1,z,'cherry_planks' if dx else 'stripped_cherry_wood')
                for h in range(y,y+4):put(x+dx,h,z,'air')
            if abs(z-64)>1 and z%7!=0:
                put(x,y,z,'cherry_slab')
    # A level orchestra floor reaches the shortcut; the apron narrows as it
    # meets the old garden. Only carve the immediate standing space.
    for z in range(57,72):
        width=7-min(4,max(0,abs(64-z)-3))
        for x in range(-13-width,-12+width):
            put(x,10,z,'dark_oak_planks');put(x,11,z,'birch_planks')
            for y in range(12,16):put(x,y,z,'air')
    # Give the orchestra and seating a continuous side aisle. A player can
    # climb from the low stage to the western main walk without leaving the court.
    for x in range(-36,-16):
        y=min(16,12+max(0,-19-x)//3)
        for z in range(68,71):
            put(x,y-2,z,'dark_oak_planks')
            put(x,y-1,z,'birch_planks')
            for h in range(y,y+4):put(x,h,z,'air')
    # Footlights are flush with the existing walking surfaces. On wooded
    # hills the terrain can roof the stage without hiding the aisle in darkness.
    for x,z in ((-19,69),(-25,69),(-31,69),(-14,65),(-14,60),(-9,64)):
        y=min(16,12+max(0,-19-x)//3) if z==69 else 12
        put(x,y-1,z,'pearlescent_froglight')
    # North of the floor, a fan of nine separate strings and flaring ribs forms
    # a recognizable lyre against the music hall. Leave gaps between the ribs.
    for i in range(-4,5):
        foot=-13+i;top=31+abs(i)
        for y in range(12,top+1):
            drift=(abs(i)*(y-12))//12
            x=foot+(drift if i>0 else -drift if i<0 else 0)
            put(x,y,54,'stripped_cherry_wood' if i%2==0 else 'oxidized_copper')
            if y>12:put(x,y-1,54,'stripped_cherry_wood' if i%2==0 else 'oxidized_copper')
            if i and y%5==0:put(x,y,53,'sea_lantern' if abs(i)==4 else 'pink_stained_glass')
        put(x,top+1,54,'pearlescent_froglight')
    for x in range(-23,-2):
        y=29+abs(x+13)//3
        put(x,y,55,'dark_prismarine')
    # A dry side passage, framed with low overhanging sounding boards. Its
    # openings face the original thresholds, not an instrument puzzle.
    for x in range(5,18):
        y=floors[x,63][0]
        for z in (61,65):
            if x%5==0:
                for h in range(y-2,y+5):put(x,h,z,'stripped_birch_wood')
        if x%3!=0:
            for z in range(61,66):put(x,y+4,z,'cherry_planks')
        if x%5==0:put(x,y+4,63,'pearlescent_froglight')
    for x,z in ((-14,87),(19,63)):
        y=floors[x,z][0];blocks[x,y-1,z]=('pearlescent_froglight',(),None)
    return blocks
