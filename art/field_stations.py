"""Small installations made for the four expedition stops; build only over existing open paving."""

# Rows span a five-block-wide pocket alongside the main path. Digits describe the
# heights of individual columns. Zero leaves a walkable aisle through the installation.
SCENES = {
    "ahri": (
        "樱灯回廊",
        "cherry_wood",
        "pink_stained_glass",
        "pearlescent_froglight",
        ("30003", "02020", "00100"),
    ),
    "lux": (
        "三棱分光阵",
        "quartz_pillar",
        "light_blue_stained_glass",
        "sea_lantern",
        ("00400", "03030", "20002"),
    ),
    "ashe": ("越岭烽标", "stripped_spruce_log", "blue_ice", "ochre_froglight", ("40000", "00200", "00003")),
    "garen": (
        "隘口盾墙",
        "stone_bricks",
        "polished_andesite",
        "chiseled_stone_bricks",
        ("32023", "10001", "20002"),
    ),
    "yasuo": (
        "竹风听筒",
        "bamboo_block",
        "stripped_bamboo_block",
        "verdant_froglight",
        ("40302", "00000", "10203"),
    ),
    "leona": ("日影测台", "cut_sandstone", "gold_block", "glowstone", ("00100", "11411", "00200")),
    "diana": ("弯月测弧", "polished_basalt", "calcite", "pearlescent_froglight", ("03330", "20002", "10000")),
    "nami": ("潮位水尺", "prismarine_bricks", "dark_prismarine", "sea_lantern", ("10004", "02030", "00100")),
    "sona": (
        "弦音阶管",
        "stripped_birch_log",
        "amethyst_block",
        "pearlescent_froglight",
        ("12343", "00000", "10101"),
    ),
    "vi": ("试重吊架", "cut_copper", "iron_block", "copper_bulb", ("33033", "00000", "10001")),
    "ornn": (
        "回火砧列",
        "polished_blackstone",
        "polished_basalt",
        "magma_block",
        ("44000", "00220", "00011"),
    ),
    "zyra": ("螺旋芽床", "rooted_dirt", "moss_block", "flowering_azalea_leaves", ("22210", "10020", "01320")),
    "thresh": (
        "引魂灯湾",
        "polished_blackstone_bricks",
        "polished_basalt",
        "soul_soil",
        ("40004", "03030", "00200"),
    ),
    "ezreal": (
        "断柱剖面",
        "cut_sandstone",
        "chiseled_sandstone",
        "gilded_blackstone",
        ("40010", "00100", "03002"),
    ),
}


def install(hero, stage, width, depth, at, records, palette, place):
    _, foot, shaft, cap, pattern = SCENES[hero]
    sx, sy, sz = at

    # Prefer an open shoulder with an aisle leading back to the original sign.
    # Fit a smaller cross-section at cramped stops instead of cutting into a facade.
    def name(pos):
        b = records.get(pos)
        return str(palette[int(b["state"])]["Name"]) if b is not None else ""

    for rows in [pattern, tuple(row[1:4] for row in pattern), ("202", "010")]:
        candidates = []
        for x in range(width - len(rows[0]) + 1):
            for z in range(depth - len(rows) + 1):
                cells = [
                    (x + i, z + j, int(h))
                    for j, row in enumerate(rows)
                    for i, h in enumerate(row)
                    if h != "0"
                ]
                if any(
                    max(abs(u - sx), abs(v - sz)) < 2
                    or name((u, sy - 1, v)) in ("", "minecraft:air", "minecraft:water")
                    or any(name((u, sy + k, v)) != "minecraft:air" for k in range(h + 1))
                    for u, v, h in cells
                ):
                    continue
                candidates.append((sum((u - sx) ** 2 + (v - sz) ** 2 for u, v, h in cells), cells))
        if candidates:
            cells = min(candidates)[1]
            for u, v, h in cells:
                for k in range(h):
                    place(u, sy + k, v, cap if k == h - 1 else foot if k == 0 else shaft)
            return len(cells)
    return 0


