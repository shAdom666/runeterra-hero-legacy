"""Original extensions to the 1.5 buildings. Coordinates use outward, up, south."""
import json
import math
from collections import defaultdict
from dataclasses import dataclass

from estates import PLANS
from landmarks import DATA, SITES, Site, write_section
from landscapes import HEIGHT, TRAILS, facing, stops
from megastructures import timber_hall, battered, drum, lantern
import monuments as m


@dataclass(frozen=True)
class Walk:
    name: str
    side: int
    # The first point branches from the old lower hall. The last is on its old upper walk.
    path: tuple


WALKS = {
    "ahri": Walk("回梦三门与染绢院", 1, ((39,4,-18),(66,10,-18),(66,12,-8),(83,12,-8),(83,23,16),(60,27,16),(60,27,-14),(42,27,-14))),
    "lux": Walk("折光实验廊与露天星盘", -1, ((38,4,-19),(58,10,-19),(58,18,4),(82,22,4),(82,33,-22),(62,43,-22),(62,48,-12),(27,48,-12),(27,48,-20))),
    "ashe": Walk("裂冰猎营与雪橇船坞", 1, ((40,4,-19),(73,9,-19),(93,9,-19),(93,16,5),(71,23,5),(71,24,-16),(42,24,-16))),
    "garen": Walk("三折军关与巡墙议院", 1, ((40,5,-20),(64,11,-20),(64,16,-34),(88,16,-34),(88,25,-6),(75,28,-6),(75,35,28),(44,35,28))),
    "yasuo": Walk("断桥风峡与听风渡", 1, ((40,4,-17),(72,10,-17),(72,12,-33),(91,19,-33),(91,25,1),(64,29,1),(64,29,-16),(46,29,-16))),
    "leona": Walk("日出仪仗道与三光祭坛", -1, ((39,5,-20),(70,12,-20),(70,15,-6),(91,21,-6),(91,31,20),(65,40,20),(65,42,-21),(30,42,-21))),
    "diana": Walk("月蚀镜室与弯月暗廊", -1, ((39,4,-18),(66,9,-18),(84,9,-18),(84,15,1),(69,20,1),(69,23,15),(42,23,15))),
    "nami": Walk("落潮船闸与潜潮窗", -1, ((40,3,-21),(60,9,-21),(60,9,-8),(78,-1,-8),(94,-1,-8),(94,12,15),(69,23,15),(69,34,36),(50,40,36),(50,40,24),(40,40,24))),
    "sona": Walk("回声排演场与悬席", 1, ((39,3,-20),(65,10,-20),(65,10,-5),(86,10,-5),(86,17,19),(68,23,19),(68,23,-16),(39,23,-16))),
    "vi": Walk("双机泵厅与行车架", -1, ((40,4,-19),(67,10,-19),(86,10,-19),(86,17,2),(72,20,2),(72,30,19),(53,30,19),(53,30,14),(43,30,14))),
    "ornn": Walk("黑岩咽道与锻锤峡", -1, ((39,5,-20),(61,10,-20),(61,10,-9),(89,10,-9),(89,24,14),(66,33,14),(66,38,24),(45,38,24))),
    "zyra": Walk("食虫叶房与授粉栈桥", 1, ((40,4,-18),(59,10,-18),(59,13,-5),(82,13,-5),(82,22,17),(61,29,17),(61,32,29),(44,32,29),(44,32,21))),
    "thresh": Walk("沉钟渡监与链桥", 1, ((39,4,-19),(60,8,-19),(60,2,-4),(82,2,-4),(82,13,17),(96,19,17),(96,31,-9),(70,41,-9),(70,49,13),(53,53,13),(53,53,29),(24,53,29))),
    "ezreal": Walk("剖岩遗库与翻层甬道", -1, ((40,3,-20),(40,3,-18),(61,9,-18),(61,3,-4),(84,3,-4),(84,13,16),(69,18,16),(69,26,32),(49,33,32),(49,33,23),(40,33,23))),
}


def ellipse(x,z,a,b):
    return {(u,v) for u in range(x-a,x+a+1) for v in range(z-b,z+b+1)
            if ((u-x)/a)**2+((v-z)/b)**2 <= 1}


def rect(x1,z1,x2,z2):
    return {(u,v) for u in range(x1,x2+1) for v in range(z1,z2+1)}


