"""Layouts for the larger mentor homes. Each builder returns the mentor's meeting spot."""


def fox_shrine(s):
    # The two reflecting gardens frame a continuous path from the torii to the altar.
    s.fill(12, 1, 1, 16, 1, 23, "smooth_quartz")
    for x in (7, 21):
        s.rim(x-4, 1, 6, x+4, 13, "mossy_stone_bricks")
        s.fill(x-3, 1, 7, x+3, 1, 12, "water")
        s.fill(x-1, 1, 9, x+1, 1, 11, "grass_block")
        s.post(x, 10, 6, "cherry_log")
        for y, radius in ((6, 2), (7, 3), (8, 2)):
            for dx in range(-radius, radius+1):
                for dz in range(-radius, radius+1):
                    if abs(dx)+abs(dz) <= radius+1:
                        s.block(x+dx, y, 10+dz, "cherry_leaves", persistent="true")
        for z in (5, 14):
            s.lantern(x, z)
    for x in (8, 20):
        s.post(x, 3, 7, "stripped_mangrove_log")
        s.block(x, 2, 3, "polished_blackstone")
    s.fill(7, 6, 3, 21, 6, 3, "mangrove_planks")
    s.fill(6, 8, 3, 22, 8, 3, "mangrove_planks")
    s.fill(5, 9, 3, 23, 9, 3, "dark_oak_slab")
    s.frame(5, 16, 23, 23, 7, "stripped_cherry_log")
    s.hip(3, 14, 25, 25, 8, "dark_prismarine", 3)
    s.frame(9, 17, 19, 22, 12, "cherry_planks")
    s.hip(7, 15, 21, 24, 13, "cherry", 4)
    for x in (7, 21):
        s.fill(x, 2, 18, x, 2, 22, "cherry_stairs", facing="east" if x == 7 else "west")
    s.fill(11, 2, 22, 17, 2, 22, "smooth_quartz")
    for x in (11, 17):
        s.block(x, 3, 22, "lantern")
    s.block(14, 3, 22, "potted_azalea_bush")
    return 14, 10


def prism_spire(s):
    for x in range(3, 22):
        for z in range(2, 22):
            radius = (x-12)**2 + (z-13)**2
            if 52 <= radius <= 65:
                s.block(x, 1, z, "chiseled_quartz_block")
            if (x == 12 or z == 13) and radius > 13:
                s.block(x, 1, z, "polished_diorite")
    layers = ((2, 5, "quartz_bricks"), (3, 4, "smooth_quartz"),
              (4, 3, "light_blue_stained_glass"), (5, 3, "blue_stained_glass"),
              (6, 3, "purple_stained_glass"), (7, 2, "yellow_stained_glass"),
              (8, 2, "white_stained_glass"), (9, 1, "sea_lantern"),
              (10, 1, "white_stained_glass"), (11, 0, "lightning_rod"))
    for y, radius, block in layers:
        for dx in range(-radius, radius+1):
            for dz in range(-radius, radius+1):
                if abs(dx)+abs(dz) <= radius:
                    s.block(12+dx, y, 13+dz, block)
    for x, z in ((4, 7), (20, 7), (4, 18), (20, 18)):
        s.post(x, z, 5, "quartz_pillar")
        s.block(x, 6, z, "amethyst_cluster")
    # Both stairways reach the raised observation deck behind the prism.
    for x in (6, 18):
        for step in range(4):
            z = 16+step
            s.fill(x-1, 1, z, x+1, 1+step, z, "quartz_bricks")
            s.fill(x-1, 2+step, z, x+1, 2+step, z, "quartz_stairs", facing="south")
    s.fill(4, 5, 20, 20, 5, 22, "smooth_quartz")
    for x in (5, 12, 19):
        s.post(x, 21, 4, "quartz_pillar")
    s.fill(4, 6, 22, 20, 6, 22, "smooth_quartz_slab")
    s.block(11, 6, 21, "cartography_table")
    s.block(13, 6, 21, "lectern", facing="north")
    return 12, 6