# Each group has three differently oriented survey sites. Unlike a sign beside a
# hall, these pockets are reached by leaving the main street and entering the scene.
OUTPOSTS = {
    "ahri": (
        "溪灯茶席/听水石座/狐火书案",
        "桐灯下压着一张空纸/最轻的脚步才能听清流水/卷中夹着故乡的花瓣",
        "24042/10001/00000/10101/22022",
    ),
    "lux": (
        "缺星抄本台/子午观测站/棱光实验坪",
        "将缺星的位置抄在纸上/白昼才看得清仪器的影线/透明的玻璃能让两束光重合",
        "00400/02020/10001/00100/20002",
    ),
    "ashe": (
        "折箭窖/归猎皮棚/远火望台",
        "先用木棍测量断箭/猎袋留下皮革的缝线/趁白昼从林线上辨认烽标",
        "40104/30003/00000/02020/10001",
    ),
    "garen": (
        "试甲矮墙/军邮值房/交接岗",
        "铁锭能比对武库炉印/用纸记下缺席哨兵/交接口令须空手示信",
        "44344/20002/00000/20002/33033",
    ),
    "yasuo": (
        "听竹风口/檐雨坐席/木剑练步场",
        "白昼可追踪竹梢的摇动/空手静坐才能听见细雨/从木棍而不是刀锋开始",
        "40001/00030/20300/03000/10004",
    ),
    "leona": (
        "晨焰座/日影标尺/镜盾架",
        "火把补齐阴影边缘/俯视刻度，不要直视太阳/铁锭的亮面可以反光",
        "00100/00200/12400/00200/00100",
    ),
    "diana": (
        "映月石沿/残页廊/静潭石凳",
        "俯视映月处寻找缺口/用纸抄下月相/把手放空，让倒影归一",
        "03330/20002/10000/20002/03300",
    ),
    "nami": (
        "浮标泊位/灯岬信号所/浅湾流速池",
        "橡木船是对照用的样舟/白天记录岸标的相对方位/海带的弯向就是退潮的方向",
        "40001/03002/00200/02030/10004",
    ),
    "sona": (
        "停拍茶座/羽音试场/起奏指挥台",
        "第一拍留给空着的手/羽毛会随着回声颤动/举一根短木棍给出起拍",
        "12341/00000/10101/00000/14321",
    ),
    "vi": (
        "铆钉台/吊钩检修坑/红石信号栈",
        "拿铁锭作硬度对照/低头检查吊钩的落点/检修台缺的是红石信号",
        "44044/20002/10001/00000/22022",
    ),
    "ornn": (
        "试坯砧/炭火候台/冷锻水槽",
        "铁坯的纹路能辨别裂痕/煤炭给出稳定的温度/用一桶清水校验淬槽",
        "44000/33000/00200/00022/00011",
    ),
    "zyra": (
        "休眠种床/育芽镜室/盘根观察坪",
        "小麦种子适合做发芽对照/透明玻璃能观察幼芽/俯视地面可认出根脉",
        "22220/10020/10320/10000/01110",
    ),
    "thresh": (
        "守渡灯座/无名信台/解链回环",
        "普通灯笼也能给归魂指路/需要一张纸抄录空白页/空手才能解开最后的锁链",
        "40004/03030/00200/03030/10001",
    ),
    "ezreal": (
        "旧营坐标桌/断柱观象台/扫沙探方",
        "把营地的坐标写在纸上/白天看柱影可以校准方位/用刷子轻扫易碎的石刻",
        "40010/00001/00200/03000/00013",
    ),
}


