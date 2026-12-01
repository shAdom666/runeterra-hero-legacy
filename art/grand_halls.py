"""Original in-place principal halls. Export sparse changes over the frozen 1.3 templates."""

from collections import defaultdict
from dataclasses import dataclass
import json
import math

from estates import PLANS
from landmarks import DATA, SITES, Site, write_section
from landscapes import HEIGHT, TRAILS, facing, stops
import monuments as m
import precincts

AIR = ("air", (), None)


@dataclass(frozen=True)
class Renovation:
    name: str
    spring: int
    clerestory: int
    desk: str
    stair_room: str


PLANS_14 = {
    "ahri": Renovation("月见千灯殿", 15, 8, "loom", "祭衣织座"),
    "lux": Renovation("棱光天仪馆", 25, 12, "cartography_table", "测星抄台"),
    "ashe": Renovation("霜梁议火厅", 16, 6, "fletching_table", "巡猎编箭席"),
    "garen": Renovation("双旗军议堡", 27, 9, "smithing_table", "军械审验台"),
    "yasuo": Renovation("听风渡剑堂", 18, 7, "grindstone", "修剑台"),
    "leona": Renovation("旭日仪仗殿", 27, 12, "smithing_table", "镜盾检视台"),
    "diana": Renovation("双弦静月庭", 24, 9, "lectern", "月历誊本席"),
    "nami": Renovation("三潮领航殿", 28, 7, "cartography_table", "潮图案"),
    "sona": Renovation("七弦回声厅", 32, 9, "jukebox", "侧台调音席"),
    "vi": Renovation("双跨总装厂", 18, 9, "smithing_table", "吊车检修台"),
    "ornn": Renovation("山腹铸火殿", 21, 8, "anvil", "试锤台"),
    "zyra": Renovation("三瓣母株宫", 20, 9, "composter", "花粉工作台"),
    "thresh": Renovation("渡夜悬钟堂", 32, 7, "lectern", "渡册点名席"),
    "ezreal": Renovation("断代遗门厅", 23, 10, "cartography_table", "地层记录台"),
}


def blank(p):
    return Site(127, 127, p.wall, p.path, footing=6, prepare=False, centered=True)


def vault(s, half, z1, z2, spring, rise, shell, ribs, glass=None):
    """Continuous barrel shell with a light slit and transverse structural ribs."""
    for x in range(-half, half + 1):
        y = spring + round(rise * math.sqrt(max(0, 1 - (x / half) ** 2)))
        next_y = spring + round(rise * math.sqrt(max(0, 1 - (min(half, abs(x) + 1) / half) ** 2)))
        for z in range(z1, z2 + 1):
            rib = (z - z1) % 9 == 0 or z == z2
            material = ribs if rib else glass if glass and abs(x) < 5 else shell
            s.fill(x, min(y, next_y + 1), z, x, y + int(rib), z, material)


def uprights(s, xs, zs, bottom, top, material, capital):
    for x in xs:
        for z in zs:
            m.column(s, x, z, bottom, top, material, capital)


def canopy(s, a, b, front, back, high, material, edge):
    s.fill(a, high, front, b, high, back, material)
    s.rim(a, high + 1, front, b, back, edge)


def lanterns(s, xs, zs, y, material):
    for x in xs:
        for z in zs:
            s.fill(x, y + 1, z, x, y + 3, z, "chain")
            s.block(x, y, z, material)


def shrine(s, p, d):
    # Open the lower roof over the worshippers, revealing the upper timber drum.
    s.fill(-8, 19, -6, 8, 32, 8, "air")
    for x in (-10, 10):
        for z in (-10, 10):
            m.column(s, x, z, d.floor + 1, 33, "stripped_mangrove_log", "cherry_planks")
    m.stepped_roof(s, 0, -4, 31, 22, 22, 6, "dark_prismarine", "stripped_dark_oak_log")
    s.fill(-8, 22, -6, 8, 32, 8, "air")
    for z in (-21, -13):
        uprights(s, (-18, 18), (z,), 5, 22, "stripped_mangrove_log", "stripped_dark_oak_log")
        s.fill(-21, 21, z, 21, 22, z, "stripped_dark_oak_log", axis="x")
        lanterns(s, (-14, -9, 9, 14), (z,), 17, "ochre_froglight")
    m.hoop(s, (0, 20, 14), 7, ((1, 0, 0), (0, 1, 0)), "smooth_quartz")
    for x in (-23, 23):
        s.fill(x - 2, 5, -10, x + 2, 5, 8, "cherry_stairs", facing="east" if x < 0 else "west")