def frost_lodge(s):
    s.room(12, 8, 27, 21, 7, "spruce_planks", "stripped_spruce_log", "light_blue_stained_glass")
    s.gable(11, 7, 28, 22, 7, "dark_oak", "spruce_planks")
    s.fill(19, 15, 8, 20, 15, 21, "snow_block")
    for x in (14, 17, 24):
        s.bed(x, 18, "light_blue")
    s.fill(25, 3, 18, 26, 13, 19, "stone_bricks")
    s.block(25, 2, 17, "smoker", facing="north")
    s.block(13, 2, 13, "crafting_table")
    s.block(26, 2, 13, "fletching_table")
    s.fill(13, 2, 16, 15, 2, 16, "spruce_stairs", facing="west")
    # An open ten-block shooting lane has a marked line and a covered target bank.
    s.fill(2, 1, 4, 10, 1, 20, "coarse_dirt")
    for x in (4, 8):
        s.fill(x-1, 1, 7, x+1, 1, 7, "calcite")
        s.fill(x-1, 2, 19, x+1, 3, 19, "hay_block")
        s.block(x, 4, 19, "target")
    s.frame(2, 17, 10, 21, 5, "stripped_spruce_log")
    s.hip(1, 16, 11, 22, 6, "spruce", 2)
    s.rail(2, 5, 2, 16)
    s.block(10, 2, 8, "barrel", facing="up")
    for x in (13, 25):
        s.lantern(x, 5)
    return 19, 5


def keep(s):
    for x in (5, 25):
        for z in (6, 23):
            for y in range(2, 9):
                s.rim(x-2, y, z-2, x+2, z+2, "stone_bricks")
            s.fill(x-2, 9, z-2, x+2, 9, z+2, "polished_andesite")
            for dx, dz in ((-2,-2), (-2,0), (-2,2), (0,-2), (0,2), (2,-2), (2,0), (2,2)):
                s.block(x+dx, 10, z+dz, "chiseled_stone_bricks")
            inside = x+2 if x < 15 else x-2
            s.fill(inside, 2, z, inside, 4, z, "air")
        s.fill(x-1, 2, 8, x+1, 5, 21, "stone_bricks")
        for z in range(9, 22, 2):
            s.block(x, 6, z, "stone_brick_wall")
    s.fill(7, 2, 23, 23, 5, 23, "stone_bricks")
    for x1, x2 in ((7, 12), (18, 23)):
        s.fill(x1, 2, 6, x2, 6, 6, "stone_bricks")
    s.fill(7, 7, 6, 23, 7, 6, "stone_bricks")
    for x in range(8, 23, 2):
        s.block(x, 8, 6, "chiseled_stone_bricks")
    for x in (11, 19):
        s.fill(x, 4, 5, x, 7, 5, "blue_wool")
        s.block(x, 7, 5, "yellow_terracotta")
    s.fill(13, 1, 1, 17, 1, 22, "stone_bricks")
    s.frame(9, 16, 21, 22, 7, "stripped_dark_oak_log")
    s.gable(8, 15, 22, 23, 8, "deepslate_tile", "stone_bricks")
    s.fill(10, 2, 22, 20, 6, 22, "stone_bricks")
    for x in (11, 19):
        s.fill(x, 3, 22, x, 6, 22, "blue_wool")
    s.block(11, 2, 19, "grindstone")
    s.block(19, 2, 19, "smithing_table")
    s.block(15, 2, 21, "cartography_table")
    s.fill(7, 2, 10, 7, 5, 10, "ladder", facing="east")
    return 15, 11


