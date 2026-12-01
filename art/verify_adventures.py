"""Validate packaged expedition data and every rotated interaction point (requires nbtlib 2)."""

import argparse
from collections import Counter
from io import BytesIO
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

import nbtlib


def verify(jar):
    with ZipFile(jar) as archive:
        assert archive.testzip() is None
        data = "data/runeterra/"

        def read(path):
            return json.loads(archive.read(data + path + ".json"))

        routes = json.loads(archive.read("assets/runeterra/adventures.json"))
        ids = read("tags/worldgen/structure/mentor_homes")["values"]
        assert len(routes) == len(set(ids)) == 14
        assert ["runeterra:" + r["structure"] for r in routes] == ids
        assert [s["structure"] for s in read("worldgen/structure_set/mentor_homes")["structures"]] == ids
        assert sorted(Counter(r["pair"] for r in routes).values()) == [2] * 7
        for route in routes:
            config = read("worldgen/structure/" + route["structure"])
            sections = config["sections"]
            enabled = {f"{s['x']}_{s['z']}" for s in sections if s.get("adventure")}
            points = [
                p for stop in route["stops"] for p in ([stop, stop["field"]] if "field" in stop else [stop])
            ]
            assert len(route["stops"]) == 4 and len(points) == len(enabled) == 7
            assert len({p["name"] for p in points}) == 7
            assert route["stops"][-1]["action"] == "compass"
            used = set()
            for p in points:
                tile = p["tile"]
                basename = tile.split("/")[-1].removesuffix("_adventure")
                assert basename in enabled
                used.add(basename)
                for path in (tile, tile.removesuffix("_adventure")):
                    assert data + "structure/" + path + ".nbt" in archive.namelist()
                nbt = nbtlib.File.parse(
                    BytesIO(gzip.decompress(archive.read(data + "structure/" + tile + ".nbt")))
                )
                positions = {tuple(map(int, b["pos"])): b for b in nbt["blocks"]}
                pos = (p["x"], p["y"], p["z"])
                assert nbt["palette"][int(positions[pos]["state"])]["Name"] == "runeterra:trail_station"
                sign = positions[pos[0], pos[1] + 1, pos[2]]["nbt"]
                assert p["name"] in str(sign["front_text"]) and sign["is_waxed"]

                def block(x, y, z):
                    record = positions.get((x, y, z))
                    return str(nbt["palette"][int(record["state"])]["Name"]) if record is not None else ""

                # Every seal has a standable face; packets alone would not prove that
                # a survival player can actually reach a face underneath the sign.
                x, y, z = pos
                assert any(
                    block(x + dx, y, z + dz) == block(x + dx, y + 1, z + dz) == "minecraft:air"
                    and block(x + dx, y - 1, z + dz) not in ("", "minecraft:air", "minecraft:water")
                    for dx, dz in ((0, 1), (0, -1), (1, 0), (-1, 0))
                ), p["name"]
                left, top = map(int, basename.split("_"))
                assert (p["east"], p["south"]) == (left + pos[0], top + pos[2])
                x, z = p["east"], p["south"]
                # Half-block rotation pivot used by MentorEstate. Minecraft references starts within eight chunks.
                for u, v in [(8 + x, 8 + z), (7 - z, 8 + x), (7 - x, 7 - z), (8 + z, 7 - x)]:
                    assert abs(u // 16) <= 8 and abs(v // 16) <= 8
            assert used == enabled
            print(route["hero"], len(points), "stations;", *route["footprint"])
    print("14 estates, 42 survey sites, 56 trial stations, 392 rotated coordinates, 7 paired seals verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("jar", type=Path)
    verify(parser.parse_args().jar)
