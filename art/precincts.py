"""Street buildings and inhabited wings of the mentor residences."""
from dataclasses import dataclass
import math
import monuments as m


@dataclass(frozen=True)
class Quarter:
    hall: str
    street: str
    style: str
    station: str
    color: str


QUARTERS = {
    "ahri": Quarter("樱染织坊","灯笼花街","pagoda","loom","pink"),
    "lux": Quarter("折光制镜所","星盘书市","glass","cartography_table","light_blue"),
    "ashe": Quarter("霜羽箭坊","松木猎市","lodge","fletching_table","light_blue"),
    "garen": Quarter("先锋军械厅","骑士集结场","fort","smithing_table","blue"),
    "yasuo": Quarter("风铃工房","竹篱剑市","pagoda","grindstone","cyan"),
    "leona": Quarter("铸日礼器坊","金砂仪仗道","colonnade","smithing_table","yellow"),
    "diana": Quarter("月石刻坊","银月灯街","colonnade","stonecutter","purple"),
    "nami": Quarter("潮汐水师厅","珊瑚鱼市","harbour","barrel","cyan"),
    "sona": Quarter("制琴工坊","街头乐廊","lodge","jukebox","pink"),
    "vi": Quarter("蒸汽机修厂","铜轨货场","foundry","smithing_table","orange"),
    "ornn": Quarter("铸模工场","炉渣转运场","foundry","blast_furnace","red"),
    "zyra": Quarter("种子培育馆","蔷薇苗市","glass","composter","lime"),
    "thresh": Quarter("守灯人会所","摆渡灯市","fort","lectern","cyan"),
    "ezreal": Quarter("遗物修复厅","探险者集市","colonnade","cartography_table","orange"),
}


def roof(s,p,hero,x,z,rx,rz,y):
    q=QUARTERS[hero]
    if q.style=="pagoda":
        m.stepped_roof(s,x,z,rx,rz,y,5,p.roof,p.post)
        for sign in (-1,1):
            s.fill(x+sign*(rx-2),y-2,z-rz+2,x+sign*(rx-2),y,z-rz+2,"chain")
            s.block(x+sign*(rx-2),y-3,z-rz+2,"lantern",hanging="true")
    elif q.style=="glass":
        m.dome(s,x,z,rx,rz,y-2,y+1,9,q.color+"_stained_glass","oxidized_cut_copper")
    elif q.style=="lodge":
        s.gable(x-rx,z-rz,x+rx,z+rz,y,p.roof,p.wall)
        for end in (-1,1):
            m.line(s,(x-4,y+rx-4,z+end*rz),(x+2,y+rx+2,z+end*(rz+1)),p.post)
    elif q.style=="foundry":
        for dz in range(-rz,rz+1):
            h=y+(dz+rz)%7//2
            s.fill(x-rx,h,z+dz,x+rx,h,z+dz,p.roof+"_slab")
            if (dz+rz)%7==6:s.fill(x-rx,y,z+dz,x+rx,h-1,z+dz,"light_blue_stained_glass")
        m.tower(s,x+rx-3,z+rz-3,2,y,y+10,p.wall,p.trim)
    elif q.style=="harbour":
        for dz in range(-rz,rz+1):
            height=y+round(3*math.cos(dz*math.pi/(2*rz)))
            s.fill(x-rx,height,z+dz,x+rx,height,z+dz,"dark_prismarine_slab")
        for dx in (-rx+2,rx-2):
            m.line(s,(x+dx,y+3,z),(x+dx,y+7,z+5),"oxidized_cut_copper")
    elif q.style=="fort":
        s.fill(x-rx,y,z-rz,x+rx,y+1,z+rz,p.wall)
        for dx in range(-rx,rx+1,3):
            for zz in (z-rz,z+rz):s.fill(x+dx,y+2,zz,x+dx+1,y+3,zz,p.trim)
        for xx in (x-rx,x+rx):
            for dz in range(-rz+2,rz,3):s.fill(xx,y+2,z+dz,xx,y+3,z+dz+1,p.trim)
    else:
        s.hip(x-rx,z-rz,x+rx,z+rz,y,p.roof,3)
        for dx in (-rx+2,rx-2):
            s.fill(x+dx-1,y+3,z-1,x+dx+1,y+4,z+1,p.trim)
            s.block(x+dx,y+5,z,p.light)