def wind_dojo(s):
    s.fill(7, 1, 3, 23, 1, 12, "stripped_bamboo_block", axis="y")
    s.rim(7, 1, 3, 23, 12, "dark_oak_planks")
    for x in (11, 19):
        s.fill(x, 1, 4, x, 1, 11, "bamboo_mosaic")
    s.fill(8, 1, 7, 22, 1, 7, "bamboo_mosaic")
    for x in (4, 26):
        s.fill(x-2, 1, 3, x+2, 1, 11, "gravel")
        for z, height in ((4, 5), (6, 7), (9, 4)):
            s.post(x-1 if x == 4 else x+1, z, height, "bamboo_block")
        s.post(x, 8, 3, "stripped_spruce_log")
        s.fill(x-1, 4, 8, x+1, 4, 8, "stripped_spruce_log", axis="x")
        s.lantern(x, 12)
    s.frame(5, 15, 25, 23, 8, "stripped_dark_oak_log")
    s.hip(2, 13, 28, 25, 9, "warped", 4)
    s.fill(6, 2, 23, 24, 7, 23, "bamboo_planks")
    s.fill(12, 3, 23, 18, 6, 23, "cyan_terracotta")
    for x in (7, 23):
        s.fill(x, 2, 17, x, 2, 21, "bamboo_slab")
        s.post(x, 16, 6, "stripped_dark_oak_log")
        s.block(x, 7, 16, "lantern")
    s.fill(12, 13, 18, 18, 13, 20, "warped_planks")
    s.fill(12, 14, 18, 18, 14, 20, "warped_slab")
    return 15, 8


def sun_bastion(s):
    for x in (5, 23):
        s.arcade(x, 5, 21, (6, 11, 16, 20), 7, "cut_sandstone", "smooth_sandstone", "sandstone_slab")
        s.block(x, 8, 6, "lantern")
    for x in range(8, 21):
        for z in range(2, 16):
            dx, dz = x-14, z-9
            if 19 <= dx*dx+dz*dz <= 26 or (abs(dx) == abs(dz) and abs(dx) <= 3):
                s.block(x, 1, z, "yellow_terracotta")
    s.fill(8, 2, 16, 20, 2, 21, "cut_sandstone")
    s.fill(10, 2, 15, 18, 2, 15, "smooth_sandstone_stairs", facing="south")
    s.fill(7, 9, 21, 21, 9, 21, "smooth_sandstone")
    for x in (8, 14, 20):
        s.post(x, 21, 8, "cut_sandstone")
    for dx in range(-6, 7):
        for dy in range(-6, 7):
            radius = dx*dx+dy*dy
            if 14 <= radius <= 25 or radius <= 2:
                s.block(14+dx, 12+dy, 20, "yellow_terracotta")
            if (dx*dy == 0 and 3 <= abs(dx)+abs(dy) <= 6) or (abs(dx) == abs(dy) == 4):
                s.block(14+dx, 12+dy, 20, "glowstone")
    for x in (9, 19):
        s.block(x, 3, 18, "chiseled_sandstone")
        s.block(x, 4, 18, "lantern")
    return 14, 8


def moon_cloister(s):
    for x in (5, 21):
        s.arcade(x, 5, 23, (6, 11, 16, 22), 7, "quartz_pillar", "deepslate_tiles", "deepslate_tile_slab")
        for z in (9, 19):
            s.block(x, 6, z, "soul_lantern", hanging="true")
    s.fill(3, 7, 21, 23, 7, 24, "deepslate_tiles")
    s.fill(3, 8, 23, 23, 8, 24, "deepslate_tile_slab")
    s.rim(8, 1, 10, 18, 19, "polished_blackstone_bricks")
    s.fill(9, 1, 11, 17, 1, 18, "water")
    for x in (10, 16):
        for z in (12, 17):
            s.block(x, 0, z, "sea_lantern")
    s.fill(7, 1, 14, 19, 1, 15, "smooth_quartz")
    for x in (9, 17):
        s.post(x, 22, 7, "polished_basalt")
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            if dx*dx+dy*dy <= 26 and (dx-2)**2+(dy-1)**2 > 18:
                s.block(13+dx, 12+dy, 22, "smooth_quartz")
    s.block(5, 2, 14, "lectern", facing="east")
    s.block(21, 2, 14, "chiseled_bookshelf", facing="west")
    return 13, 7