def observatory(s, p, d):
    # An open glazed drum encloses the armillary, with a slit along the meridian.
    for i in range(12):
        a = math.tau * i / 12
        x, z = round(25 * math.cos(a)), 3 + round(24 * math.sin(a))
        m.column(s, x, z, 5, 32, "quartz_pillar", "cut_copper", 0)
        m.line(s, (x, 32, z), (round(x * 0.72), 50, 3 + round((z - 3) * 0.72)), "smooth_quartz", 1)
    for y in (16, 31, 32):
        m.circular_band(s, 0, 3, 25, y, "cut_copper", 2)
    for x in range(-24, 25):
        for z in range(-21, 28):
            r = math.hypot(x / 25, (z - 3) / 24)
            if 0.95 < r < 1.03 and abs(x) > 6:
                s.fill(x, 6, z, x, 16, z, "light_blue_stained_glass" if (x + z) % 7 else "quartz_pillar")
    for x in (-7, 7):
        for z in range(-23, -8, 4):
            s.block(x, 4, z, "sea_lantern")
    m.hoop(s, (0, 45, 3), 25, ((1, 0, 0), (0, 0.92, 0.39)), "waxed_cut_copper")


def longhouse(s, p, d):
    # A transverse feasting nave intersects the ridge; the hearth remains on its axis.
    for x in range(-29, 30):
        for z in range(-10, 16):
            h = 25 + max(0, 13 - abs(z - 2))
            s.block(x, h, z, "spruce_planks" if (x + 29) % 8 else "stripped_dark_oak_log")
    for x in (-27, 27):
        uprights(s, (x,), (-8, 12), 5, 26, "stripped_spruce_log", "dark_oak_planks")
        for z in range(-8, 13):
            height = 25 + max(0, 13 - abs(z - 2))
            s.fill(x, 16, z, x, height - 1, z, "spruce_planks" if z % 4 else "blue_stained_glass")
        for z in (-5, 2, 9):
            s.fill(
                x // 2, 5, z - 1, x // 2, 5, z + 1, "spruce_stairs", facing="east" if x < 0 else "west"
            )
    for z in (-18, -5, 10):
        m.line(s, (-17, 19, z), (0, 31, z), "stripped_dark_oak_log")
        m.line(s, (0, 31, z), (17, 19, z), "stripped_dark_oak_log")
        lanterns(s, (-6, 6), (z,), 19, "ochre_froglight")
    s.fill(-13, 5, 18, 13, 5, 20, "dark_oak_planks")


def keep(s, p, d):
    # The empty bailey becomes a vaulted audience hall under the three rear towers.
    vault(s, 18, -12, 15, 21, 13, "deepslate_tiles", "polished_diorite", "light_blue_stained_glass")
    for z in (-9, 2, 13):
        m.arch(s, 0, z, 15, 6, 17, 29, 2, "stone_bricks", "polished_diorite")
        for x in (-14, 14):
            s.fill(x, 11, z - 1, x, 18, z - 1, "blue_wool")
    for x in (-26, 26):
        m.tower(s, x, -17, 4, 6, 31, "stone_bricks", "polished_andesite")
        m.line(s, (x, 25, -17), (int(x * 0.65), 26, -14), "stone_bricks", 1)
    s.fill(-5, 5, -23, 5, 5, 11, "blue_terracotta")
    for x in (-8, 8):
        s.fill(x, 6, -5, x, 6, 7, "dark_oak_stairs", facing="east" if x < 0 else "west")


