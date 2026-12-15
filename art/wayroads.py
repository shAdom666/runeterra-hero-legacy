"""Build the new-start road layers. Nodes use feet height in estate coordinates."""
import json
from collections import defaultdict
from landmarks import RES, DATA, write_section

ROADS = json.loads((RES/'assets/runeterra/routes/wayroads.json').read_text())


def build(hero, route):
    blocks, floors = {}, {}
    deck, seam, frame, light = {
        'ashe': ('spruce_planks','stripped_spruce_wood','spruce_log','shroomlight'),
        'vi': ('polished_andesite','weathered_cut_copper','polished_deepslate','ochre_froglight'),
        'leona': ('smooth_sandstone','cut_sandstone','chiseled_sandstone','pearlescent_froglight')
    }[hero]

    def put(x,y,z,name):
        blocks[x,y,z]=(name,(),None)

    def span(points,width,material):
        for (x,y,z),(ex,ey,ez) in zip(points,points[1:]):
            length=abs(ex-x)+abs(ez-z)
            assert length and (ex==x or ez==z) and abs(ey-y)<=length
            dx=(ex-x)//length; dz=(ez-z)//length
            for i in range(length+1):
                t=i/length
                if hero=='vi' and length>2*width:
                    # Reserve level treads at both ends: the perpendicular deck occupies
                    # the full corner width and must not cut the last riser away.
                    run=length-2*width
                    assert abs(ey-y)<=run
                    t=max(0,min(run,i-width))/run
                h=round(y+(ey-y)*t)
                for k in range(-width,width+1):
                    for j in range(-width,width+1):
                        # Extend the landing at each turn, without flattening the slope.
                        if i not in (0,length) and j:continue
                        xx=x+dx*(i+j)-dz*k;zz=z+dz*(i+j)+dx*k
                        floors[xx,zz]=(h,material if abs(k)<width else seam)
    span(route['cut'],1,seam)
    span(route['main'],2,deck)
    for (x,z),(y,material) in floors.items():
        put(x,y-1,z,material)
        put(x,y-2,z,frame)
        for h in range(y,y+5):put(x,h,z,'air')
        if x%6==0 and z%3==0:
            for h in range(1,y-2):put(x,h,z,frame)

    if hero=='vi':
        # In steep terrain this deck becomes an adit. Recess the lights in its floor,
        # and hold loose hillside blocks above head height without clearing the hill.
        for (x,z),(y,material) in floors.items():
            if (x+z)%9==0:put(x,y-1,z,light)
            if (x+z)%9==4:put(x,y+4,z,'cut_copper')

    def pillar(x,y,z,h):
        for k in range(max(0,y-6),y+h):put(x,k,z,frame)
        put(x,y+h,z,light)

    for i,(x,y,z) in enumerate(route['main'][:-1]):
        # Keep all posts outside the walking surface, including corners/shortcuts.
        nx,_,nz=route['main'][i+1];sx=(nz>z)-(nz<z);sz=(x>nx)-(x<nx)
        for side in (-1,1):
            px=x+4*side*sx;pz=z+4*side*sz
            if (px,pz) in floors:continue
            height=({ 'ashe':7,'vi':9,'leona':12 }[hero] if i==0 else 4)
            pillar(px,y,pz,height)
            if hero=='ashe':
                for n in range(1,4):
                    put(px+side*sx*n,y+height-n,pz+side*sz*n,'spruce_wood')
            elif hero=='vi' and i in (0,2):
                for k in range(-4,5):put(x+k*sx,y+height+1,z+k*sz,'cut_copper')
            elif hero=='leona':
                for h in (height-2,height+1):put(px,y+h,pz,'gold_block' if h==height-2 else 'cut_sandstone')
    # A low marker at each shortcut mouth, visible without reading a sign.
    for x,y,z in (route['cut'][0],route['cut'][-1]):
        put(x,y-1,z,light)
    save_tiles(route, blocks)


def save_tiles(route, blocks):
    chunks=defaultdict(list)
    for (x,y,z),state in blocks.items():
        tx=(x+8)//16*16-8;tz=(z+8)//16*16-8
        chunks[tx,tz].append(((x-tx,y,z-tz),state))
    estate=route['estate']; path=DATA/'worldgen/structure'/f'{estate}.json'
    cfg=json.loads(path.read_text());sections=[s for s in cfg['main_hall'] if not s.get('wayroad')]
    for (x,z),rows in sorted(chunks.items()):
        write_section(DATA/'structure/precincts'/estate/'wayroads'/f'{x}_{z}.nbt',
                      [16,cfg['section_height'],16],rows,[])
        sections.append(dict(x=x,z=z,width=16,depth=16,wayroad=True))
    cfg['main_hall']=sections
    with path.open('w',newline='\r\n' if b'\r\n' in path.read_bytes() else '\n') as f:
        f.write(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
    print(estate,len(chunks),len(blocks))

if __name__=='__main__':
    from crownstage import build_keep, build_pavilion
    from watersheds import build_outer
    from moonstep import build_court as build_moonstep
    from windseed import build_court as build_windseed
    from starmoon import build_court
    for hero,route in ROADS.items():
        if hero == 'garen':
            save_tiles(route, build_keep(route))
        elif hero == 'sona':
            save_tiles(route, build_pavilion(route))
        elif hero in ('ahri', 'ezreal'):
            save_tiles(route, build_moonstep(hero, route))
        elif hero in ('yasuo', 'zyra'):
            save_tiles(route, build_windseed(hero, route))
        elif hero in ('lux', 'diana'):
            save_tiles(route, build_court(hero, route))
        elif hero in ('nami', 'ornn', 'thresh'):
            save_tiles(route, build_outer(hero, route))
        else:
            build(hero, route)
