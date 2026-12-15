"""Stamp walkable estate roads and flat landings in local block coordinates."""


def lay_deck(route, deck, edge, support, lamp):
    blocks, floors = {}, {}

    def put(x, y, z, name):
        blocks[x, y, z] = (name, (), None)

    def span(points, width, middle):
        for a, b in zip(points, points[1:]):
            x, y, z = a
            ex, ey, ez = b
            run = abs(ex-x) + abs(ez-z)
            assert run and (ex == x or ez == z)
            dx, dz = (ex-x)//run, (ez-z)//run
            rising = ey != y
            assert not rising or abs(ey-y) <= run-2*width
            for i in range(-width, run+width+1):
                rise = max(0, min(i-width, run-2*width)) if rising else 0
                h = round(y + (ey-y)*rise/(run-2*width)) if rising else y
                for k in range(-width, width+1):
                    floors[x+i*dx-k*dz, z+i*dz+k*dx] = (h, edge if abs(k)==width else middle)

    span(route['cut'], 1, edge)
    span(route['main'], 2, deck)
    for (x, z), (y, material) in floors.items():
        put(x, y-2, z, support)
        put(x, y-1, z, lamp if (x+3*z)%23==0 else material)
        for h in range(y, y+5):
            put(x, h, z, 'air')
        if x%5 == 0 and z%4 == 0:
            for h in range(max(1, y-16), y-2):
                put(x, h, z, support)

    return blocks, floors