def windhall(s, p, d):
    # A second offset practice nave under a low sweeping roof, open to the dojo.
    m.stepped_roof(s, -7, -4, 22, 23, 22, 7, "warped", "stripped_dark_oak_log")
    for x in (-23, 8):
        for z in (-21, -6, 14):
            m.column(s, x, z, 5, 22, "stripped_spruce_log", "bamboo_mosaic")
            m.line(s, (x, 17, z), (x + (4 if x < 0 else -4), 22, z), "stripped_dark_oak_log")
    s.rim(-19, 4, -17, 6, 13, "stripped_dark_oak_wood")
    s.fill(-18, 4, -16, 5, 4, -13, "bamboo_mosaic")
    for z in (-12, 0, 12):
        s.fill(-22, 6, z, -21, 9, z, "stripped_bamboo_block")
        lanterns(s, (-18, 4), (z,), 16, "verdant_froglight")


def sun(s, p, d):
    # The processional aisle bends around the solid stepped high altar.
    for x in (-23, 23):
        for z in (-20, -6, 8, 22):
            m.column(s, x, z, 6, 25, "smooth_sandstone", "chiseled_sandstone")
            s.fill(x - 3, 24, z - 2, x + 3, 26, z + 2, "smooth_sandstone")
        canopy(s, x - 4, x + 4, -23, 25, 27, "cut_sandstone", "yellow_terracotta")
        for z in (-12, 3, 17):
            s.block(x, 5, z, "glowstone")
    for z in (-20, -7):
        m.line(s, (-23, 27, z), (-8, 33, z), "chiseled_sandstone", 1)
        m.line(s, (23, 27, z), (8, 33, z), "chiseled_sandstone", 1)
    for x in (-13, 13):
        m.column(s, x, -20, 6, 24, "cut_sandstone", "red_sandstone", 1)
        s.fill(x - 2, 25, -22, x + 2, 26, -18, "gold_block")


def moon(s, p, d):
    for side, high in ((-1, 31), (1, 38)):
        for z in range(-23, 26):
            x = side * (20 + round(5 * math.cos((z - 1) * math.pi / 49)))
            y = high - round(8 * ((z - 1) / 25) ** 2)
            s.fill(x - 2, y, z, x + 2, y + 1, z, "deepslate_tiles")
            s.block(x - side * 2, y + 2, z, "smooth_quartz")
            if z in (-21, -7, 6, 21):
                m.column(s, x, z, 5, y, "polished_basalt", "smooth_quartz")
                m.line(s, (x, y, z), (side * 9, y + 5, z), "polished_basalt", 1)
                lanterns(s, (side * 10,), (z,), y + 1, "pearlescent_froglight")
    m.hoop(s, (0, 19, -18), 11, ((1, 0, 0), (0, 1, 0)), "calcite")
    s.fill(-3, 5, -18, 3, 12, -18, "air")
    for x in (-15, 15):
        s.fill(x - 1, 4, -19, x + 1, 4, 19, "smooth_quartz")
        for z in (-14, -4, 8, 16):
            s.block(x, 4, z, "sea_lantern")


def tide(s, p, d):
    # A pair of dry chart galleries look through glass into the two existing tide pools.
    for side in (-1, 1):
        x = side * 13
        for z in range(-20, 23):
            s.fill(x - 3, 3, z, x + 3, 3, z, "warped_planks")
            for dx in (-4, 4):
                s.fill(x + dx, 4, z, x + dx, 5, z, "cyan_stained_glass")
            y = 16 + round(4 * math.cos((z - 2) * math.pi / 42))
            s.fill(
                x - 5,
                y,
                z,
                x + 5,
                y,
                z,
                "oxidized_cut_copper" if z % 6 == 0 else "light_blue_stained_glass",
            )
            if z % 9 == 0:
                for dx in (-4, 4):
                    m.column(s, x + dx, z, 4, y, "prismarine_bricks", "dark_prismarine", 0)
        for z in (-18, 4, 20):
            s.fill(min(0, x), 3, z - 1, max(0, x), 3, z + 1, "warped_planks")
        for z in (-18, 4, 20):
            for dx in (-4, 4):
                s.fill(x + dx, 4, z - 1, x + dx, 6, z + 1, "air")
        m.tower(
            s,
            side * 22,
            22,
            4,
            4,
            32 if side < 0 else 39,
            "prismarine_bricks",
            "dark_prismarine",
            "oxidized_cut_copper",
        )
        for z in (-16, -4, 10, 18):
            s.block(x, 3, z, "sea_lantern")
    m.arch(s, 0, -22, 11, 4, 11, 20, 2, "dark_prismarine", "oxidized_cut_copper")


