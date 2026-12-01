"""Inhabited approaches outside the existing gates. Coordinates face the old gate (+Z)."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import math

from estates import PLANS
from landscapes import HEIGHT, TRAILS, facing, stops
from landmarks import DATA, SITES, Site, write_section


@dataclass(frozen=True)
class Lodge:
    name: str
    x: int
    z: int
    width: int  # half-width and half-depth
    depth: int
    height: int
    roof: str
    work: str
    interior: str


# Doors open onto two independent arms of the approach. The offset and depth of
# each building follow the local gate shoulder, with a clear view between them.
DESIGNS = {
    "ahri": (
        "狐火溪渡",
        "风铃响过，茶还温着",
        (
            Lodge("渡守茶寮", -17, -2, 7, 5, 5, "hip", "smoker", "tea"),
            Lodge("祭衣侧院", 16, 0, 6, 7, 5, "gable", "loom", "linen"),
        ),
    ),
    "lux": (
        "子午观测台",
        "缺的一颗星写在东窗下",
        (
            Lodge("星图抄录室", -18, 0, 8, 5, 5, "skylight", "cartography_table", "archive"),
            Lodge("分光塔", 15, -2, 5, 6, 9, "observatory", "lectern", "optics"),
        ),
    ),
    "ashe": (
        "越岭烽道",
        "最后一束箭留给归队的人",
        (
            Lodge("雪线箭棚", -15, -3, 7, 5, 5, "gable", "fletching_table", "arrows"),
            Lodge("归猎宿营屋", 18, 1, 7, 5, 5, "saltbox", "smoker", "bunks"),
        ),
    ),
    "garen": (
        "外瓮城换防院",
        "两本值班簿差了一刻钟",
        (
            Lodge("换防门楼", -17, 0, 5, 7, 8, "battlement", "lectern", "watch"),
            Lodge("盾匠修理房", 17, -3, 8, 5, 5, "shed", "smithing_table", "metal"),
        ),
    ),
    "yasuo": (
        "听风竹桥",
        "客人的草席靠在背风处",
        (
            Lodge("竹笛削制间", -16, 1, 6, 6, 5, "screen", "crafting_table", "flutes"),
            Lodge("避雨旅舍", 18, -3, 7, 5, 5, "hip", "loom", "linen"),
        ),
    ),
    "leona": (
        "晨光礼道",
        "先照到东座，再照到盾心",
        (
            Lodge("日冕候礼廊", -17, -1, 8, 5, 6, "colonnade", "lectern", "watch"),
            Lodge("镜盾磨坊", 17, 0, 6, 7, 5, "skylight", "grindstone", "optics"),
        ),
    ),
    "diana": (
        "弦月映池",
        "倒影里还能读出旧月名",
        (
            Lodge("残月抄经室", -18, 1, 7, 5, 5, "vault", "lectern", "archive"),
            Lodge("夜汲亭", 15, -3, 5, 6, 6, "oculus", "cauldron", "water"),
        ),
    ),
    "nami": (
        "双汊引航栈桥",
        "退潮时把缆绳绕回第三桩",
        (
            Lodge("晒网船棚", -19, -2, 8, 5, 5, "sail", "loom", "nets"),
            Lodge("潮尺值更所", 15, 1, 5, 6, 8, "lantern", "cartography_table", "water"),
        ),
    ),
    "sona": (
        "共鸣小剧庭",
        "休止的一拍留给等候的人",
        (
            Lodge("琴弦调律室", -17, -3, 7, 5, 5, "vault", "note_block", "music"),
            Lodge("候场更衣间", 17, 1, 6, 6, 5, "screen", "loom", "linen"),
        ),
    ),
    "vi": (
        "转辙检修场",
        "吊索已归位，轮轴待复验",
        (
            Lodge("传动检修棚", -18, -1, 8, 6, 6, "sawtooth", "smithing_table", "metal"),
            Lodge("配货签收室", 16, 1, 5, 6, 5, "shed", "cartography_table", "stores"),
        ),
    ),
    "ornn": (
        "山炉风箱院",
        "冷坯在左，回火件在右",
        (
            Lodge("进风炉屋", -17, 0, 7, 6, 6, "chimney", "blast_furnace", "metal"),
            Lodge("试坯冷却间", 17, -3, 7, 5, 5, "vault", "anvil", "water"),
        ),
    ),
    "zyra": (
        "分株苗庭",
        "嫩枝已向另一间暖房生根",
        (
            Lodge("插枝拱棚", -17, -2, 8, 5, 5, "glasshouse", "composter", "cuttings"),
            Lodge("种袋晾房", 17, 1, 6, 6, 5, "trellis", "barrel", "stores"),
        ),
    ),
    "thresh": (
        "离岸渡灯廊",
        "空格里的名字有人记得",
        (
            Lodge("无名寄信处", -17, 1, 7, 6, 5, "vault", "lectern", "archive"),
            Lodge("摆渡守夜塔", 16, -3, 5, 5, 8, "lantern", "soul_lantern", "watch"),
        ),
    ),
    "ezreal": (
        "探方营门",
        "断层下的两块陶片能够拼合",
        (
            Lodge("遗物拼合棚", -17, 0, 8, 5, 5, "sail", "stonecutter", "relics"),
            Lodge("剖面记录室", 17, -2, 6, 6, 5, "terraced", "cartography_table", "archive"),
        ),
    ),
}

GLASS = dict(
    ahri="pink",
    lux="light_blue",
    ashe="white",
    garen="blue",
    yasuo="cyan",
    leona="yellow",
    diana="purple",
    nami="cyan",
    sona="pink",
    vi="orange",
    ornn="red",
    zyra="lime",
    thresh="green",
    ezreal="orange",
)


def path(s, material, points, radius=1):
    for (x, z), (u, v) in zip(points, points[1:]):
        count = max(abs(u - x), abs(v - z), 1)
        for i in range(count + 1):
            a = round(x + (u - x) * i / count)
            b = round(z + (v - z) * i / count)
            s.fill(a - radius, 1, b - radius, a + radius, 1, b + radius, material)


def crown(s, p, r, glass):
    x, z, w, d, h = r.x, r.z, r.width, r.depth, r.height + 1
    x1, x2, z1, z2 = x - w, x + w, z - d, z + d
    kind = r.roof
    if kind == "gable":
        s.gable(x1 - 1, z1 - 1, x2 + 1, z2 + 1, h, p.roof, p.wall)
    elif kind == "hip":
        s.hip(x1 - 1, z1 - 1, x2 + 1, z2 + 1, h, p.roof, 4)
        s.fill(x1 + 3, h + 3, z1 + 3, x2 - 3, h + 3, z2 - 3, p.post)
    elif kind in ("vault", "glasshouse", "oculus", "observatory"):
        for dx in range(-w, w + 1):
            y = h + round(4 * math.sqrt(max(0, 1 - (dx / w) ** 2)))
            for dz in range(-d, d + 1):
                material = p.post if dz in (-d, 0, d) else glass if kind != "vault" else p.wall
                s.block(x + dx, y, z + dz, material)
                if abs(dz) == d:
                    s.fill(x + dx, h, z + dz, x + dx, y - 1, z + dz, glass)
        if kind == "observatory":
            for i in range(7):
                s.block(x - 3 + i, h + 4 + i // 2, z, p.trim)
            s.block(x + 4, h + 8, z, "sea_lantern")
        elif kind == "oculus":
            s.fill(x - 1, h + 4, z - 1, x + 1, h + 4, z + 1, "air")
    elif kind in ("shed", "saltbox", "sawtooth", "sail"):
        for dx in range(-w - 1, w + 2):
            rise = (dx + w + 1) // 4
            if kind == "sawtooth":
                rise = (dx + w + 1) % 6 // 2
            if kind == "saltbox":
                rise = max(0, 4 - abs(dx - 2) // 2)
            if kind == "sail":
                rise = abs(dx) // 3
            for dz in range(-d - 1, d + 2):
                mat = ("white_wool" if (dz + d) % 5 else glass) if kind == "sail" else p.wall
                s.block(x + dx, h + rise, z + dz, mat)
                if abs(dz) == d and rise:
                    s.fill(x + dx, h, z + dz, x + dx, h + rise - 1, z + dz, glass)
    else:
        s.fill(x1 - 1, h, z1 - 1, x2 + 1, h, z2 + 1, p.wall)
        if kind in ("skylight", "trellis", "screen"):
            for dx in range(-w + 2, w - 1):
                for dz in range(-d + 1, d):
                    s.block(x + dx, h, z + dz, p.post if dx % 4 == 0 else glass)
            if kind == "trellis":
                for dx in range(-w, w + 1, 3):
                    s.fill(
                        x + dx,
                        h + 1,
                        z - 2,
                        x + dx,
                        h + 1,
                        z + 2,
                        "flowering_azalea_leaves",
                        persistent="true",
                    )
        if kind in ("battlement", "terraced", "colonnade"):
            for dx in range(-w, w + 1, 3):
                for zz in (z1, z2):
                    s.fill(x + dx, h + 1, zz, x + dx + 1, h + 2, zz, p.trim)
            if kind == "terraced":
                s.fill(x1 + 2, h + 1, z1 + 2, x2 - 2, h + 2, z2 - 2, p.trim)
        if kind == "chimney":
            for dx, dy in [(-3, 7), (2, 4)]:
                s.fill(x + dx, h, z - 2, x + dx + 1, h + dy, z, p.post)
                s.block(x + dx, h + dy + 1, z - 1, "shroomlight")
        if kind == "lantern":
            for dx in (-2, 2):
                for dz in (-2, 2):
                    s.fill(x + dx, h + 1, z + dz, x + dx, h + 5, z + dz, p.post)
            s.fill(x - 1, h + 2, z - 1, x + 1, h + 3, z + 1, p.light)
            s.hip(x - 3, z - 3, x + 3, z + 3, h + 6, p.roof, 3)


def furnish(s, p, r):
    x, z, w, d = r.x, r.z, r.width, r.depth
    a, b = x - w + 2, z - d + 2
    s.block(a, 2, b, r.work)
    # Shallow work bays along the back wall keep both walk-through doors open.
    left, right, back = x - w + 1, x + w - 1, z - d + 1
    kind = r.interior
    if kind == "tea":
        s.fill(left + 1, 2, back, right - 1, 2, back, "cherry_planks")
        s.fill(left + 2, 4, back, left + 5, 4, back, "cherry_slab", type="top")
        for u in (left + 2, left + 4):
            s.block(u, 5, back, "flower_pot")
        s.block(a, 2, b, "smoker")
        s.block(a, 3, b, "bricks")
        s.block(a + 1, 2, b, "water_cauldron", level="3")
        s.fill(x - 2, 2, z - 1, x + 1, 2, z - 1, "polished_andesite_slab")
        for u in (x - 2, x + 1):
            s.block(u, 2, z - 2, "cherry_stairs", facing="north")
    elif kind in ("linen", "bunks"):
        cloth = "pink" if kind == "linen" else "light_blue"
        for u in (left + 1, right - 1):
            s.bed(u, back + 1, cloth)
            s.block(u, 2, back, "barrel", facing="south")
            s.block(u, 3, back, "lantern")
        s.fill(left + 1, 4, back, left + 2, 4, back + 2, cloth + "_wool")
        s.fill(left + 2, 2, back + 3, left + 2, 4, back + 3, "spruce_fence")
        s.block(right - 1, 2, z + 2, r.work)
        s.block(right - 2, 2, z + 2, "barrel", facing="south")
    elif kind == "archive":
        for u in (left + 1, right - 1):
            s.fill(u - 1, 2, back, u + 1, 4, back, "bookshelf")
            s.fill(u - 1, 5, back, u + 1, 5, back, "dark_oak_slab")
        s.fill(x - 2, 2, b, x + 1, 2, b, "dark_oak_planks")
        s.block(x - 1, 3, b, "lectern", facing="south")
        s.block(x + 1, 3, b, "lantern")
        s.block(x - 1, 2, b + 2, "spruce_stairs", facing="south")
        s.block(left, 2, z + 2, "cartography_table")
    elif kind == "optics":
        s.fill(left + 1, 2, back, right - 1, 2, back, "quartz_bricks")
        for i, glass in enumerate(("red", "yellow", "cyan")):
            s.block(left + 1 + i, 3, back, glass + "_stained_glass")
        s.block(x + 1, 3, back, "amethyst_cluster", facing="up")
        s.block(x - 2, 2, b + 2, "tinted_glass")
        s.block(x - 2, 3, b + 2, "light_blue_stained_glass")
    elif kind == "arrows":
        for u in (left + 1, x, right - 1):
            s.fill(u, 2, back, u, 3, back, "hay_block")
            s.block(u, 4, back, "target")
        s.fill(left, 2, b + 1, left + 2, 2, b + 1, "spruce_planks")
        s.block(left + 2, 3, b + 1, "lantern")
        s.block(right - 1, 2, z + 2, "fletching_table")
    elif kind == "watch":
        s.fill(left + 1, 2, back, x, 2, back, "polished_andesite")
        s.block(left + 1, 3, back, "bell")
        s.block(x, 3, back, "lectern", facing="south")
        s.fill(right - 2, 2, back, right, 3, back, "barrel", facing="south")
        s.block(left + 1, 2, z + 2, "dark_oak_stairs", facing="west")
    elif kind == "metal":
        s.fill(left, 2, back, left + 2, 4, back, "bricks")
        s.fill(left + 1, 2, back, left + 2, 2, back, "blast_furnace", facing="south")
        s.block(left + 1, 4, back, "shroomlight")
        s.block(a + 1, 2, b, "anvil", facing="east")
        s.fill(x, 2, back, right - 1, 2, back, "smooth_stone")
        s.block(right - 2, 3, back, "grindstone", face="floor", facing="south")
        s.block(right - 1, 2, z + 2, "raw_iron_block")
    elif kind == "flutes":
        s.fill(left, 2, back, right - 1, 2, back, "bamboo_mosaic")
        for i in range(6):
            s.fill(left + 1 + i, 3, back, left + 1 + i, 3 + i % 3, back, "stripped_bamboo_block")
        s.fill(left, 4, b, left, 4, b + 2, "bamboo_slab")
        s.block(x + 1, 2, b + 2, "note_block")
        s.block(x + 2, 2, b + 2, "crafting_table")
    elif kind == "water":
        for u in (left + 1, left + 2, x + 1):
            s.block(u, 2, back, "water_cauldron", level="3")
        s.fill(left, 3, back - 1, left + 3, 3, back - 1, p.trim)
        s.block(x, 2, b, "barrel", facing="south")
        s.block(right - 1, 2, b, "lantern")
        s.fill(right - 2, 2, back, right - 1, 3, back, p.wall)
        s.block(right - 2, 4, back, p.light)
    elif kind == "nets":
        s.fill(left, 2, back, left + 3, 3, back, "barrel", facing="south")
        for u in (x, x + 4):
            s.fill(u, 2, back, u, 5, back, "stripped_spruce_log")
        s.fill(x, 5, back, x + 4, 5, back, "spruce_log", axis="x")
        s.fill(x + 1, 3, back, x + 3, 4, back, "iron_bars")
        s.block(right - 1, 2, z + 2, "loom")
    elif kind == "music":
        s.fill(left, 2, back, right - 1, 2, back, "birch_planks")
        for u in range(left + 1, right - 1, 2):
            s.fill(u, 3, back, u, 3 + (u - left) % 3, back, "stripped_birch_log")
        s.fill(x - 2, 2, b + 1, x + 1, 2, b + 1, "note_block")
        s.block(x + 1, 2, b + 2, "jukebox")
        s.block(left + 1, 2, z + 2, "birch_stairs", facing="west")
    elif kind == "stores":
        for u in (left + 1, x, right - 1):
            s.fill(u, 2, back, u + 1, 3, back, "barrel", facing="south")
            s.fill(u, 4, back, u + 1, 4, back, "spruce_slab")
        s.block(x - 1, 2, b + 2, "cartography_table")
        s.block(x, 2, b + 2, "spruce_planks")
        s.block(x, 3, b + 2, "lantern")
    elif kind == "cuttings":
        s.fill(left, 2, back, right, 2, back + 1, "rooted_dirt")
        for i, flower in enumerate(("azalea", "flowering_azalea", "fern", "azalea")):
            u = left + 1 + 2 * i
            s.block(u, 3, back, flower)
        s.fill(left, 3, back + 1, right, 3, back + 1, "spruce_slab")
        s.block(right - 1, 2, z + 2, "water_cauldron", level="3")
    elif kind == "relics":
        s.fill(left, 2, back, right - 1, 2, back, "cut_sandstone")
        for i, relic in enumerate(("decorated_pot", "chiseled_sandstone", "flower_pot", "decorated_pot")):
            s.block(left + 1 + i * 2, 3, back, relic)
        s.fill(x - 2, 2, b + 2, x + 1, 2, b + 2, "smooth_sandstone_slab", type="top")
        s.block(x - 2, 3, b + 2, "sandstone_slab")
    # Keep the working block accessible even when a built-in bench shares its bay.
    s.block(a, 2, b, r.work)


def lodge(s, p, r, glass):
    x, z, w, d, h = r.x, r.z, r.width, r.depth, r.height
    s.fill(x - w - 1, 1, z - d - 1, x + w + 1, 1, z + d + 1, p.path)
    for u in range(x - w + 1, x + w):
        for v in (z - d + 1, z + d - 1):
            s.block(u, 1, v, p.trim)
    s.block(x + 2, 1, z, p.light)
    for xx in (x - w, x + w):
        s.fill(xx, 2, z - d, xx, h, z + d, p.wall)
        s.fill(xx, 3, z - d + 2, xx, h - 1, z + d - 2, glass)
    for zz in (z - d, z + d):
        s.fill(x - w, 2, zz, x + w, h, zz, p.wall)
        for u in (x - w + 2, x + w - 2):
            s.fill(u - 1, 3, zz, u + 1, 4, zz, glass)
        for xx in (x - w, x + w):
            s.fill(xx, 2, zz, xx, h, zz, p.post)
    # The gate-facing door opens onto the side lane. A second door opens
    # toward the common waterway, stage or workshop yard.
    side = x + (w if x < 0 else -w)
    s.fill(x - 1, 2, z + d, x + 1, 4, z + d, "air")
    s.fill(side, 2, z - 1, side, 4, z + 1, "air")
    s.block(x - w + 1, h - 1, z - d + 1, p.light)
    s.block(x + w - 1, h - 1, z + d - 1, p.light)
    s.block(x, h, z + d, p.light)
    if r.roof == "observatory":
        # A stair along the east wall reaches the instrument gallery above the archive.
        for i in range(5):
            s.fill(
                x + w - 3,
                2 + i,
                z + d - 2 - i,
                x + w - 2,
                2 + i,
                z + d - 2 - i,
                "quartz_stairs",
                facing="north",
            )
        s.fill(x - w + 1, 6, z - d + 1, x + w - 1, 6, z + d - 7, p.path)
        s.block(x - w + 2, 7, z - d + 2, "lectern")
        s.fill(x - w + 1, 8, z - d, x + w - 1, 9, z - d, glass)
    crown(s, p, r, glass)
    furnish(s, p, r)
    s.sign(x + 3, z + d + 1, [r.name])


def landscape(s, p, hero):
    # Each court has its own cross-section and axis of movement.
    if hero in ("ahri", "yasuo", "nami", "diana"):
        for z in range(-8, 7):
            center = round(2 * math.sin(z / 4)) if hero != "diana" else round(z * z / 16) - 2
            for x in range(center - 2, center + 3):
                s.block(x, 0, z, "clay" if hero != "nami" else p.wall)
                s.block(x, 1, z, "water")
            for x in (center - 3, center + 3):
                s.block(x, 1, z, p.trim)
        for z in (-9, 7):
            s.fill(-5, 1, z, 5, 1, z, p.trim)
        for z in (-4, 3):
            s.fill(-6, 2, z - 1, 6, 2, z + 1, p.path)
            for x in (-5, 5):
                s.block(x, 3, z - 2, p.post)
                s.block(x, 4, z - 2, p.light)
        if hero == "ahri":
            for x, z in [(-7, 1), (7, 5), (5, -8), (-6, -7)]:
                s.block(x, 2, z, "mossy_cobblestone")
                s.block(x, 3, z, "pearlescent_froglight")
                s.block(x, 4, z, "dark_prismarine_slab")
        elif hero == "yasuo":
            for x, z, h in [(-6, -7, 6), (-7, -6, 4), (7, -7, 8), (7, 7, 5)]:
                s.fill(x, 2, z, x, h, z, "bamboo_block")
        elif hero == "diana":
            for x in range(-4, 5):
                for y in range(9):
                    if x * x + (y - 4) ** 2 <= 16 and (x - 2) ** 2 + (y - 6) ** 2 > 12:
                        s.block(x, y + 3, -7, "calcite")
        else:
            for x in (-7, 6):
                s.fill(x, 1, -8, x, 7, -8, p.post)
                s.block(x, 8, -8, p.light)
    elif hero in ("lux", "leona"):
        for x in range(-6, 7):
            for z in range(-6, 7):
                if abs(math.hypot(x, z) - 5) < 0.6 or x == 0:
                    s.block(x, 1, z, p.trim)
        if hero == "lux":
            for k in range(7):
                s.block(k - 3, k + 2, -4, p.post)
            s.block(4, 9, -4, "sea_lantern")
        else:
            for z in range(5):
                s.fill(0, 2, z - 3, 0, 6 - z, z - 3, "gold_block" if z == 0 else p.trim)
    elif hero == "ashe":
        for z in (-6, 0, 6):
            s.fill(-4, 1, z, 4, 2, z, "spruce_planks")
            s.fill(2, 3, z, 3, 3, z, "snow_block")
        for x in (-5, 5):
            s.fill(x, 2, -6, x, 7, -6, p.post)
            s.block(x, 8, -6, p.light)
    elif hero == "garen":
        for x, z in [(-5, -4), (5, 4)]:
            s.fill(x - 2, 2, z, x + 2, 3, z, p.wall)
            for u in (x - 2, x + 2):
                s.block(u, 4, z, p.trim)
            s.block(x, 2, z + 1, "blue_carpet")
    elif hero == "sona":
        for z in range(-6, 1):
            w = 7 - abs(z + 3) // 2
            s.fill(-w, 1, z, w, 2, z, "cherry_planks")
        for z in (3, 6):
            for x in range(-5, 6):
                s.block(x, 2, z + (1 if abs(x) > 3 else 0), "birch_stairs", facing="south")
        for x in (-6, 6):
            s.block(x, 3, -3, "note_block")
    elif hero == "vi":
        for x in (-3, 3):
            s.fill(x, 2, -7, x, 2, 6, "rail", shape="north_south")
            s.fill(x, 3, -6, x, 9, -6, p.post)
        s.fill(-5, 10, -6, 5, 10, -6, "cut_copper")
        s.fill(0, 7, -6, 0, 9, -6, "chain")
        s.block(0, 6, -6, "raw_iron_block")
    elif hero == "ornn":
        for x in (-4, 4):
            s.fill(x - 1, 1, -6, x + 1, 1, 4, "blackstone")
            s.fill(x, 1, -5, x, 1, 3, "magma_block")
            for z in (-5, -1, 3):
                s.block(x, 2, z, "iron_bars")
        s.fill(-5, 2, 5, 5, 2, 6, p.path)
    elif hero == "zyra":
        for x, z in [(-4, -4), (3, -2), (-2, 4)]:
            s.fill(x - 1, 1, z - 1, x + 1, 2, z + 1, "moss_block")
            s.block(x, 3, z, "flowering_azalea")
        for i in range(-5, 6):
            s.block(i, 6 + round(2 * math.cos(i / 3)), -6, "flowering_azalea_leaves", persistent="true")
        for x in (-5, 5):
            s.fill(x, 2, -6, x, 6, -6, "mangrove_log")
    elif hero == "thresh":
        for z in (-6, 0, 6):
            for x in (-4, 4):
                s.fill(x, 2, z, x, 5, z, p.post)
                s.block(x, 6, z, "soul_lantern")
        s.fill(-2, 1, -7, 2, 1, 7, "dark_oak_planks")
    elif hero == "ezreal":
        for x in range(-6, 7):
            for z in range(-5, 5):
                y = 0 if abs(x) < 5 and abs(z) < 4 else 1
                s.block(x, y, z, "chiseled_sandstone" if (x - z) % 5 == 0 else "terracotta")
                if y == 0:
                    s.block(x, 1, z, "air")
        for x, h in [(-4, 5), (2, 3)]:
            s.fill(x, 1, -3, x, h, -3, "cut_sandstone")


def threshold(s, p, hero, rooms):
    """Architectural details on the gate-facing facades, outside the clear aisles."""
    left, right = rooms
    for room in rooms:
        x, z = room.x, room.z + room.depth
        for side in (-1, 1):
            xx = x + side * 3
            s.fill(xx, 2, z, xx, room.height, z, p.post)
            s.block(xx, 4, z + 1, p.light)
            s.block(xx, 5, z + 1, p.roof + "_slab")
    if hero == "ahri":
        # A sleeve-drying gallery around the shrine keeper's house.
        for x in (right.x + 2, right.x + 5):
            s.fill(x, 2, 9, x, 5, 9, "stripped_cherry_log")
        s.fill(right.x + 1, 6, 8, right.x + 6, 6, 10, "dark_prismarine_slab")
        for i, c in enumerate(("white", "pink", "red")):
            s.block(right.x + 2 + i, 5, 9, c + "_wool")
    elif hero == "lux":
        for u in range(-4, 5):
            y = 6 + round(math.sqrt(max(0, 16 - u * u)))
            s.block(left.x + u, y, left.z - 3, "waxed_cut_copper")
            s.block(left.x + u, y + 1, left.z - 3, "light_blue_stained_glass")
    elif hero == "ashe":
        for x in (left.x - 4, left.x - 1):
            s.fill(x, 2, 5, x, 5, 5, "stripped_spruce_log")
        s.fill(left.x - 5, 6, 5, left.x, 6, 5, "spruce_log", axis="x")
        s.fill(left.x - 4, 5, 5, left.x - 3, 5, 5, "brown_wool")
    elif hero == "garen":
        for dx in (-3, 3):
            s.fill(
                left.x + dx, 6, left.z + left.depth + 1, left.x + dx, 8, left.z + left.depth + 1, "blue_wool"
            )
    elif hero == "yasuo":
        for x, h in [(left.x - 3, 3), (left.x, 4), (left.x + 3, 2)]:
            s.fill(x, 7, 0, x, 8, 0, "chain")
            s.fill(x, 9, 0, x, 9 + h, 0, "stripped_bamboo_block")
    elif hero == "leona":
        for x in range(left.x - 6, left.x + 7, 3):
            s.fill(x, 2, left.z - 4, x, 6, left.z - 4, "quartz_pillar")
            s.block(x, 7, left.z - 4, "chiseled_sandstone")
        for x in range(-3, 4):
            s.block(x, 8 + round(math.sqrt(9 - x * x)), -4, "yellow_stained_glass")
    elif hero == "diana":
        for i in range(6):
            s.block(right.x - 3 + i, 7 + abs(2 - i) // 2, right.z - 4, "calcite")
    elif hero == "nami":
        for i in range(5):
            x = left.x - left.width + i
            s.fill(x, 2, 4, x, 2, 7, "warped_planks")
            s.block(x, 3, 7, "warped_slab")
        for x in (left.x - left.width, left.x - left.width + 4):
            s.fill(x, 3, 7, x, 6, 7, "stripped_spruce_log")
        s.fill(left.x - left.width, 7, 7, left.x - left.width + 4, 7, 7, "spruce_log", axis="x")
        for i in (1, 2, 3):
            s.block(left.x - left.width + i, 6, 7, "iron_bars")
    elif hero == "sona":
        for i in range(5):
            s.fill(left.x - 4 + i * 2, 6, 4, left.x - 4 + i * 2, 7 + i, 4, "stripped_birch_log")
    elif hero == "vi":
        for i in range(7):
            s.block(left.x - 4 + i, 6 + min(i, 6 - i), left.z + left.depth, "exposed_cut_copper")
    elif hero == "ornn":
        for i in range(5):
            s.block(left.x - 4 + i, 5 + i, left.z + left.depth, "polished_basalt")
            s.block(left.x - 4 + i, 6 + i, left.z + left.depth, "waxed_cut_copper")
    elif hero == "zyra":
        for i in range(7):
            s.block(left.x - 4 + i, 6 + min(i, 6 - i), left.z + 4, "mangrove_roots")
            s.block(
                left.x - 4 + i, 7 + min(i, 6 - i), left.z + 4, "flowering_azalea_leaves", persistent="true"
            )
    elif hero == "thresh":
        for dx in (-3, 3):
            s.fill(
                right.x + dx,
                7,
                right.z + right.depth + 1,
                right.x + dx,
                9,
                right.z + right.depth + 1,
                "chain",
            )
            s.block(right.x + dx, 6, right.z + right.depth + 1, "soul_lantern", hanging="true")
    elif hero == "ezreal":
        for dx, h in [(-6, 7), (5, 5)]:
            s.fill(right.x + dx, 2, 5, right.x + dx, h, 5, "chiseled_sandstone")
            s.fill(right.x + dx - 1, h + 1, 5, right.x + dx + 1, h + 1, 5, "cut_sandstone")


def apron_rise(hero, z):
    # The old mountain gate can project a few blocks below a nearby river.
    # Keep both furnace rooms dry on a plinth, tapering to the old threshold.
    return max(0, min(3, 11 - z)) if hero == "ornn" else 0


def make(hero):
    title, story, rooms = DESIGNS[hero]
    p = PLANS[hero]
    s = Site(81, 45, p.wall, p.path, footing=6, prepare=False, centered=True)
    # Two walkable, three-wide lanes return to the old gate around the focal landscape.
    for r in rooms:
        sign = -1 if r.x < 0 else 1
        path(s, p.path, [(0, 11), (sign * 5, 9), (r.x, r.z + r.depth + 1), (r.x, r.z + 1)])
        path(s, p.path, [(0, -10), (sign * 7, -8), (sign * 8, r.z), (r.x, r.z)])
        path(s, p.path, [(sign * 7, -8), (sign * 8, 5), (sign * 5, 9)])
    s.fill(-7, 1, -8, 7, 1, 7, p.path)
    landscape(s, p, hero)
    for r in rooms:
        lodge(s, p, r, GLASS[hero] + "_stained_glass")
    threshold(s, p, hero, rooms)
    s.sign(-3, 9, [title, story[:8], story[8:], "循门楼入内"])
    for x in (-3, 3):
        s.block(x, 1, 10, p.light)
    for x in (-4, 4):
        s.fill(x, 2, -9, x, 3, -9, p.post)
        s.block(x, 4, -9, p.light)
    if hero == "ornn":
        s.blocks = {(x, y + apron_rise(hero, z), z): b for (x, y, z), b in s.blocks.items()}
        for (x, y, z), state in list(s.blocks.items()):
            if 8 <= z <= 10 and abs(x) <= 2 and y == 1 + apron_rise(hero, z) and state[0] == p.path:
                s.block(x, y, z, "polished_blackstone_brick_stairs", facing="north")
    return s


def generate(heroes=None):
    for site, hero, *_ in SITES:
        if not hero or heroes and hero not in heroes:
            continue
        path = DATA / "worldgen/structure" / (site + ".json")
        cfg = json.loads(path.read_text())
        gate = stops(TRAILS[hero])["g"]
        s = make(hero)
        columns = defaultdict(dict)
        for (x, y, z), state in s.blocks.items():
            columns[x, z][y] = state
        tiles = defaultdict(list)
        for (x, z), column in columns.items():
            wx, wz = gate.point(x, z - 22)
            assert -136 <= wx <= 135 and -136 <= wz <= 135
            # Only clear the authored footprint. Backfill thin slopes and support
            # open waterfront decks on regularly spaced piles.
            low = min(column)
            if hero != "nami" or (x % 4 == 0 and z % 4 == 0):
                for y in range(-4, low):
                    column[y] = (PLANS[hero].wall, (), None)
            for y in range(1, max(7, max(column) + 2)):
                column.setdefault(y, ("air", (), None))
            tx = (wx + 8) // 16 * 16 - 8
            tz = (wz + 8) // 16 * 16 - 8
            for y, (name, props, tag) in column.items():
                tiles[tx, tz].append(
                    ((wx - tx, y + 6 + gate.rise, wz - tz), (name, facing(props, gate.rotation), tag))
                )
        cfg["approach"] = []
        for (tx, tz), records in sorted(tiles.items()):
            cfg["approach"].append(dict(x=tx, z=tz, width=16, depth=16))
            write_section(
                DATA / f"structure/precincts/{site}/approach/{tx}_{tz}.nbt", [16, HEIGHT, 16], records, []
            )
        path.write_bytes(
            (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").replace("\n", "\r\n").encode()
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("heroes", nargs="*", choices=None)
    generate(parser.parse_args().heroes)