def great_hall(s,p,hero,principal=None):
    if principal is None:
        m.hall(s,p,hero)
    else:
        d=m.HALLS[hero]
        m.terrace(s,p,d)
        s.blocks.update(principal.blocks)
        m.gallery(s,p,d)
    d=m.HALLS[hero];q=QUARTERS[hero]
    # A colonnade wraps around the rear. The two halls join the original front
    # terrace at floor level and contain working rooms behind the open portico.
    outer=d.half_width+17;back=d.back+11
    for z in range(d.front+2,back+1):
        bevel=max(0,z-back+5)
        for side in (-1,1):
            a,b=sorted((side*(d.half_width-1),side*(outer-bevel)))
            s.fill(a,1,z,b,d.floor-1,z,p.wall)
            s.fill(a,d.floor,z,b,d.floor,z,p.path)
    s.fill(-outer+5,1,d.back+1,outer-5,d.floor-1,back,p.wall)
    s.fill(-outer+5,d.floor,d.back+1,outer-5,d.floor,back,p.path)
    for x in range(-outer+9,outer-5,8):
        m.column(s,x,back-1,d.floor+1,d.floor+9,p.post,p.trim,0)
    s.fill(-outer+7,d.floor+9,back-4,outer-7,d.floor+9,back,p.wall)
    for side in (-1,1):
        x=side*(d.half_width+8)
        for xx in (x-6,x+6):
            for zz in (-15,-5,5,15):m.column(s,xx,zz,d.floor+1,d.floor+13,p.post,p.trim,0)
        s.fill(x-6,d.floor+1,15,x+6,d.floor+12,15,p.wall)
        for dx in (-3,0,3):s.fill(x+dx,d.floor+4,15,x+dx,d.floor+9,15,q.color+"_stained_glass")
        roof(s,p,hero,x,0,9,18,d.floor+14)
        s.fill(x-5,d.floor+1,6,x-5,d.floor+1,10,p.roof+"_stairs",facing="west")
        s.block(x+4,d.floor+1,10,q.station)
        s.block(x-4,d.floor+2,14,p.light)
        s.block(x+4,d.floor+2,14,p.light)
    # The raised walk branches off the existing stair landing, with a clear
    # three-block headroom all the way to the new belvedere.
    sx=d.stair_x;side=-1 if sx<0 else 1
    sz=d.front+8+d.climb+3;top=d.floor+d.climb
    end=side*(outer-2);a,b=sorted((sx,end))
    s.fill(a,top-1,sz-2,b,top,sz+2,p.path)
    s.fill(a,top+1,sz-2,b,top+3,sz+2,"air")
    for z in (sz-2,sz+2):
        a,b=sorted((sx+side*4,end))
        s.fill(a,top+1,z,b,top+1,z,p.roof+"_slab")
    s.fill(end,top+1,sz-2,end,top+1,sz+2,p.roof+"_slab")
    s.block(end,top+2,sz+2,p.light)


def wing_stops(hero):
    d=m.HALLS[hero];side=-1 if d.stair_x<0 else 1
    return [(-side*(d.half_width+8),d.floor+1,-7),
            (side*(d.half_width+13),d.floor+d.climb+1,d.front+8+d.climb+3)]


def hall_block(s,p,hero):
    q=QUARTERS[hero]
    s.fill(-15,1,-14,15,1,16,p.path)
    for x in (-12,12):
        s.fill(x,2,-9,x,12,12,p.wall)
        for z in (-7,-1,5,10):s.fill(x,5,z,x,9,z+2,q.color+"_stained_glass")
        for z in (-11,-4,4,12):m.column(s,x,z,2,13,p.post,p.trim,0)
    s.fill(-12,2,12,12,12,12,p.wall)
    for x in (-8,-4,4,8):s.fill(x-1,5,12,x+1,9,12,q.color+"_stained_glass")
    m.arch(s,0,-10,8,2,8,12,2,p.wall,p.trim)
    roof(s,p,hero,0,1,15,14,14)
    for x in (-8,8):
        s.fill(x-1,2,3,x+1,2,8,p.wall)
        s.block(x,3,6,q.station)
    s.block(0,2,10,q.station)
    s.fill(-2,1,-14,2,1,9,p.trim)
    s.sign(-4,-13,[q.hall])


def market_street(s,p,hero):
    q=QUARTERS[hero]
    s.fill(-17,1,-13,17,1,14,p.path)
    for side in (-1,1):
        x=side*10
        for i,z in enumerate((-6,7)):
            for xx in (x-4,x+4):
                for zz in (z-3,z+3):s.post(xx,zz,7,p.post)
            for dx in range(-5,6):
                y=8+max(0,3-abs(dx)//2)
                s.fill(x+dx,y,z-4,x+dx,y,z+4,"white_wool" if (dx+i)%4==0 else q.color+"_wool")
            s.fill(x-3,2,z+1,x+3,2,z+1,p.wall)
            s.block(x,3,z+1,q.station if i==0 else "barrel")
            s.block(x-side*4,6,z-3,p.light)
    if q.style=="harbour":
        for x in (-3,3):
            s.fill(x,0,-9,x,0,13,"prismarine");s.fill(x,1,-9,x,1,13,"water")
            for z in (-7,0,6):s.block(x,1,z,"warped_planks")
    elif q.style=="foundry":
        for x in (-4,4):
            for z in range(-11,13):s.block(x,2,z,"rail",shape="north_south")
        m.line(s,(-8,12,0),(8,12,0),p.post)
        for x in (-8,8):m.column(s,x,0,2,12,p.post,p.wall,0)
        s.fill(3,10,0,3,11,0,"chain");s.block(3,9,0,"raw_iron_block")
    elif hero=="zyra":
        for x in (-4,4):
            for z in (-9,-3,5,11):
                s.block(x,1,z,"moss_block");s.block(x,2,z,"flowering_azalea")
    else:
        for x in (-4,4):
            for z in (-11,1,11):
                s.post(x,z,4,p.post);s.block(x,5,z,p.light);s.block(x,6,z,p.roof+"_slab")
    s.sign(-5,-13,[q.street])