def concert(s, p, d):
    # A suspended soundboard fans out from the organ above the audience.
    for z in range(-22, 14):
        w = 20 + round((z + 22) * 0.17)
        for x in range(-w, w + 1):
            y = 25 + round((z + 22) * 0.3 + 9 * (1 - (x / w) ** 2))
            s.block(
                x,
                y,
                z,
                (
                    "stripped_birch_wood"
                    if (z + 22) % 8 == 0
                    else "pink_stained_glass" if abs(x) % 7 < 3 else "cherry_planks"
                ),
            )
    for x in (-25, 25):
        for z in (-16, 0, 13):
            m.column(s, x, z, 4, 28, "stripped_birch_log", "calcite")
            m.line(s, (x, 28, z), (int(x * 0.68), 34, z), "cherry_planks", 1)
        for z in (-6, 0, 6):
            s.block(x, 4, z, "note_block", note=str(12 + z))
    lanterns(s, (-16, 16), (-13, 3), 19, "pearlescent_froglight")


def factory(s, p, d):
    # Cantilever crane gallery over a lateral assembly line, alongside the existing long bay.
    for x in range(-30, -12):
        for z in range(-19, 24):
            y = 21 + (x + 30) % 7
            s.block(x, y, z, "waxed_cut_copper" if (x + 30) % 7 != 6 else "cyan_stained_glass")
        for z in (-17, -3, 12, 22):
            if x in (-29, -14):
                m.column(s, x, z, 5, 23, "polished_tuff", "cut_copper")
    s.fill(-21, 5, -12, -19, 13, 15, "air")
    for z in (-14, -3, 9, 19):
        s.fill(-28, 5, z, -24, 6, z + 2, "polished_tuff")
        s.block(-27, 7, z + 1, "smithing_table")
        m.line(s, (-28, 20, z), (-15, 24, z), "iron_block")
    s.fill(-28, 21, -15, -28, 21, 20, "cut_copper")
    s.fill(-27, 16, 4, -27, 20, 4, "chain")
    s.fill(-28, 14, 3, -26, 15, 5, "iron_block")
    m.arch(s, 0, -20, 11, 5, 13, 20, 2, "bricks", "cut_copper")


def forge(s, p, d):
    vault(s, 24, -22, 15, 17, 18, "polished_blackstone_bricks", "polished_basalt")
    # Carve the lower old vault out of the central well so the new ribs show from below.
    s.fill(-10, 20, -12, 10, 29, 8, "air")
    for z in (-21, -8, 5):
        m.arch(s, 0, z, 20, 6, 14, 32, 3, "polished_blackstone_bricks", "polished_basalt")
        for x in (-23, 23):
            s.fill(x - 2, 6, z - 2, x + 2, 17, z + 2, "blackstone")
            s.fill(x - 1, 8, z - 3, x + 1, 13, z - 3, "shroomlight")
            s.fill(x - 1, 8, z - 4, x + 1, 13, z - 4, "orange_stained_glass")
    for x in (-10, 10):
        s.fill(x - 1, 5, -19, x + 1, 5, -4, "orange_stained_glass")
        s.fill(x - 1, 4, -19, x + 1, 4, -4, "shroomlight")
        s.block(x, 6, -2, "anvil")

    # A second, roofed stair climbs from the furnace aisle to the inspection
    # balcony. The exterior stair can meet a natural snowbank on steep slopes.
    landing = d.front + 8 + d.climb + 2
    bottom = landing - d.climb
    s.fill(-17, d.floor, bottom - 3, -4, d.floor, bottom - 1, p.path)
    s.fill(-17, d.floor + 1, bottom - 3, -4, d.floor + 4, bottom - 1, "air")
    for step in range(d.climb):
        z = bottom + step
        y = d.floor + step + 1
        s.fill(-17, d.floor, z, -15, y - 1, z, "polished_blackstone_bricks")
        s.fill(-17, y, z, -15, y, z, "polished_blackstone_brick_stairs", facing="south")
        s.fill(-17, y + 1, z, -15, y + 4, z, "air")
    for z in range(bottom, landing, 4):
        s.block(-18, d.floor + z - bottom + 1, z, "shroomlight")