def build_outpost(data, site, hero, index, stop, sections, reserved):
    import gzip
    import json
    import nbtlib as nbt
    from nbtlib import Compound, Int, List, String

    names, clues, plan = OUTPOSTS[hero]
    name, clue = names.split("/")[index], clues.split("/")[index]
    _, foot, shaft, cap, _ = SCENES[hero]
    rows = plan.split("/")
    for _ in range(index):
        rows = list(zip(*rows[::-1]))
    ex, ez = stop["east"], stop["south"]

    def distance(s):
        return ((s["x"] + s["width"] // 2 - ex) ** 2 + (s["z"] + s["depth"] // 2 - ez) ** 2) ** 0.5

    candidates = sorted(
        (s for s in sections if 14 <= distance(s) <= 52 and (s["x"], s["z"]) not in reserved),
        key=lambda s: abs(distance(s) - (24 + index * 4)),
    )
    for sec in candidates:
        filename = f"{sec['x']}_{sec['z']}"
        base = data / "structure" / "precincts" / site
        tile = nbt.load(base / (filename + ".nbt"))
        records = {tuple(map(int, b["pos"])): b for b in tile["blocks"]}
        names_by_state = [str(p["Name"]).split(":")[-1] for p in tile["palette"]]
        # Select outdoor ground already represented by this section; exclude roofs,
        # water, farms and furnishings. Never carve a clearing out of a building.
        ground = {}
        allowed = {
            "grass_block",
            "podzol",
            "dirt",
            "coarse_dirt",
            "moss_block",
            "packed_mud",
            "gravel",
            "andesite",
            "sand",
            "sandstone",
            "smooth_sandstone",
            "stone",
            "basalt",
            "soul_soil",
            "prismarine",
            "dirt_path",
            "tuff",
            "mud",
            "snow_block",
            "rooted_dirt",
            "calcite",
            "blackstone",
            "terracotta",
        }
        for (x, y, z), b in records.items():
            n = names_by_state[int(b["state"])]
            if n != "air" and y >= ground.get((x, z), (-1, ""))[0]:
                ground[x, z] = (y, n)
        for x in range(1, sec["width"] - 5):
            for z in range(1, sec["depth"] - 5):
                floor = [ground.get((x + dx, z + dz), (-99, "")) for dz in range(5) for dx in range(5)]
                ys = [y for y, n in floor]
                if min(ys) < 4 or max(ys) - min(ys) > 1 or not all(n in allowed for y, n in floor):
                    continue
                top = max(ys)

                def put(dx, y, dz, name, nb=None):
                    pos = (x + dx, y, z + dz)
                    b = records.get(pos)
                    if b is None:
                        b = Compound(pos=List[Int](pos))
                        records[pos] = b
                        tile["blocks"].append(b)
                    full = name if ":" in name else "minecraft:" + name
                    for k, p in enumerate(tile["palette"]):
                        if str(p["Name"]) == full and "Properties" not in p:
                            break
                    else:
                        k = len(tile["palette"])
                        tile["palette"].append(Compound(Name=String(full)))
                    b["state"] = Int(k)
                    b.pop("nbt", None)
                    if nb is not None:
                        b["nbt"] = nb

                for dz, row in enumerate(rows):
                    for dx, cell in enumerate(row):
                        h = int(cell)
                        put(dx, top, dz, foot if h else "gravel")
                        for dy in range(1, h + 1):
                            put(dx, top + dy, dz, cap if dy == h else shaft)
                put(2, top + 1, 2, "runeterra:trail_station")
                messages = List[String](
                    [
                        json.dumps({"text": v}, ensure_ascii=False)
                        for v in (name, "野外勘察点", str(index + 1) + "/3", "右键下方印台")
                    ]
                )
                face = Compound(messages=messages, color=String("black"), has_glowing_text=nbt.Byte(1))
                put(
                    2,
                    top + 2,
                    2,
                    "spruce_sign",
                    Compound(
                        id=String("minecraft:sign"), is_waxed=nbt.Byte(1), front_text=face, back_text=face
                    ),
                )
                # Preserve a walk-in aisle even where a motif had a tall center column.
                for dy in range(3, 5):
                    if int(rows[2][2]) >= dy:
                        put(2, top + dy, 2, "air")
                out = base / (filename + "_adventure.nbt")
                with out.open("wb") as raw, gzip.GzipFile(
                    filename="", fileobj=raw, mode="wb", mtime=0
                ) as stream:
                    tile.write(stream)
                sec["adventure"] = True
                reserved.add((sec["x"], sec["z"]))
                return dict(
                    tile=f"precincts/{site}/{filename}_adventure",
                    x=x + 2,
                    y=top + 1,
                    z=z + 2,
                    east=sec["x"] + x + 2,
                    south=sec["z"] + z + 2,
                    name=name,
                    clue=clue,
                )
    raise ValueError(f"No open survey plot near {site}/{name}")