def tide_sanctuary(s):
    s.rim(2, 1, 4, 28, 26, "dark_prismarine")
    s.fill(3, 1, 5, 27, 1, 25, "water")
    # The two deep basins stay lined underwater, including when the site lands on a beach.
    for x1, x2 in ((4, 11), (19, 26)):
        s.fill(x1, -1, 7, x2, -1, 23, "prismarine")
        s.fill(x1, 0, 7, x2, 0, 23, "water")
        for x in (x1+1, x2-1):
            for z in (9, 15, 21):
                s.block(x, -1, z, "sea_lantern")
    s.fill(13, 1, 2, 17, 1, 26, "stripped_warped_hyphae", axis="z")
    for z in (12, 21):
        s.fill(2, 1, z-1, 28, 1, z+1, "warped_planks")
        for x in (5, 10, 20, 25):
            s.block(x, 0, z, "dark_prismarine")
            s.block(x, 2, z+1, "prismarine_brick_slab")
    for x in (12, 18):
        for z in (6, 16):
            s.post(x, z, 3, "prismarine_bricks")
            s.block(x, 4, z, "sea_lantern")
            s.block(x, 1, z, "dark_prismarine")
    s.fill(9, 1, 19, 21, 1, 25, "warped_planks")
    s.frame(9, 19, 21, 24, 7, "dark_prismarine")
    s.hip(7, 17, 23, 26, 8, "prismarine", 3)
    for x in (10, 20):
        s.block(x, 2, 23, "barrel", facing="up")
    return 15, 10