def greenhouse(s, p, d):
    for x, z, rx, rz, h in ((-16, -4, 14, 16, 26), (17, 6, 13, 19, 32)):
        m.dome(
            s,
            x,
            z,
            rx,
            rz,
            5,
            16,
            h,
            "lime_stained_glass" if x < 0 else "yellow_stained_glass",
            "oxidized_cut_copper",
        )
        for side in (-1, 1):
            s.fill(x + side * 5 - 1, 4, z - 4, x + side * 5 + 1, 4, z + 5, "moss_block")
            for dz in (-3, 1, 4):
                s.block(x + side * 5, 5, z + dz, "flowering_azalea")
        s.fill(x - 2, 5, z - rz - 1, x + 2, 12, z - rz + 3, "air")
        s.fill(min(0, x), 5, z - 2, max(0, x), 12, z + 2, "air")
    for z in (-17, -6, 10):
        m.arch(s, 0, z, 8, 5, 12, 20, 2, "mangrove_log", "oxidized_cut_copper")
    s.fill(-2, 4, -18, 2, 4, 14, "packed_mud")


def belfry(s, p, d):
    vault(s, 19, -22, 10, 22, 16, "deepslate_tiles", "chiseled_deepslate", "purple_stained_glass")
    for x in (-22, 22):
        for z in (-18, -5, 8, 19):
            m.line(s, (x, 6, z), (int(x * 0.66), 29, z), "polished_blackstone_bricks", 1)
            s.fill(x - 1, 5, z - 1, x + 1, 8, z + 1, "deepslate_bricks")
            lanterns(s, (int(x * 0.75),), (z,), 17, "verdant_froglight")
    m.arch(s, 0, -21, 10, 5, 15, 26, 3, "deepslate_bricks", "polished_basalt")
    for x in (-7, 7):
        s.fill(x, 5, -12, x, 5, 7, "dark_oak_stairs", facing="east" if x < 0 else "west")
    m.hoop(s, (0, 39, -2), 7, ((1, 0, 0), (0, 0, 1)), "exposed_cut_copper")


def ruins(s, p, d):
    # An asymmetric section through a collapsed clerestory above the original dig floor.
    for x, z, h in ((-25, -15, 24), (-25, 1, 30), (-25, 17, 35), (23, -11, 18), (23, 5, 24)):
        m.column(s, x, z, 4, h, "cut_sandstone", "chiseled_sandstone")
        m.line(s, (x, h, z), (int(x * 0.45), h + 8, z), "cut_sandstone", 1)
    for z in range(-17, 21):
        reach = -10 + round(3 * math.sin(z * 0.27))
        for x in range(-26, reach):
            y = 28 + (x + 26) // 2 + (z + 17) // 7
            s.block(x, y, z, "chiseled_sandstone" if z % 8 == 0 else "cut_sandstone")
    for x in (-20, 20):
        for z in (-17, -4, 12, 21):
            s.block(x, 4, z, "ochre_froglight")
            s.block(x, 5, z, "yellow_stained_glass")
    s.fill(18, 4, -10, 20, 4, 18, "smooth_sandstone")
    s.block(19, 5, 15, "cartography_table")


BUILDERS = dict(
    ahri=shrine,
    lux=observatory,
    ashe=longhouse,
    garen=keep,
    yasuo=windhall,
    leona=sun,
    diana=moon,
    nami=tide,
    sona=concert,
    vi=factory,
    ornn=forge,
    zyra=greenhouse,
    thresh=belfry,
    ezreal=ruins,
)


