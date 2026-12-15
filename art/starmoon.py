"""Route-linked optical and lunar exterior builds for 1.18."""
from math import atan2, pi
from road_deck import lay_deck


def build_court(hero, route):
    hero = hero.lower()
    deck, seam, frame, light = {
        "lux": ("smooth_quartz", "gold_block", "quartz_pillar", "sea_lantern"),
        "diana": ("deepslate_tiles", "amethyst_block",
                  "polished_blackstone_bricks", "pearlescent_froglight"),
    }[hero]
    original, floors = lay_deck(route, deck, seam, frame, light)
    lux = hero == "lux"
    xmax, zmax = (49, 135) if lux else (135, 28)
    blocks = {}

    def put(x, y, z, name):
        if not (-136 <= x <= xmax and -136 <= z <= zmax and 0 <= y <= 70):
            return
        cell = floors.get((x, z))
        if cell is None or not cell[0] - 2 <= y <= cell[0] + 4:
            blocks[x, y, z] = (name, (), None)

    def landmark(branch, x, z):
        points = getattr(route, branch, None) or route[branch]
        return min(points, key=lambda p: (p[0] - x)**2 + (p[2] - z)**2)

    def feet(x, z):
        key = (x, z)
        if key not in floors:
            key = min(floors, key=lambda p: (p[0] - x)**2 + (p[1] - z)**2)
        return floors[key][0]

    # Both eastbound spans enter from the north and leave to the south.
    branch, x0, x1, z0 = ("main", 32, 47, -86) if lux else ("cut", 51, 68, 6)
    left, _, axis = landmark(branch, x0, z0)
    right = landmark(branch, x1, z0)[0]
    mid, width = (left + right + 1) // 2, (5 if lux else 3)
    for x in range(left, right + 1):
        y, u = feet(x, axis), abs(x - mid)
        rib = x in (left, left + 3, right - 3, right) or (not lux and u == 2)
        for v in range(-width, width + 1):
            z, a = axis + v, abs(v)
            put(x, y - 2, z, frame)
            put(x, y - 1, z, seam if a == width - 1 else deck)
            top = y + 6 + ((width - a) // 2 if lux else width - a)
            roof = "light_blue_stained_glass" if lux else deck
            if rib or a == width:
                roof = frame
            if lux and (u + a <= 3 or u == a <= 3 or (u * a == 0 and u + a <= 5)):
                roof = light if u == a or u + a >= 4 else seam
            elif lux and abs(u - 6) + abs(a - 3) <= 1:
                roof = light
            elif not lux and a == 0:
                roof = light if rib else seam
            put(x, top, z, roof)
            if rib:
                put(x, top + 1, z, seam if a == 0 else frame)
            entry = v < 0 and (x - left <= 2 or (lux and u <= 2))
            if a < width or entry or (v > 0 and right - x <= 2):
                continue
            if lux and not rib:
                put(x, y, z, "light_blue_stained_glass")
            else:
                for yy in range(0 if rib else y, top):
                    mat = "tinted_glass" if not rib and 1 <= yy - y <= 3 else frame
                    put(x, yy, z, light if rib and yy == y + 3 else mat)

    if lux:
        # Step out of the gallery onto a lit lookout before the tower.
        level = feet(mid, axis)
        for x in range(mid - 2, mid + 3):
            for z in range(axis - width - 5, axis - width + 2):
                put(x, level - 2, z, frame)
                put(x, level - 1, z, light if x == mid else deck)
                for y in range(level, level + 4):
                    put(x, y, z, "air")
                if abs(x - mid) == 2:
                    put(x, level, z, "light_blue_stained_glass")
        # Eight spectral facets surround a luminous spine above the open atrium.
        floor, tz = feet(mid, axis), axis - width - 6
        hues = ("red", "orange", "yellow", "lime", "cyan", "blue", "purple", "magenta")
        for y in range(70):
            h = y - floor
            radius = min(6, 4 + abs(h - 17) // 6, (69 - y) // 2)
            if h < 0:
                radius = min(6, 3 + max(0, 3 - y, h + 5))
            for u in range(-7, 8):
                for v in range(-7, 8):
                    if 0 <= h < 6 and v >= 0 and abs(u) <= 2:
                        continue
                    a, b = sorted((abs(u), abs(v)))
                    d = b + a // 2
                    if d == 0:
                        mat = light
                    elif h == -1 and d <= 6:
                        mat = seam if d in (2, 6) else deck
                    elif h in (-2, 6, 17, 30) and d <= radius + 1:
                        mat = light if a == 0 else (seam if d >= radius else deck)
                    elif d != radius and not (a == 0 and b == radius + 1 and radius >= 3):
                        continue
                    elif h < 0 or a == 0 or b - a <= 1:
                        mat = frame
                    else:
                        mat = hues[int((atan2(v, u) * 4 / pi) % 8)] + "_stained_glass"
                    put(mid + u, y, tz + v, mat)
    else:
        # A pointed arch spans the main road and the shortcut approach.
        west = landmark("main", 42, -13)[0]
        gx, gz = (west + left) // 2, axis - 8
        sill = max(feet(west, gz), feet(left, gz))
        for u in range(-10, 11):
            a = abs(u)
            low = sill + 14 - a if a < 8 else 0
            high = sill + 16 - max(0, a - 2) // 2
            for v in range(-2, 3):
                for y in range(low, high + 1):
                    mat = seam if y in (low, high) else frame
                    if y == low and a in (0, 4):
                        mat = light
                    elif abs(v) == 2 and a == 9:
                        mat = light if (y - sill) % 6 == 2 else "polished_basalt"
                    put(gx + u, y, gz + v, mat)

        def crescent(u, v):
            return min(169 - u*u - v*v, (u - 6)**2 + (v - 3)**2 - 144)

        for u in range(-13, 14):
            for v in range(-13, 14):
                gap = crescent(u, v)
                for depth in range(-3, 4):
                    if 8 * depth**2 <= gap:
                        mat = "blue_ice" if abs(depth) == 3 else "calcite"
                        put(gx + u, sill + 27 + v, gz + depth, light if gap < 22 else mat)

        # The compressed lunar reflection lies beneath a walkable glass surface.
        east, _, end = landmark("main", 60, 23)
        y, tz, span = feet(east, end), min(end - 1, 22), east - gx
        for u in range(-span, span + 1):
            for v in range(-6, 7):
                x, z = gx + u, tz + v
                a, b = abs(u), abs(v)
                edge = max(a - span, b - 6, a + b - span - 3)
                if edge > 0:
                    continue
                bed, tile = frame, (deck if edge == 0 else seam)
                if edge <= -2:
                    tile = "blue_stained_glass"
                    bed = light if crescent(1.5 * u, 3 * v) >= 0 else "black_concrete"
                put(x, y - 2, z, bed)
                put(x, y - 1, z, tile)
                if edge == 0 and u < span - 2:
                    put(x, y, z, "light_blue_stained_glass")
                if b == 6 and u % 5 == 0:
                    for h in range(y + 1):
                        put(x, h, z, frame)
                    put(x, y + 1, z, light)

    # Keep the pre-existing doors completely outside the new placement layer.
    for (x, y, z), state in original.items():
        if (lux and x < 56) or (not lux and z < 38):
            blocks[x, y, z] = state
    return blocks
