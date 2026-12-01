"""Build versioned expedition tiles from the shipped precincts. Old starts retain the originals."""

import gzip
import json
import field_stations
from pathlib import Path

import nbtlib as nbt
from nbtlib import Compound, Int, List, String

import estates
from landscapes import TRAILS, stops
from monuments import HALLS

RES = Path(__file__).resolve().parents[1] / "src/main/resources"
DATA = RES / "data/runeterra"
# Ordered visits to the western/eastern workshop, scenic district and principal hall.
# A material is shown, never consumed. Empty hands and observation are also actions.
ROUTES = {
    "ahri": (
        "eswh",
        "茶烟里的归途",
        "paper empty flower compass",
        "从茶亭取回写散的梦|在曲桥松手听水|用花香辨认卷中的家乡|让魂火指回故人",
    ),
    "lux": (
        "wseh",
        "消失的第七星",
        "paper up glass compass",
        "抄下星图缺口|仰望观测坡上方的星轨|以玻璃重合两束光|在天球仪上归正北辰",
    ),
    "ashe": (
        "wesh",
        "雪线上的失踪者",
        "stick leather up compass",
        "量出断箭的长度|凭皮革辨认行囊|登上林线辨认烽烟|将安全猎径带回议事厅",
    ),
    "garen": (
        "ewsh",
        "双堡换防令",
        "iron_ingot paper empty compass",
        "查验军械的炉印|登记缺岗的卫兵|在隘门交接暗号|向主堡呈交巡防路线",
    ),
    "yasuo": (
        "sewh",
        "无声的风谱",
        "up empty stick compass",
        "抬头寻竹梢的风向|放下兵刃听雨|以木代剑重演风势|把三阵风引入演武堂",
    ),
    "leona": (
        "sewh",
        "无影之日",
        "torch down iron_ingot compass",
        "点出残影的位置|俯看日晷的刻度|以铁面校验反光|为大祭坛恢复晨线",
    ),
    "diana": (
        "ewsh",
        "两弯残月",
        "down paper empty compass",
        "俯视回廊池下的月痕|誊录失落的月相|在幽潭让倒影合拢|在镜庭重绘弦月",
    ),
    "nami": (
        "wseh",
        "逆潮航道",
        "oak_boat up kelp compass",
        "取样渔舟的吃水线|抬头辨认灯岬信号|用海带判断暗流|把回航路线留在潮门",
    ),
    "sona": (
        "eswh",
        "失落的休止符",
        "empty feather stick compass",
        "静听茶庭的起拍|以羽毛测露天回声|用短杖为乐手起拍|在音乐厅补上终止和弦",
    ),
    "vi": (
        "ewsh",
        "停摆的货运线",
        "iron_ingot down redstone compass",
        "试配拳套的铆钉|俯查吊索落点|接通货栈信号|在装配厂交验整线",
    ),
    "ornn": (
        "wseh",
        "山炉的三次回火",
        "iron_ingot coal water_bucket compass",
        "选出无裂纹的铁坯|调好回火的炭温|带清水校对淬槽|把火候刻在山心熔炉",
    ),
    "zyra": (
        "wesh",
        "会迁徙的花园",
        "wheat_seeds glass down compass",
        "辨识沉睡的种子|用玻璃观察幼芽|俯看花丘的根脉|将四季种谱送进温室",
    ),
    "thresh": (
        "sewh",
        "最后一盏归灯",
        "lantern paper empty compass",
        "在渡口举灯唤醒沉钟|翻查档案中无名的一页|在回廊松开无形锁链|到钟楼记下归人的姓名",
    ),
    "ezreal": (
        "eswh",
        "门后没有宝藏",
        "paper up brush compass",
        "校对旧营的坐标|抬头辨识断柱的朝向|刷去探方石刻的浮沙|在古门读出遗迹的来历",
    ),
}
PAIRS = [
    ("ahri", "lux", "记忆之光"),
    ("ashe", "garen", "守望盟誓"),
    ("yasuo", "sona", "风中余音"),
    ("leona", "diana", "日月同辉"),
    ("nami", "vi", "潮港复航"),
    ("ornn", "zyra", "炉火新生"),
    ("thresh", "ezreal", "遗迹归魂"),
]