def principal(p, hero, modern):
    d = m.HALLS[hero]
    old = blank(p)
    m.BUILDERS[hero](old, p, d)
    if not modern:
        return old
    plan = PLANS_14[hero]
    hall = blank(p)
    # Raise only the existing crown. Continue each structural column across
    # its new clerestory when the two original courses actually met.
    for (x, y, z), state in old.blocks.items():
        lift = plan.clerestory if y >= plan.spring else 0
        hall.blocks[x, y + lift, z] = state
        if y == plan.spring and state[0] != "air" and old.blocks.get((x, y - 1, z), AIR)[0] != "air":
            for dy in range(lift):
                hall.blocks[x, y + dy, z] = state
    BUILDERS[hero](hall, p, d)
    # The original principal gallery stairs now feed a work balcony facing the nave.
    x = d.stair_x
    side = 1 if x > 0 else -1
    z = d.front + 8 + d.climb + 2
    y = d.floor + d.climb
    end = side * 13
    a, b = sorted((x, end))
    hall.fill(a, y - 1, z - 2, b, y, z + 2, p.path)
    hall.fill(a, y + 1, z - 2, b, y + 4, z + 2, "air")
    for dx in range(a + 1, b):
        hall.block(dx, y + 1, z - 2, p.roof + "_slab")
        hall.block(dx, y + 1, z + 2, p.roof + "_slab")
    hall.block(end, y + 1, z - 1, plan.desk)
    hall.block(end, y, z + 1, p.light)
    if hero == "ornn":
        hall.fill(-17, y + 1, z - 2, -15, y + 4, z, "air")
        # The last two treads run through the edge of the balcony, below its deck.
        for zz in (z - 2, z - 1):
            yy = y + zz - z + 1
            hall.fill(-17, yy, zz, -15, yy, zz, "polished_blackstone_brick_stairs", facing="south")
            hall.fill(-17, yy + 1, zz, -15, yy + 4, zz, "air")

    for dx in (-5, 5):
        for dz in (d.front + 4, -9, 2):
            # Inlaid lights around the approach, respecting ponds, excavations and altars.
            if (dx, d.floor, dz) not in old.blocks:
                hall.block(dx, d.floor, dz, p.light)
    # A flush lamp below each historic interior stop illuminates the player even in
    # the excavation pit, at the high altar and underneath the new soundboard.
    ix, iy, iz = m.INTERIORS[hero]
    hall.block(ix, iy - 1, iz, p.light)
    return hall


def bounds(model):
    xyz = [pos for pos, state in model.blocks.items() if state[0] != "air"]
    return [(min(group), max(group)) for group in zip(*xyz)]


def generate():
    for site, hero, *_ in SITES:
        if not hero:
            continue
        p = PLANS[hero]
        node = stops(TRAILS[hero])["h"]
        old, new = principal(p, hero, False), principal(p, hero, True)

        # Resolve stairs, perimeter wings and reserved historic stops with the same
        # precedence as 1.3. Only the central building uses the new vocabulary.
        def assemble(center):
            model = blank(p)
            precincts.great_hall(model, p, hero, center)
            return model

        before, after = assemble(old), assemble(new)
        path = DATA / f"worldgen/structure/{site}.json"
        cfg = json.loads(path.read_text())
        tiles = defaultdict(list)
        for pos in before.blocks.keys() | after.blocks.keys():
            state = after.blocks.get(pos, AIR)
            if state == before.blocks.get(pos, AIR):
                continue
            x, y, z = pos
            wx, wz = node.point(x, z)
            wy = node.rise + 6 + y
            assert -136 <= wx <= 135 and -136 <= wz <= 135 and 0 <= wy < HEIGHT, (hero, pos)
            tx = (wx + 8) // 16 * 16 - 8
            tz = (wz + 8) // 16 * 16 - 8
            name, props, tag = state
            tiles[tx, tz].append(((wx - tx, wy, wz - tz), (name, facing(props, node.rotation), tag)))
        cfg["main_hall"] = []
        for (tx, tz), records in sorted(tiles.items()):
            cfg["main_hall"].append(dict(x=tx, z=tz, width=16, depth=16))
            write_section(
                DATA / f"structure/precincts/{site}/halls/{tx}_{tz}.nbt", [16, HEIGHT, 16], records, []
            )
        path.write_bytes(
            (json.dumps(cfg, indent=2, ensure_ascii=False) + "\n").replace("\n", "\r\n").encode()
        )
        print(hero, bounds(old), bounds(new), len(tiles), sum(map(len, tiles.values())), flush=True)


if __name__ == "__main__":
    generate()