def bay(s,p,shape,floor,ceiling,roof,post,skin,glazing=None):
    """An occupied floor. Edge piers bear the roof; only human clearance is excavated."""
    for x,z in sorted(shape):
        top=ceiling(x,z)
        edge=any((x+dx,z+dz) not in shape for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)))
        s.block(x,floor,z,p.light if x%9==0 and z%7==0 else p.path)
        s.fill(x,floor+1,z,x,floor+3,z,'air')
        s.block(x,top,z,roof)
        if not edge:continue
        if (x+z)%7==0:
            s.fill(x,floor-1,z,x,top,z,post)
            if floor>3:s.fill(x,1,z,x,floor-2,z,post)
        else:
            s.block(x,top-1,z,skin)
            if glazing and (x+z)%7!=3:s.fill(x,floor+2,z,x,top-2,z,glazing)


def bench(s,x,y,z,work,material):
    s.fill(x-2,y,z,x+2,y,z,material)
    s.block(x,y+1,z,work)


def crown_gate(s,x,z,y,w,h,stone,trim):
    for dz in (-w,w):
        s.fill(x-1,y,z+dz,x+1,y+h,z+dz+1,stone)
    s.fill(x-1,y+h-1,z-w-2,x+1,y+h,z+w+2,trim)


def ahri(s,p):
    bay(s,p,rect(62,-18,94,17)-rect(78,-3,94,6),12,
        lambda x,z:27+max(0,8-abs(z+9)), 'dark_prismarine','stripped_mangrove_log','cherry_planks')
    for x,z,y,w,h in [(48,-18,6,5,10),(67,-10,12,7,15),(85,7,18,8,17)]:
        crown_gate(s,x,z,y,w,h,'stripped_mangrove_log','cherry_planks')
        m.stepped_roof(s,x,z,5,w+3,y+h+1,4,'dark_prismarine','stripped_mangrove_log')
        for zz in (z-w+2,z+w-2):lantern(s,x,y+h-4,zz,p.light)
    for x in (73,79,85,91):
        bench(s,x,13,12,'loom','cherry_planks')
        s.fill(x,19,12,x,22,12,'pink_wool')
    m.hoop(s,(83,37,13),8,((0,0,1),(0,1,0)),'smooth_quartz')


def lux(s,p):
    shape=ellipse(76,2,21,16)-ellipse(76,2,11,6)
    bay(s,p,shape|rect(56,-3,94,6),22,lambda x,z:38+round(9*max(0,1-abs(x-76)/20)),
        'glass','quartz_pillar','waxed_cut_copper','light_blue_stained_glass')
    for x,z,y,r in [(58,-18,25,8),(79,3,39,12),(88,-17,52,13)]:
        m.hoop(s,(x,y,z),r,((0,0,1),(0,1,0)),'waxed_cut_copper')
        s.block(x,y,z,'sea_lantern')
    for k in range(12):
        phi=k*math.tau/12;x=65+round(12*math.cos(phi));z=-20+round(12*math.sin(phi))
        s.fill(x,42,z,x,44,z,'quartz_pillar')
    for x,z in ellipse(65,-20,13,13):s.block(x,42,z,'smooth_quartz')
    bench(s,64,43,-24,'cartography_table','blue_terracotta')


def ashe(s,p):
    timber_hall(s,79,-14,20,14,9,26,'spruce_planks','stripped_spruce_log','dark_oak',p.light)
    shape=rect(57,-24,98,0)-rect(57,-24,63,-17)
    bay(s,p,shape,9,lambda x,z:25+max(0,11-abs(z+13)), 'spruce_planks','spruce_log','packed_ice')
    for x in (66,78,90):
        for z in (-25,1):m.line(s,(x,9,z),(x+5,32,z+(-4 if z<0 else 4)),'bone_block',1)
        for z in (-17,-14):s.fill(x-3,10,z,x+3,10,z,'dark_oak_slab')
        bench(s,x,10,-23,'fletching_table','spruce_planks')
    for x,z in ellipse(82,7,16,6):s.block(x,16,z,'spruce_planks')


def garen(s,p):
    # Hold the headroom of the old gate stair where the natural hill meets it.
    d=m.HALLS["garen"]
    for z in range(d.front-d.floor-3,d.front+7):
        y=min(d.floor,max(1,z-d.front+d.floor+1))
        for x in range(-3,4):
            if d.front-d.floor+1<=z<d.front:
                s.block(x,y,z,p.roof+"_stairs",facing="south")
            else:
                s.block(x,y,z,p.path)
            s.fill(x,y+1,z,x,y+4,z,"air")
    shape=rect(58,-38,92,-26)|rect(80,-35,96,1)|rect(68,-10,93,2)
    bay(s,p,shape,16,lambda x,z:30,'stone_bricks','polished_andesite','chiseled_stone_bricks')
    for x,z,h in [(64,-32,30),(90,-30,41),(86,-3,48)]:
        battered(s,x,z,8,7,10,h,'stone_bricks','polished_diorite',p.light)
        s.fill(x,h,z,x,h+9,z,'dark_oak_fence');s.fill(x+1,h+6,z,x+4,h+9,z,'blue_wool')
    for z in range(-26,27):
        s.fill(73,33,z,78,33,z,'stone_bricks')
        if z%3==0:s.block(78,35,z,'stone_bricks')
    for x in (60,68,76):bench(s,x,17,-35,'smithing_table','polished_andesite')


