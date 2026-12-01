"""Measure connected pavement in the two packaged layouts (nbtlib, numpy, scipy).

The shape model walks between adjacent columns with at most one block of rise.
This is an authored floor measurement, independent of seed; vanilla collision and
lighting are separately exercised in Minecraft.
"""

import argparse
from io import BytesIO
import gzip
import json
import re
import struct
from zipfile import ZipFile

import nbtlib
import numpy as np
from scipy import ndimage

from approaches import DESIGNS, make, apron_rise
from estates import PLANS
from landscapes import TRAILS, module, stops
from landmarks import SITES, Site

BLOCKS = b"\x09\x00\x06blocks\x0a"
RECORD = re.compile(rb"\x09\x00\x03pos\x03\x00\x00\x00\x03(.{12})\x03\x00\x05state(.{4})", re.S)


def load_tile(archive, path, sec, grid, paving):
    raw = gzip.decompress(archive.read(path))
    offset = raw.index(BLOCKS)
    tag = nbtlib.File.parse(BytesIO(raw[:offset] + b"\x00"))
    count = struct.unpack_from(">I", raw, offset + len(BLOCKS))[0]
    entries = RECORD.findall(raw, offset + len(BLOCKS) + 4)
    assert count == len(entries), path
    xyz = np.frombuffer(b"".join(a for a, b in entries), dtype=">i4").reshape(-1, 3)
    index = np.frombuffer(b"".join(b for a, b in entries), dtype=">i4")
    flags = []
    for entry in tag["palette"]:
        name = str(entry["Name"]).split(":")[-1]
        if name in ("air", "cave_air") or name.endswith(("_sign", "_carpet")):
            flag = 0
        elif name in paving:
            flag = 2
        elif name in (
            "water",
            "lava",
            "magma_block",
            "cactus",
            "chain",
            "lantern",
            "soul_lantern",
        ) or name.endswith(("_leaves", "_fence", "_wall", "_pane")):
            flag = 3
        else:
            flag = 1
        flags.append(flag)
    grid[xyz[:, 0] + 136 + sec["x"], xyz[:, 1], xyz[:, 2] + 136 + sec["z"]] = np.asarray(
        flags, dtype=np.uint8
    )[index]


def measure(archive, route):
    hero, site = route["hero"], route["structure"]
    config = json.loads(archive.read(f"data/runeterra/worldgen/structure/{site}.json"))
    p = PLANS[hero]
    gate = stops(TRAILS[hero])["g"]
    grid = np.full((272, config["section_height"], 272), 3, dtype=np.uint8)
    paving = {
        p.path,
        p.roof + "_stairs",
        p.roof + "_slab",
        {
            "nami": "warped_slab",
            "yasuo": "bamboo_mosaic_slab",
            "ashe": "spruce_slab",
            "sona": "birch_slab",
            "zyra": "mud_brick_slab",
            "ornn": "polished_blackstone_brick_slab",
            "vi": "polished_tuff_slab",
            "leona": "cut_sandstone_slab",
            "ezreal": "cut_sandstone_slab",
            "diana": "polished_deepslate_slab",
            "thresh": "polished_deepslate_slab",
            "lux": "smooth_quartz_slab",
            "ahri": "polished_andesite_slab",
            "garen": "stone_brick_slab",
        }[hero],
    }
    for group, prefix in (("sections", ""), ("approach", "approach/"), ("main_hall", "halls/")):
        for sec in config.get(group, []):
            suffix = "_adventure" if sec.get("adventure") else ""
            load_tile(
                archive,
                f"data/runeterra/structure/precincts/{site}/{prefix}{sec['x']}_{sec['z']}{suffix}.nbt",
                sec,
                grid,
                paving,
            )
    stand = (grid[:, :-2, :] > 0) & (grid[:, :-2, :] < 3) & (grid[:, 1:-1, :] == 0) & (grid[:, 2:, :] == 0)
    edges = np.zeros((3, 3, 3), dtype=bool)
    edges[1, 1, 1] = True
    for x, z in ((0, 1), (2, 1), (1, 0), (1, 2)):
        edges[x, :, z] = True
    labels, _ = ndimage.label(stand, structure=edges)
    x, z = gate.point(0, -10)
    group = labels[x + 136, 7 + gate.rise, z + 136]
    assert group != 0, hero
    walk = labels == group
    if config.get("approach"):
        for room in DESIGNS[hero][2]:
            x, z = gate.point(room.x, room.z - 22)
            assert walk[x + 136, 7 + gate.rise + apron_rise(hero, room.z), z + 136], (hero, room.name)
    # Include explicitly modeled building, garden and forecourt surfaces even
    # when their material also occurs in the natural banks. The other counted
    # surfaces are the road materials above. Count each X/Z column once.
    built = grid[:, :-2, :] == 2
    _, _, _, _, _, stone, floor, w, d, build = next(row for row in SITES if row[1] == hero)
    core = Site(w, d, stone, floor, footing=2)
    meeting = build(core)
    for key, node in stops(TRAILS[hero]).items():
        model, (cx, cz), _, _ = module(key, hero, core, meeting)
        for (u, y, v), (name, _, _) in model.blocks.items():
            if name != "air" and y >= 1:
                x, z = node.point(u - cx, v - cz)
                built[x + 136, y + 6 + node.rise, z + 136] = True
    if config.get("approach"):
        for (u, y, v), (name, _, _) in make(hero).blocks.items():
            if name != "air" and y >= 0:
                x, z = gate.point(u, v - 22)
                built[x + 136, y + 6 + gate.rise, z + 136] = True
    for stop in route["stops"]:
        for station in (stop, stop.get("field")):
            if station is None:
                continue
            x, z, y = station["east"] + 136, station["south"] + 136, station["y"] - 1
            assert any(walk[x + u, y, z + v] for u, v in ((1, 0), (-1, 0), (0, 1), (0, -1))), (
                hero,
                station["name"],
            )
    xs, zs = np.where(np.any(walk & built, axis=1))
    return [int(xs.min() - 136), int(xs.max() - 136), int(zs.min() - 136), int(zs.max() - 136), int(len(xs))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("jars", nargs="+")
    for file in parser.parse_args().jars:
        with ZipFile(file) as archive:
            for route in json.loads(archive.read("assets/runeterra/adventures.json")):
                print(file, route["hero"], *measure(archive, route), flush=True)