def echo_pavilion(s):
    # Each seating bank faces the canopy. The centre aisle continues directly onto the stage.
    for x1, x2 in ((3, 10), (18, 25)):
        for z in (4, 7, 10):
            s.fill(x1, 2, z, x2, 2, z, "birch_stairs", facing="north")
            for x in (x1, x2):
                s.block(x, 2, z, "cherry_slab")
    s.fill(12, 1, 1, 16, 1, 13, "polished_diorite")
    s.fill(4, 2, 14, 24, 2, 22, "cherry_planks")
    s.fill(10, 2, 13, 18, 2, 13, "cherry_stairs", facing="south")
    s.frame(5, 15, 23, 21, 9, "stripped_birch_log")
    s.hip(2, 12, 26, 23, 10, "cherry", 4)
    for x in range(7, 22):
        s.fill(x, 3, 21, x, 4+abs(x-14)//2, 21, "quartz_pillar")
    notes = (0, 2, 4, 5, 7, 9, 11, 12)
    for index, pitch in enumerate(notes):
        s.block(7+2*index, 3, 19, "note_block", note=str(pitch))
    s.block(23, 3, 18, "jukebox")
    for x in (5, 23):
        s.lantern(x, 12)
    return 14, 8


def piston_workshop(s):
    s.room(3, 8, 18, 23, 8, "bricks", "polished_tuff", "orange_stained_glass")
    s.fill(2, 9, 7, 19, 9, 24, "cut_copper_slab")
    s.fill(7, 9, 11, 14, 9, 20, "orange_stained_glass")
    for x, height in ((5, 15), (15, 13)):
        s.fill(x, 7, 18, x+1, height, 19, "bricks")
        s.fill(x, height+1, 18, x+1, height+1, 19, "copper_grate")
        s.block(x, 2, 17, "blast_furnace", facing="north")
    s.block(4, 2, 12, "smithing_table")
    s.block(5, 2, 12, "anvil")
    s.block(17, 2, 21, "crafting_table")
    s.chest(4, 21, "chests/village/village_toolsmith")
    # Cutting the side opening connects the workshop to the travelling crane and loading apron.
    s.fill(18, 2, 12, 18, 5, 15, "air")
    s.fill(20, 1, 5, 28, 1, 22, "stone_bricks")
    for z in (7, 19):
        for x in (21, 27):
            s.post(x, z, 8, "cut_copper")
        s.fill(21, 9, z, 27, 9, z, "exposed_cut_copper")
    for x in (21, 27):
        s.fill(x, 9, 7, x, 9, 19, "cut_copper")
    s.fill(21, 9, 12, 27, 9, 12, "polished_tuff")
    s.fill(24, 6, 12, 24, 8, 12, "chain")
    s.block(24, 5, 12, "iron_block")
    for x in (22, 26):
        s.fill(x, 1, 8, x, 1, 18, "yellow_terracotta")
        s.block(x, 2, 21, "barrel", facing="up")
    s.lantern(8, 5)
    s.lantern(18, 5)
    return 15, 5


def ember_forge(s):
    s.frame(5, 13, 25, 24, 9, "polished_basalt")
    s.gable(4, 12, 26, 26, 9, "polished_blackstone_brick", "polished_blackstone_bricks")
    for x in (6, 24):
        s.post(x, 18, 8, "polished_basalt")
    s.fill(12, 2, 21, 18, 21, 24, "polished_blackstone_bricks")
    for y in (20, 23):
        s.rim(12, y, 21, 18, 24, "chiseled_polished_blackstone")
    for y in (22, 24, 25):
        s.rim(13, y, 21, 17, 24, "polished_blackstone_bricks")
    s.fill(14, 23, 22, 16, 23, 23, "magma_block")
    s.rim(13, 26, 21, 17, 24, "polished_blackstone_brick_slab")
    s.rim(12, 26, 20, 18, 25, "polished_blackstone_brick_slab")
    s.fill(12, 3, 20, 18, 7, 20, "cracked_polished_blackstone_bricks")
    s.fill(13, 3, 19, 17, 6, 19, "shroomlight")
    s.fill(13, 3, 18, 17, 6, 18, "iron_bars", east="true", west="true")
    # The hot channels and quenching troughs are flush with the floor on either side of the apron.
    for x in (6, 24):
        s.rim(x-2, 1, 4, x+2, 10, "polished_blackstone_bricks")
        s.fill(x-1, 1, 5, x+1, 1, 9, "water")
        s.fill(x-1, 0, 14, x+1, 0, 21, "shroomlight")
        s.fill(x-1, 1, 14, x+1, 1, 21, "orange_stained_glass")
        s.block(x, 2, 12, "anvil")
        s.block(x, 2, 23, "blast_furnace", facing="north")
    for x in (10, 20):
        s.block(x, 2, 15, "smithing_table")
        s.block(x, 2, 21, "water_cauldron", level="3")
    s.fill(12, 1, 1, 18, 1, 16, "polished_basalt", axis="y")
    return 15, 10


def thorn_house(s):
    # A ribbed glass nave opens into two outdoor propagation beds through the side doors.
    for x in range(6, 23):
        offset = abs(x-14)
        height = 12-max(0, offset-2)
        for z in range(7, 25):
            rib = z in (7, 12, 18, 24)
            s.block(x, height, z, "stripped_mangrove_log" if rib else "lime_stained_glass")
            if offset == 8 and (z not in (14, 15, 16) or height <= 5):
                s.fill(x, 2, z, x, height-1, z, "mangrove_log" if rib else "glass")
            if z == 24 or (z == 7 and offset > 2):
                s.fill(x, 2, z, x, height-1, z, "glass" if offset % 4 else "mangrove_log")
    for x in (3, 10, 18, 25):
        for z1, z2 in ((8, 12), (18, 22)):
            s.fill(x-1, 1, z1, x+1, 1, z2, "moss_block")
            for index, plant in enumerate(("flowering_azalea", "allium", "cornflower", "azure_bluet")):
                s.block(x, 2, z1+index, plant)
    s.fill(12, 1, 2, 16, 1, 23, "mud_bricks")
    s.fill(2, 1, 14, 26, 1, 16, "packed_mud")
    for x in (4, 24):
        s.post(x, 4, 4, "mangrove_log")
        s.fill(x-1, 5, 3, x+1, 5, 5, "flowering_azalea_leaves", persistent="true")
        s.block(x, 6, 4, "flowering_azalea_leaves", persistent="true")
    s.block(8, 2, 21, "composter")
    s.block(20, 2, 21, "barrel", facing="up")
    return 14, 11


def lantern_belfry(s):
    for x in (6, 17):
        for z in (13, 22):
            s.fill(x, 2, z, x+1, 13, z+1, "deepslate_bricks")
            s.fill(x, 10, z, x+1, 10, z+1, "chiseled_deepslate")
    s.frame(7, 14, 17, 22, 12, "polished_blackstone_bricks")
    s.hip(4, 11, 20, 25, 14, "deepslate_tile", 5)
    s.fill(8, 12, 18, 16, 12, 18, "dark_oak_log", axis="x")
    s.fill(12, 8, 18, 12, 11, 18, "chain")
    s.block(12, 7, 18, "bell", attachment="ceiling", facing="north")
    for x in (7, 17):
        s.fill(x, 9, 16, x, 11, 16, "chain")
        s.block(x, 8, 16, "soul_lantern", hanging="true")
    for x in (4, 20):
        s.arcade(x, 3, 14, (4, 9, 13), 6, "polished_basalt", "deepslate_bricks", "blackstone_slab")
        for z in (6, 11):
            s.fill(x, 4, z, x, 5, z, "chain")
            s.block(x, 3, z, "soul_lantern", hanging="true")
        s.rim(x-1, 1, 15, x+1, 23, "cracked_deepslate_tiles")
    s.fill(10, 1, 1, 14, 1, 22, "polished_blackstone_bricks")
    for z in (5, 10, 15, 20):
        for x in (9, 15):
            s.block(x, 1, z, "verdant_froglight")
    return 12, 9


def relic_camp(s):
    for cx, z1, z2, color in ((7, 6, 16, "yellow"), (24, 4, 12, "cyan")):
        for x in range(cx-4, cx+5):
            height = 7-abs(x-cx)
            for z in range(z1, z2+1):
                panel = "white" if z in (z1+2, z2-2) else color
                s.block(x, height, z, panel+"_wool")
        for z in (z1, z2):
            s.post(cx, z, 6, "spruce_fence")
        s.bed(cx-1, z1+4, "cyan")
        s.block(cx+1, 2, z2-2, "cartography_table")
    s.chest(5, 14, "chests/village/village_cartographer")
    s.lantern(12, 6)
    s.lantern(18, 6)
    # Three steps lead from the survey path down to the exposed ruin strata.
    s.fill(13, 1, 1, 17, 1, 15, "cut_sandstone")
    s.fill(4, -2, 17, 26, 1, 24, "cut_sandstone")
    s.fill(5, -1, 18, 25, 1, 23, "air")
    s.fill(6, -2, 19, 24, -2, 22, "chiseled_sandstone")
    for z, y in ((17, 1), (18, 0), (19, -1)):
        s.fill(13, y-1, z, 17, y-1, z, "cut_sandstone")
        s.fill(13, y, z, 17, y, z, "sandstone_stairs", facing="north")
    for x, top in ((7, 2), (10, 3), (20, 2), (23, 4)):
        s.fill(x, -1, 22, x, top, 22, "chiseled_sandstone")
    s.block(8, -1, 20, "decorated_pot")
    s.block(21, -1, 20, "decorated_pot")
    for x in (5, 25):
        s.rail(x-1, 16, x+1, 16)
    return 15, 9