ENDINGS = {
    "记忆之光": "狐祠送来的梦图，与天球仪缺失的星位重合。迷路的旅人重新看见了北辰。",
    "守望盟誓": "林线的三盏烽灯照亮了双堡侧门。猎手与卫兵换下同一本值夜簿。",
    "风中余音": "风穿竹筒，恰好填上乐谱里的休止。道场和剧场第一次隔谷合奏。",
    "日月同辉": "把日晷和月镜的读数相叠，祭司在同一座山上标出了晨昏两条路。",
    "潮港复航": "领航员递来潮表，吊装场松开最后一道制动。满载补给的船队赶上了涨潮。",
    "炉火新生": "炭灰养活了花丘的新根，幼苗固定了山炉的坡地。两份四季工历合成一册。",
    "遗迹归魂": "石门背面的刻痕补齐了守夜人的名册。最后一声钟响，渡船终于离岸。",
}


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def build(site, hero, config):
    plan = estates.PLANS[hero]
    nodes = stops(TRAILS[hero])
    route, title, actions, beats = ROUTES[hero]
    labels = dict(zip("weh", plan.names), s=TRAILS[hero].scene)
    sections = config["sections"]
    result = []
    for i, (key, action, beat) in enumerate(zip(route, actions.split(), beats.split("|"), strict=True)):
        node = nodes[key]
        front = {"w": -16, "e": -16, "s": -17, "h": HALLS[hero].front - HALLS[hero].floor - 4}[key]
        x, z = node.point(-4, front - 1)
        sec = next(
            s for s in sections if s["x"] <= x < s["x"] + s["width"] and s["z"] <= z < s["z"] + s["depth"]
        )
        filename = f"{sec['x']}_{sec['z']}"
        base = DATA / "structure" / "precincts" / site
        tag = nbt.load(base / (filename + ".nbt"))
        bx, bz = x - sec["x"], z - sec["z"]
        records = {tuple(map(int, b["pos"])): b for b in tag["blocks"]}
        sign = next(
            b
            for (u, y, v), b in records.items()
            if (u, v) == (bx, bz)
            and "nbt" in b
            and "front_text" in b["nbt"]
            and labels[key] in str(b["nbt"]["front_text"])
        )
        y = int(sign["pos"][1])
        sign_state = sign["state"]

        def palette(name):
            name = name if ":" in name else "minecraft:" + name
            for n, p in enumerate(tag["palette"]):
                if str(p["Name"]) == name and "Properties" not in p:
                    return Int(n)
            tag["palette"].append(Compound(Name=String(name)))
            return Int(len(tag["palette"]) - 1)

        def setblock(u, h, v, name):
            b = records.get((u, h, v))
            if b is None:
                b = Compound(pos=List[Int]([u, h, v]))
                tag["blocks"].append(b)
                records[u, h, v] = b
            b["state"] = palette(name)
            b.pop("nbt", None)

        # Each station has a lit stone reading desk and a raised, waxed destination sign.
        plaque = sign["nbt"]
        text = [labels[key], title, "传承驿印 " + str(i + 1) + "/4", "右键下方印台"]
        for face in ("front_text", "back_text"):
            plaque[face]["messages"] = List[String](
                [json.dumps({"text": s}, ensure_ascii=False) for s in text]
            )
        plaque["is_waxed"] = nbt.Byte(1)
        setblock(bx, y - 1, bz, plan.light)
        setblock(bx, y, bz, "runeterra:trail_station")
        setblock(bx, y + 1, bz, "air")
        records[bx, y + 1, bz].update({"state": sign_state, "nbt": plaque})
        blocks_added = field_stations.install(
            hero, i, sec["width"], sec["depth"], (bx, y, bz), records, tag["palette"], setblock
        )
        out = base / (filename + "_adventure.nbt")
        with out.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as stream:
            tag.write(stream)
        sec["adventure"] = True
        result.append(
            dict(
                tile=f"precincts/{site}/{filename}_adventure",
                x=bx,
                y=y,
                z=bz,
                east=x,
                south=z,
                installation_columns=blocks_added,
                name=labels[key],
                action=action,
                story=beat,
            )
        )
    xs = [s["x"] for s in sections]
    zs = [s["z"] for s in sections]
    footprint = [
        max(s["x"] + s["width"] for s in sections) - min(xs),
        max(s["z"] + s["depth"] for s in sections) - min(zs),
    ]
    reserved = {
        (s["x"], s["z"])
        for s in sections
        if any(t["tile"].endswith(f"/{s['x']}_{s['z']}_adventure") for t in result)
    }
    for index, stop in enumerate(result[:3]):
        stop["field"] = field_stations.build_outpost(DATA, site, hero, index, stop, sections, reserved)
    pair = next(name for a, b, name in PAIRS if hero in (a, b))
    return dict(
        hero=hero,
        structure=site,
        title=title,
        pair=pair,
        ending=ENDINGS[pair],
        footprint=footprint,
        stops=result,
    )


def generate():
    routes = []
    for row in json.loads((DATA / "worldgen/structure_set/mentor_homes.json").read_text())["structures"]:
        site = row["structure"].split(":")[1]
        hero = site.split("_")[0]
        path = DATA / f"worldgen/structure/{site}.json"
        raw = path.read_bytes()
        config = json.loads(raw)
        for section in config["sections"]:
            section.pop("adventure", None)
        routes.append(build(site, hero, config))
        document = json.dumps(config, ensure_ascii=False, indent=2) + "\n"
        if b"\r\n" in raw:
            document = document.replace("\n", "\r\n")
        path.write_bytes(document.encode())
    save_json(RES / "assets/runeterra/adventures.json", routes)


if __name__ == "__main__":
    generate()
