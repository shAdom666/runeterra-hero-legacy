"""The outer harbour, furnace shoulder and belfry bridge. Coordinates are local feet."""
from road_deck import lay_deck


def build_outer(hero, route):
    deck, edge, support, lamp = {
        'nami': ('warped_planks', 'prismarine_bricks', 'dark_prismarine', 'sea_lantern'),
        'ornn': ('polished_basalt', 'cut_copper', 'polished_blackstone_bricks', 'ochre_froglight'),
        'thresh': ('deepslate_tiles', 'polished_deepslate', 'deepslate_bricks', 'verdant_froglight'),
    }[hero]
    blocks, floors = lay_deck(route, deck, edge, support, lamp)

    def put(x, y, z, name):
        blocks[x,y,z] = (name, (), None)

    def pillar(x, z, bottom, top, material):
        for y in range(bottom, top+1):
            # Only span a path above a player's standing clearance.
            if (x,z) not in floors or y >= floors[x,z][0]+4 or y < floors[x,z][0]-2:
                put(x, y, z, material)

    if hero == 'nami':
        # Tide staffs seen from both quay and ice. The two sides of the mast carry
        # unequal folded sails so the harbour mouth reads even without colour.
        for z in (-44, -50):
            pillar(89,z,5,21,'stripped_warped_stem')
            for y in (12,15,18,21):
                put(89,y,z,lamp if y==21 else 'calcite')
        pillar(114,-54,3,32,'stripped_warped_hyphae')
        for side, reach in ((-1,7),(1,4)):
            for i in range(1,reach+1):
                pillar(114,-54+side*i,19+i//2,31-i,'white_wool' if i%4 else 'cyan_wool')
        for z in range(-49,-16):
            if z%5 in (0,1):
                put(110,route['main'][3][1]-2,z,'cyan_stained_glass')
            if z%6==0:
                pillar(113,z,3,16,'prismarine_bricks')
                put(113,17,z,lamp)
        for x in range(86,96):
            pillar(x,-30,8,12,'prismarine_bricks')
            put(x,13,-30,'cyan_stained_glass')
        # Floor windows are flush and have a clear pane below the walking block.
        for z in range(-45,-19,6):
            for x in (109,110,111):
                y=floors[x,z][0]
                put(x,y-1,z,'light_blue_stained_glass');put(x,y-2,z,'glass')
                put(x,y-3,z,lamp if x==109 else 'air')
    elif hero == 'ornn':
        # The traverse passes between offset buttresses, then under two hammer ribs.
        for x in (31,37):
            for z in (-55,-63,-70):
                pillar(x,z,14,35,'polished_blackstone_bricks')
                pillar(x,z,34,36,'cut_copper')
        for z in (-55,-70):
            for x in range(31,38):
                put(x,36+int(32<x<36),z,'polished_blackstone')
            put(34,35,z,lamp)
        for i in range(9):
            for off in range(3):
                pillar(47+off,-41+i,16,29-abs(4-i),'basalt')
        for z in (-32,-37,-45):
            pillar(47,z,21,31,'polished_blackstone_bricks')
            put(47,32,z,lamp)
        for z in range(-49,-42):
            pillar(28,z,15,28,'tuff_bricks')
            put(28,29,z,'exposed_cut_copper')
    else:
        # Suspended chains dip toward midspan; open sightlines frame the belfry.
        for x in (82,102):
            for z in (37,43):
                pillar(x,z,5,33,'deepslate_tiles')
                pillar(x,z,32,35,'chiseled_deepslate')
                put(x,36,z,lamp)
        for x in range(82,103):
            y=32-min(x-82,102-x)//2
            for z in (37,43):
                put(x,y,z,'polished_blackstone')
                if x%4==0:
                    pillar(x,z,23,y-1,'chain')
                    put(x,22,z,lamp)
        for z in range(22,36):
            if z%3==0:
                pillar(108,z,9,24,'deepslate_bricks')
                put(108,25,z,'soul_lantern')
        for x in range(82,91):
            if x%3==0:
                pillar(x,23,12,19,'chiseled_deepslate')
                put(x,20,23,lamp)
    for x,y,z in (route['cut'][0],route['cut'][-1]):
        put(x,y-1,z,lamp)
    return blocks