def yasuo(s,p):
    for x,z,y,w in [(69,-29,12,12),(90,-26,20,13),(86,6,25,11)]:
        timber_hall(s,x,z,w,8,y,y+12,'bamboo_planks','stripped_dark_oak_log','warped',p.light)
        for u,v in ellipse(x,z,w,8):s.block(u,y,v,'bamboo_mosaic')
        s.fill(x+w-2,y+1,z,x+w-2,y+20,z,'stripped_bamboo_block')
        for dx in range(6):s.block(x+w-1+dx,y+19-dx//2,z,'white_wool')
    for z in (-35,-30):
        for x in range(67,94):
            y=18+round(6*((x-80)/14)**2);s.block(x,y,z,'chain')
            if x%5==0:s.fill(x,13,z,x,y,z,'chain')
    for x in (73,79):bench(s,x,13,-28,'grindstone','bamboo_planks')


def leona(s,p):
    for x,z,w,base,top in [(59,-20,8,10,26),(73,-6,11,15,38),(88,16,14,27,50)]:
        crown_gate(s,x,z,base,w,top-base,'smooth_sandstone','chiseled_sandstone')
        for dz in range(-w,w+1):
            y=top+max(0,6-abs(dz)//2);s.fill(x-1,top,z+dz,x+1,y,z+dz,'cut_sandstone')
    shape=ellipse(84,10,18,20)-rect(68,0,77,14)
    bay(s,p,shape,21,lambda x,z:35+max(0,(x-70)//3),'smooth_sandstone','cut_sandstone','yellow_terracotta')
    m.hoop(s,(91,54,17),13,((0,0,1),(0,1,0)),'yellow_terracotta')
    for z in (0,10,20):bench(s,96,22,z,'daylight_detector','smooth_sandstone')


def diana(s,p):
    # The old moon-mirror landing can intersect the natural hillside at head height.
    s.fill(-1,5,-18,1,8,5,"air")
    crescent=ellipse(78,1,21,21)-ellipse(67,-4,18,15)
    bay(s,p,crescent|rect(66,-21,86,-15),9,lambda x,z:26+round(7*math.cos((z+1)/12)),
        'smooth_basalt','polished_blackstone','calcite','purple_stained_glass')
    for x,z,r,y in [(84,-14,8,25),(79,7,10,32),(68,17,7,37)]:
        m.hoop(s,(x,y,z),r,((0,0,1),(0,1,0)),'calcite')
        for u,v in ellipse(x,z,4,3):s.block(u,10,v,'blue_stained_glass')
    bench(s,87,10,6,'cartography_table','polished_blackstone')
    for u,v in ellipse(70,14,10,8):s.block(u,23,v,'polished_blackstone_bricks')


def nami(s,p):
    # Dry diving bell beneath the high-water marks. Each flanking lock is sealed
    # on its bottom and all four sides before adding a single layer of sources.
    shape=ellipse(83,-8,18,12)|rect(69,-11,97,-5)
    bay(s,p,shape,-1,lambda x,z:8+round(4*max(0,1-abs(x-83)/18)),
        'cyan_stained_glass','dark_prismarine','prismarine_bricks','light_blue_stained_glass')
    for z in (-17,2):
        s.fill(72,-2,z-2,88,-2,z+2,'prismarine_bricks')
        for x in range(72,89):
            for zz in range(z-2,z+3):
                edge=x in (72,88) or abs(zz-z)==2
                s.fill(x,-1,zz,x,5,zz,'light_blue_stained_glass' if edge else 'water')
    for x,z,y in [(68,-8,8),(84,-8,11),(94,11,16)]:
        m.arch(s,x,z,7,y, y+6,y+12,1,'prismarine_bricks','dark_prismarine')
    bench(s,84,0,-13,'barrel','dark_prismarine')


def sona(s,p):
    shell=ellipse(80,1,21,24)&{(x,z) for x in range(57,103) for z in range(-24,27) if x>=60+abs(z)//2}
    bay(s,p,shell,10,lambda x,z:27+round((x-61)/2.7),'cherry_planks','stripped_birch_log','waxed_cut_copper')
    for k in range(4):
        x=85+k*3
        for z in range(-15+k,17-k):s.fill(x,11,z,x+1,11+k,z,'birch_planks')
    for k in range(9):
        z=-17+k*4;h=31+round(14*math.cos(k*math.pi/8)**2)
        s.fill(94,13,z,95,h,z+1,'waxed_cut_copper');s.block(94,h+1,z,'lightning_rod')
    bench(s,78,11,12,'note_block','dark_oak_planks')


def vi(s,p):
    shape=rect(57,-25,96,14)-rect(57,-25,67,-18)
    bay(s,p,shape,10,lambda x,z:30+(x-55)%11,'bricks','polished_andesite','waxed_cut_copper','glass')
    for x in (71,88):
        m.hoop(s,(x,23,5),10,((1,0,0),(0,1,0)),'waxed_oxidized_copper')
        s.fill(x-1,14,4,x+1,18,6,'polished_andesite')
        m.line(s,(x,23,5),(x+6,29,5),'iron_block')
    s.fill(58,38,8,96,39,9,'waxed_cut_copper');s.fill(82,24,8,82,37,8,'chain')
    for x in (64,79,94):bench(s,x,11,-22,'smithing_table','polished_andesite')


def ornn(s,p):
    for x in range(45,73):
        top=16+(x%9)//4
        for z in (-23,-17):s.fill(x,5,z,x,top,z,'polished_basalt')
        s.fill(x,top,-23,x,top+2,-17,'blackstone')
    shape=rect(66,-15,97,19)-rect(77,-4,88,11)
    bay(s,p,shape,10,lambda x,z:33+int(8*max(0,1-abs(z-2)/17)),
        'blackstone','polished_basalt','polished_blackstone_bricks')
    for x in (74,91):
        s.fill(x,15,2,x+1,44,3,'chain')
        s.fill(x-3,16,-1,x+4,20,5,'polished_blackstone')
    for x,z in rect(78,-3,87,10):s.block(x,6,z,'magma_block')
    for x in (68,94):bench(s,x,11,13,'blast_furnace','polished_blackstone')


def zyra(s,p):
    for x,z,rx,rz,y,top in [(64,-6,12,15,13,25),(83,-5,16,11,13,33),(73,19,14,12,21,38)]:
        drum(s,x,z,rx,rz,y,top,'mossy_stone_bricks','stripped_jungle_log','lime_stained_glass',p.light,9)
        for u,v in ellipse(x,z,rx-1,rz-1):s.block(u,y,v,'moss_block' if (u+v)%7 else p.path)
        for dx in (-5,5):m.line(s,(x+dx,y+3,z+4),(x,top+10,z),'green_terracotta')
    for x in (72,78,84):bench(s,x,14,-11,'composter','jungle_planks')


def thresh(s,p):
    shape=rect(57,-12,91,8)|rect(77,5,99,21)
    bay(s,p,shape,2,lambda x,z:18+(x-57)//7,'deepslate_bricks','polished_blackstone','polished_basalt')
    for x,z,r,top in [(65,-8,7,26),(84,14,9,41),(95,-6,6,46)]:
        drum(s,x,z,r,r,4,top,'deepslate_tiles','polished_basalt','iron_bars',p.light)
        s.fill(x,top-10,z,x,top+4,z,'chain')
        s.fill(x-2,top-11,z-2,x+2,top-10,z+2,'waxed_weathered_copper')
    for x in range(60,94,4):
        y=45+round(6*((x-76)/17)**2);s.fill(x,y,13,x+3,y,13,'chain')
    for x in (70,79):bench(s,x,3,-9,'lectern','polished_blackstone')


def ezreal(s,p):
    shape=rect(61,-13,96,12)|rect(77,11,90,29)
    bay(s,p,shape,3,lambda x,z:20+((x-60)//9)*3,'cut_sandstone','red_sandstone','smooth_sandstone')
    for x in (64,78,92):
        for z in (-12,11):
            s.fill(x-2,4,z,x+2,24,z+1,'cut_sandstone')
            for k in range(4):s.fill(x-3+k,25+k,z-1,x+3-k,25+k,z+2,'chiseled_sandstone')
    for z in (1,13,24):bench(s,85,4,z,'cartography_table','smooth_sandstone')
    m.hoop(s,(86,33,16),9,((1,0,0),(0,1,0)),'red_sandstone')


BUILDERS={fn.__name__:fn for fn in (ahri,lux,ashe,garen,yasuo,leona,diana,nami,sona,vi,ornn,zyra,thresh,ezreal)}


def build(hero):
    walk=WALKS[hero];p=PLANS[hero]
    s=Site(225,225,p.wall,p.path,footing=8,prepare=False,centered=True)
    BUILDERS[hero](s,p)
    d=m.HALLS[hero]
    nodes=[(3,d.floor,d.front+6),*walk.path]
    treads=[]
    for (x,y,z),(xx,yy,zz) in zip(nodes,nodes[1:]):
        dx,dy,dz=xx-x,yy-y,zz-z
        assert (dx==0) != (dz==0) and abs(dy)<=abs(dx+dz),(hero,(x,y,z),(xx,yy,zz))
        length=abs(dx+dz);ux=dx//length;uz=dz//length
        for k in range(length+1):
            fy=y+round(dy*max(0,min(length-4,k-2))/max(1,length-4))
            treads.append((x+ux*k,fy,z+uz*k,ux,uz,k,length))
    # Place supports and handrails before clearing both intersecting ends.
    for x,y,z,ux,uz,k,length in treads:
        if x<46 or k<3 or k>length-3:continue
        for side in (-1,1):
            bx=x+side*uz*3;bz=z-side*ux*3
            s.block(bx,y,bz,p.trim);s.block(bx,y+1,bz,p.roof+'_slab')
            if k%8==0:
                s.fill(bx,max(0,y-10),bz,bx,y,bz,p.post);s.block(bx,y+1,bz,p.light)
    for i,(x,y,z,ux,uz,k,length) in enumerate(treads):
        prev=treads[max(0,i-1)][1];nxt=treads[min(i+1,len(treads)-1)][1]
        grad=1 if prev<y else -1 if nxt<y else 0
        for w in range(-2,3):
            bx=x+w*uz;bz=z-w*ux
            s.block(bx,y-1,bz,p.wall)
            if grad:
                face={(1,0):'east',(-1,0):'west',(0,1):'south',(0,-1):'north'}[ux*grad,uz*grad]
                s.block(bx,y,bz,p.roof+'_stairs',facing=face)
            else:s.block(bx,y,bz,p.light if k%8==0 and abs(w)==2 else p.path)
            s.fill(bx,y+1,bz,bx,y+4,bz,'air')
    for x,y,z,*_ in treads:
        assert s.blocks[x,y,z][0]!='air' and all(s.blocks[x,y+j,z][0]=='air' for j in (1,2)),(hero,x,y,z)
    return s


def generate(heroes=None):
    for site,hero,*_ in SITES:
        if hero not in WALKS or heroes and hero not in heroes:continue
        walk=WALKS[hero];node=stops(TRAILS[hero])['h'];layer=build(hero)
        tiles=defaultdict(list)
        for (u,y,z),(name,props,nbt) in layer.blocks.items():
            x=u*walk.side
            if walk.side<0:
                props=tuple((k,{'west':'east','east':'west'}.get(v,v) if k=='facing' else v) for k,v in props)
            wx,wz=node.point(x,z);wy=y+6+node.rise
            assert -136<=wx<=135 and -136<=wz<=135 and 0<=wy<HEIGHT,(hero,wx,wy,wz)
            tx=(wx+8)//16*16-8;tz=(wz+8)//16*16-8
            tiles[tx,tz].append(((wx-tx,wy,wz-tz),(name,facing(props,node.rotation),nbt)))
        cfg_file=DATA/f'worldgen/structure/{site}.json';cfg=json.loads(cfg_file.read_text())
        cfg['main_hall']=[t for t in cfg['main_hall'] if not t.get('gallery')]
        dest=DATA/f'structure/precincts/{site}/galleries'
        for (x,z),records in sorted(tiles.items()):
            write_section(dest/f'{x}_{z}.nbt',[16,HEIGHT,16],records,[])
            cfg['main_hall'].append(dict(x=x,z=z,width=16,depth=16,gallery=True))
        expected = {dest/f"{x}_{z}.nbt" for x,z in tiles}
        for obsolete in set(dest.glob("*.nbt")) - expected:
            obsolete.unlink()
        cfg_file.write_bytes((json.dumps(cfg,indent=2,ensure_ascii=False)+'\n').replace('\n','\r\n').encode())
        print(hero,len(tiles),len(layer.blocks),max(map(len,tiles.values())),flush=True)


if __name__=='__main__':
    import sys
    generate(set(sys.argv[1:]))
