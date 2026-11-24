"""Outdoor districts surrounding the fourteen mentor courts. Coordinates cover [0, 99] on both axes."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    ground: str
    path: str
    trim: str
    wall: str
    post: str
    roof: str                 # Stair/slab family
    light: str
    gate: str
    yards: tuple              # NW, NE, SW, SE
    wings: tuple              # West, east, rear landmark
    names: tuple              # The three places identified by the direction signs


PLANS = {
    "ahri": Plan("grass_block","polished_andesite","smooth_quartz","cherry_planks","stripped_mangrove_log","dark_prismarine","ochre_froglight",
        "torii",("cherry","pool","cherry","flowers"),("scrolls","tea","pagoda"),("藏卷阁","临池茶亭","月见大殿")),
    "lux": Plan("grass_block","smooth_quartz","light_blue_terracotta","quartz_bricks","quartz_pillar","quartz","sea_lantern",
        "arch",("prism","stars","stars","prism"),("scrolls","lenses","orrery"),("星图库","测光庭","天球仪广场")),
    "ashe": Plan("podzol","spruce_planks","polished_andesite","spruce_planks","stripped_spruce_log","dark_oak","ochre_froglight",
        "timber",("pines","targets","stores","pines"),("range","quarters","longhouse"),("长弓靶场","游猎营房","霜梁议事厅")),
    "garen": Plan("grass_block","stone_bricks","polished_diorite","stone_bricks","polished_andesite","deepslate_tile","ochre_froglight",
        "fort",("targets","stores","stores","targets"),("quarters","armory","keep"),("先锋兵营","军械库","军议主堡")),
    "yasuo": Plan("grass_block","bamboo_mosaic","polished_andesite","bamboo_planks","stripped_dark_oak_log","warped","verdant_froglight",
        "torii",("bamboo","zen","zen","bamboo"),("sparring","tea","dojo"),("竹影剑庭","听雨茶屋","御风演武堂")),
    "leona": Plan("smooth_sandstone","cut_sandstone","yellow_terracotta","smooth_sandstone","cut_sandstone","smooth_sandstone","glowstone",
        "arch",("stars","prism","targets","stars"),("armory","colonnade","sun"),("烈阳武库","日晷长廊","旭日大祭坛")),
    "diana": Plan("moss_block","polished_deepslate","smooth_quartz","deepslate_bricks","polished_basalt","deepslate_tile","pearlescent_froglight",
        "arch",("pool","stars","stars","pool"),("scrolls","colonnade","moon"),("月相经阁","静水回廊","弯月镜庭")),
    "nami": Plan("prismarine","warped_planks","dark_prismarine","prismarine_bricks","dark_prismarine","prismarine","sea_lantern",
        "reef",("pool","reef","reef","pool"),("boathouse","tidepool","sea_gate"),("泊舟水榭","珊瑚浅湾","潮汐三重门")),
    "sona": Plan("grass_block","birch_planks","calcite","cherry_planks","stripped_birch_log","cherry","pearlescent_froglight",
        "timber",("flowers","echo","echo","flowers"),("music","tea","stage"),("合奏排练厅","弦音茶庭","露天音乐厅")),
    "vi": Plan("andesite","polished_tuff","oxidized_cut_copper","bricks","cut_copper","cut_copper","ochre_froglight",
        "gantry",("stores","targets","stores","sparks"),("crane","armory","assembly"),("重载吊装场","拳套维修间","皮城装配厂")),
    "ornn": Plan("basalt","polished_blackstone_bricks","polished_basalt","polished_blackstone_bricks","polished_basalt","polished_blackstone_brick","shroomlight",
        "fort",("sparks","stores","stores","sparks"),("smithy","quench","great_forge"),("百砧工棚","长槽淬火院","山心熔炉")),
    "zyra": Plan("moss_block","packed_mud","mossy_stone_bricks","mud_bricks","mangrove_log","mud_brick","verdant_froglight",
        "living",("flowers","cherry","flowers","pool"),("nursery","glass","wintergarden"),("荆种苗圃","花种暖房","穹顶大温室")),
    "thresh": Plan("soul_soil","polished_deepslate","chiseled_deepslate","deepslate_bricks","polished_blackstone_bricks","deepslate_tile","verdant_froglight",
        "fort",("souls","stars","souls","souls"),("colonnade","archive","belfry"),("引魂回廊","幽灯档案室","守夜大钟楼")),
    "ezreal": Plan("packed_mud","cut_sandstone","orange_terracotta","sandstone","stripped_acacia_log","sandstone","ochre_froglight",
        "ruin",("camp","stores","camp","prism"),("dig","survey","ruins"),("阶梯探方","测绘营帐","出土古门")),
}


def tree(s, x, z, kind):
    if kind == "pines":
        s.post(x,z,9,"spruce_log")
        for y,r in ((4,3),(5,2),(6,3),(7,2),(8,2),(9,1),(10,1),(11,0)):
            for dx in range(-r,r+1):
                for dz in range(-r,r+1):
                    if abs(dx)+abs(dz) <= r+1:
                        s.block(x+dx,y,z+dz,"spruce_leaves",persistent="true")
    else:
        s.post(x,z,6,"cherry_log")
        s.fill(x-2,6,z,x+2,6,z,"cherry_log",axis="x")
        for y,r in ((6,2),(7,4),(8,3),(9,2)):
            for dx in range(-r,r+1):
                for dz in range(-r,r+1):
                    if abs(dx)+abs(dz) <= r+1:
                        s.block(x+dx,y,z+dz,"cherry_leaves",persistent="true")


def basin(s,p,x1,z1,x2,z2):
    s.fill(x1,0,z1,x2,0,z2,p.wall)
    s.rim(x1,1,z1,x2,z2,p.trim)
    s.fill(x1+1,1,z1+1,x2-1,1,z2-1,"water")
    for x in (x1+2,x2-2):
        for z in (z1+2,z2-2):
            s.block(x,0,z,p.light)


def tent(s,cx,z,length,color):
    for dx in range(-4,5):
        for dz in range(length):
            s.block(cx+dx,7-abs(dx),z+dz,("white" if dz in (2,length-3) else color)+"_wool")
    for end in (z,z+length-1):
        s.post(cx,end,6,"spruce_fence")
    s.bed(cx-1,z+3,"cyan")
    s.block(cx+1,2,z+length-3,"cartography_table")


def yard(s,p,cx,z,kind):
    x1,x2=cx-9,cx+9
    s.rim(x1,1,z,x2,z+14,p.trim)
    if kind in ("cherry","pines","bamboo","flowers","zen"):
        s.fill(x1+1,1,z+1,x2-1,1,z+13,"gravel" if kind in ("bamboo","zen") else "grass_block")
        s.fill(cx-1,1,z,cx+1,1,z+14,p.path)
        for side in (-5,5):
            x=cx+side
            if kind in ("cherry","pines"):
                tree(s,x,z+(6 if side<0 else 9),kind)
            elif kind=="bamboo":
                for dx,dz,h in ((-1,3,7),(1,4,5),(0,8,10),(-1,11,8),(2,10,5)):
                    s.post(x+dx,z+dz,h,"bamboo_block")
            elif kind=="zen":
                s.fill(x-2,1,z+4,x+2,1,z+10,"polished_diorite")
                s.fill(x-1,2,z+6,x+1,2,z+8,"mossy_cobblestone")
                s.block(x,3,z+7,"andesite")
            else:
                s.fill(x-2,1,z+2,x+2,1,z+12,"moss_block")
                for dz,flower in ((3,"allium"),(5,"blue_orchid"),(7,"azalea"),(9,"cornflower"),(11,"flowering_azalea")):
                    s.block(x,2,z+dz,flower)
                    s.block(x+1,2,z+dz,flower)
    elif kind in ("pool","reef"):
        basin(s,p,x1,z,x2,z+14)
        s.fill(cx-1,1,z,cx+1,1,z+14,p.path)
        if kind=="reef":
            for x in (cx-5,cx+5):
                for dz in (4,8,11):
                    s.block(x,1,z+dz,"sea_pickle",pickles="3",waterlogged="true")
    elif kind in ("stars","prism","souls"):
        s.fill(x1+1,1,z+1,x2-1,1,z+13,p.path)
        for dx in range(-6,7):
            for dz in range(-5,6):
                if abs(dx)+abs(dz)==5 or dx==dz==0:
                    s.block(cx+dx,1,z+7+dz,p.light if not dx or not dz else p.trim)
        for x in (cx-6,cx+6):
            s.post(x,z+7,4 if kind=="stars" else 7,p.post)
            if kind=="souls":
                s.fill(x-1,7,z+7,x+1,7,z+7,"polished_blackstone_bricks")
                s.block(x+1,6,z+7,"soul_lantern",hanging="true")
            elif kind=="prism":
                s.block(x,8,z+7,"amethyst_cluster")
    elif kind in ("targets","echo"):
        for dx in (-6,0,6):
            x=cx+dx
            if kind=="targets":
                s.fill(x-1,2,z+11,x+1,3,z+11,"hay_block")
                s.block(x,4,z+11,"target")
                s.fill(x-1,1,z+3,x+1,1,z+3,"calcite")
            else:
                s.fill(x-1,2,z+6,x+1,2,z+6,"birch_stairs",facing="north")
                s.block(x,2,z+11,"note_block",note=str(8+dx))
    elif kind=="camp":
        tent(s,cx-3,z+2,10,"yellow")
        s.block(cx+5,2,z+8,"barrel",facing="up")
    elif kind=="stores":
        for x in (cx-5,cx+5):
            s.fill(x-2,2,z+4,x+2,2,z+6,"stripped_spruce_log",axis="z")
            s.fill(x-1,3,z+4,x+1,3,z+6,"stripped_spruce_log",axis="z")
            s.block(x,2,z+10,"barrel",facing="up")
    elif kind=="sparks":
        for x in (cx-5,cx+5):
            s.fill(x-1,0,z+2,x+1,0,z+12,"shroomlight")
            s.fill(x-1,1,z+2,x+1,1,z+12,"orange_stained_glass")
            s.block(x,2,z+12,"anvil")
    else:
        raise ValueError(kind)


def doorway(s,p,kind):
    for x in (41,58):
        s.fill(x-1,2,5,x+1,9,7,p.post)
        s.fill(x-2,2,4,x+2,2,8,p.trim)
    if kind in ("torii","timber","living"):
        s.fill(38,8,6,61,8,6,p.post)
        s.fill(37,11,5,62,11,7,p.wall)
        s.fill(36,12,5,63,12,7,p.roof+"_slab")
        for x in (36,63):
            s.block(x,13,6,p.roof+"_slab")
        for x in (41,58):
            s.fill(x,9,6,x,10,6,p.post)
        if kind=="living":
            for x in range(38,62,3):
                s.fill(x,12,5,x+1,13,7,"flowering_azalea_leaves",persistent="true")
    elif kind=="fort":
        for x in (41,58):
            for y in range(3,11):
                s.rim(x-2,y,4,x+2,8,p.wall)
            s.fill(x-3,11,3,x+3,11,9,p.trim)
            for dx in (-2,0,2):
                s.block(x+dx,12,4,p.wall)
                s.block(x+dx,12,8,p.wall)
        s.fill(43,9,5,56,10,7,p.wall)
    else:
        for x in range(41,59):
            inset=min(x-41,58-x)
            height=9+min(4,inset) if kind in ("reef","arch","ruin") else 9
            s.fill(x,height,5,x,height+1,7,p.wall)
            if kind=="gantry" and x%3==0:
                s.block(x,height+2,6,"copper_grate")
        if kind=="gantry":
            s.fill(49,6,6,49,8,6,"chain")
            s.block(49,5,6,"iron_block")
    for x in (43,56):
        s.block(x,2,9,p.trim)
        s.block(x,3,9,"lantern")


def house(s,p,cx,z,kind):
    x1,x2=cx-8,cx+8
    s.fill(x1-1,1,z-1,x2+1,1,z+23,p.path)
    s.room(x1,z,x2,z+21,7,p.wall,p.post)
    s.gable(x1-1,z-1,x2+1,z+22,8,p.roof,p.wall)
    for x in (x1+1,x2-1):
        if kind in ("scrolls","archive"):
            for dz in (3,8,13):
                s.fill(x,2,z+dz,x,4,z+dz+2,"bookshelf")
            s.block(x,2,z+18,"lectern",facing="north")
        elif kind=="quarters":
            for dz in (3,8,13,17):
                s.bed(x,z+dz,"blue")
        elif kind in ("armory","smithy"):
            for dz,block in ((3,"smithing_table"),(8,"anvil"),(13,"blast_furnace"),(18,"grindstone")):
                s.block(x,2,z+dz,block)
        elif kind=="music":
            for index in range(8):
                s.block(x,2,z+3+index*2,"note_block",note=str((4 if x<cx else 9)+index*2))
        else:
            raise ValueError(kind)
    s.block(cx,2,z+19,"jukebox" if kind=="music" else "cartography_table")


def glasshouse(s,p,cx,z,half,length):
    for dx in range(-half,half+1):
        height=8+min(half-abs(dx),6)
        for dz in range(length):
            rib=dz in (0,length-1) or dz%6==0
            s.block(cx+dx,height,z+dz,p.post if rib else "lime_stained_glass")
            if abs(dx)==half:
                s.fill(cx+dx,2,z+dz,cx+dx,height-1,z+dz,p.post if rib else "glass")
            elif dz in (0,length-1) and abs(dx)>2:
                s.fill(cx+dx,2,z+dz,cx+dx,height-1,z+dz,"glass")
    for dx in range(-half+3,half-1,4):
        if abs(dx)<3: continue
        s.fill(cx+dx-1,1,z+2,cx+dx+1,1,z+length-3,"moss_block")
        for dz in range(3,length-2,3):
            s.block(cx+dx,2,z+dz,"flowering_azalea" if dz%2 else "allium")


def quarry(s,p,cx,z,half,length):
    s.fill(cx-half,-2,z,cx+half,1,z+length,p.wall)
    s.fill(cx-half+1,-1,z+1,cx+half-1,1,z+length-1,"air")
    for step in range(3):
        s.fill(cx-2,-step,z+step,cx+2,-step,z+step,"cut_sandstone")
        s.fill(cx-2,1-step,z+step,cx+2,1-step,z+step,"sandstone_stairs",facing="north")
    for dx in range(-half+3,half,5):
        s.fill(cx+dx,-1,z+length-3,cx+dx,2+(dx%3),z+length-3,"chiseled_sandstone")
    for dx in (-half+3,half-3):
        s.block(cx+dx,-1,z+5,"decorated_pot")


def wing(s,p,cx,z,kind):
    if kind in ("scrolls","archive","quarters","armory","smithy","music"):
        house(s,p,cx,z+2,kind)
    elif kind=="glass":
        glasshouse(s,p,cx,z+2,9,26)
    elif kind=="dig":
        quarry(s,p,cx,z+3,9,22)
    elif kind=="survey":
        tent(s,cx-4,z+3,17,"cyan")
        tent(s,cx+5,z+9,16,"yellow")
    elif kind=="nursery":
        for dx in (-6,0,6):
            for dz in (2,15):
                s.fill(cx+dx-2,1,z+dz,cx+dx+2,1,z+dz+9,"moss_block")
                for step in range(1,9,2):
                    s.block(cx+dx,2,z+dz+step,"azalea" if step<4 else "flowering_azalea")
        s.block(cx+8,2,z+13,"composter")
    elif kind in ("range","sparring"):
        s.rim(cx-9,1,z+1,cx+9,z+26,p.trim)
        for x in (cx-6,cx,cx+6):
            s.fill(x-1,1,z+5,x+1,1,z+5,"calcite")
            if kind=="range":
                s.fill(x-1,2,z+23,x+1,3,z+23,"hay_block")
                s.block(x,4,z+23,"target")
            else:
                for dz in (13,22):
                    s.post(x,z+dz,4,"stripped_spruce_log")
                    s.fill(x-1,4,z+dz,x+1,4,z+dz,"stripped_spruce_log",axis="x")
        s.block(cx+8,2,z+6,"fletching_table" if kind=="range" else "grindstone")
    elif kind in ("tea","boathouse","tidepool","quench"):
        basin(s,p,cx-9,z+2,cx+9,z+26)
        s.fill(cx-1,1,z+2,cx+1,1,z+26,p.path)
        s.fill(cx-9,1,z+12,cx+9,1,z+14,p.path)
        if kind in ("tea","boathouse"):
            s.fill(cx-5,1,z+16,cx+5,1,z+24,p.path)
            s.frame(cx-5,z+16,cx+5,z+24,7,p.post)
            s.hip(cx-7,z+14,cx+7,z+26,8,p.roof,3)
            s.block(cx-3,2,z+21,"barrel" if kind=="boathouse" else "flower_pot")
            s.block(cx+3,2,z+21,"crafting_table")
        elif kind=="tidepool":
            for dx in (-6,5):
                for dz in (6,10,17,22):
                    s.block(cx+dx,1,z+dz,"sea_pickle",pickles="4",waterlogged="true")
                    s.block(cx+dx+1,0,z+dz,"brain_coral_block")
        else:
            for dx in (-7,7):
                s.block(cx+dx,2,z+13,"anvil")
                s.block(cx+dx,2,z+25,"water_cauldron",level="3")
                s.block(cx+dx,1,z+25,p.wall)
    elif kind=="colonnade":
        for x in (cx-6,cx+6):
            s.arcade(x,z+1,z+27,[z+i for i in (2,8,14,20,26)],8,p.post,p.wall,p.roof+"_slab")
        basin(s,p,cx-2,z+7,cx+2,z+21)
        s.fill(cx-3,1,z+14,cx+3,1,z+15,p.path)
    elif kind=="lenses":
        for dx,dz,color in ((-5,6,"yellow"),(4,15,"light_blue"),(-4,23,"purple")):
            s.post(cx+dx,z+dz,5,"quartz_pillar")
            for j in range(-3,4):
                s.fill(cx+dx+j,7+abs(j)//2,z+dz,cx+dx+j,10-abs(j)//2,z+dz,color+"_stained_glass")
            s.block(cx+dx,6,z+dz,"sea_lantern")
        s.block(cx+7,2,z+5,"cartography_table")
    elif kind=="crane":
        for x in (cx-7,cx+7):
            for dz in (4,23):
                s.fill(x-1,2,z+dz-1,x+1,13,z+dz+1,"cut_copper")
            s.fill(x,14,z+4,x,14,z+23,"exposed_cut_copper")
        for dz in (4,13,23):
            s.fill(cx-7,14,z+dz,cx+7,14,z+dz,"cut_copper")
        s.fill(cx,8,z+13,cx,13,z+13,"chain")
        s.fill(cx-1,6,z+12,cx+1,7,z+14,"iron_block")
        s.block(cx+7,2,z+16,"smithing_table")
    else:
        raise ValueError(kind)


def grand_hall(s,p,kind):
    if kind in ("pagoda","dojo","stage"):
        s.fill(33,2,76,66,2,92,p.path)
        s.fill(44,2,75,55,2,75,p.roof+"_stairs",facing="south")
        s.frame(35,78,64,90,10,p.post)
        s.hip(32,75,67,93,11,p.roof,5)
        s.fill(36,3,90,63,8,90,p.wall)
        if kind=="pagoda":
            s.frame(41,81,58,88,18,p.post)
            s.hip(38,78,61,91,19,"cherry",4)
            s.fill(46,3,88,53,3,88,"smooth_quartz")
            for x in (46,53):
                s.block(x,4,88,"lantern")
        elif kind=="dojo":
            s.rim(39,2,79,60,87,"stripped_dark_oak_wood")
            for x in (38,61):
                for z in (80,85):
                    s.fill(x-1,3,z,x+1,3,z,"bamboo_slab")
            s.fill(45,5,90,54,8,90,"cyan_terracotta")
        else:
            for i,pitch in enumerate((0,2,4,5,7,9,11,12,14,16,17,19,21,23,24)):
                s.block(36+i*2,3,86,"note_block",note=str(pitch))
            for x in (36,63):
                s.block(x,3,82,"jukebox")
            for x in range(39,61):
                s.fill(x,4,90,x,5+abs(50-x)//2,90,"quartz_pillar")
    elif kind in ("longhouse","assembly","great_forge"):
        s.room(35,76,64,91,9,p.wall,p.post,"orange_stained_glass" if kind!="longhouse" else "light_blue_stained_glass")
        if kind=="longhouse":
            s.gable(34,75,65,92,10,p.roof,p.wall)
            for x in (40,59):
                s.fill(x,2,79,x,2,88,"spruce_stairs",facing="east" if x==40 else "west")
            s.fill(47,2,84,52,2,86,"polished_andesite")
            s.block(50,3,85,"lantern")
            s.block(36,2,88,"smoker",facing="east")
        elif kind=="assembly":
            s.fill(34,10,75,65,10,92,"cut_copper_slab")
            for x in (40,49,58):
                s.fill(x,11,78,x+2,13,88,"orange_stained_glass")
                s.fill(x,13,78,x+2,13,88,"exposed_cut_copper_slab")
            for x,h in ((37,18),(62,22)):
                s.fill(x-1,6,87,x+1,h,89,"bricks")
                s.rim(x-2,h,86,x+2,90,"copper_grate")
                s.block(x,2,85,"blast_furnace",facing="north")
            for x in range(40,61,4):
                s.block(x,2,83,"smithing_table")
        else:
            s.hip(33,74,66,93,10,p.roof,4)
            for x,h in ((41,23),(58,28)):
                s.fill(x-2,2,85,x+2,h,89,p.wall)
                s.fill(x-1,3,84,x+1,7,84,"shroomlight")
                s.fill(x-1,3,83,x+1,7,83,"iron_bars",west="true",east="true")
                s.rim(x-3,h,84,x+3,90,"chiseled_polished_blackstone")
                s.fill(x-1,h+1,86,x+1,h+1,88,"magma_block")
                s.block(x,2,80,"anvil")
            s.block(50,2,87,"smithing_table")
    elif kind=="keep":
        s.room(37,77,62,91,10,p.wall,p.post,"light_blue_stained_glass")
        s.fill(36,11,76,63,11,92,"stone_bricks")
        for x in range(37,63,2):
            for z in (76,92):
                s.block(x,12,z,"chiseled_stone_bricks")
        for x in (35,64):
            for z in (77,90):
                for y in range(2,15):
                    s.rim(x-2,y,z-2,x+2,z+2,"stone_bricks")
                s.fill(x-2,15,z-2,x+2,15,z+2,"polished_andesite")
                for dx in (-2,2):
                    for dz in (-2,2):
                        s.block(x+dx,16,z+dz,"chiseled_stone_bricks")
        s.fill(45,2,85,54,2,86,"dark_oak_planks")
        s.block(50,3,85,"lantern")
        s.block(38,2,84,"cartography_table")
        s.fill(48,4,90,51,9,90,"blue_wool")


def celestial_court(s,p,kind):
    s.fill(34,2,77,65,2,91,p.path)
    s.fill(44,2,76,55,2,76,p.roof+"_stairs",facing="south")
    if kind=="moon":
        s.fill(38,2,79,61,2,87,"water")
        s.fill(48,2,77,51,2,91,"smooth_quartz")
    for x in (35,64):
        s.arcade(x,77,91,(78,83,89),9,p.post,p.wall,p.roof+"_slab")
    for dx in range(-11,12):
        for dy in range(-10,11):
            radius=dx*dx+dy*dy
            if kind=="moon":
                if radius<=81 and (dx-4)**2+(dy-2)**2>60:
                    s.block(49+dx,13+dy,88,"smooth_quartz")
            elif kind=="sun":
                if 42<=radius<=65 or radius<=5:
                    s.block(49+dx,14+dy,88,"yellow_terracotta")
                if (dx*dy==0 and 3<=abs(dx)+abs(dy)<=10) or abs(dx)==abs(dy)==6:
                    s.block(49+dx,14+dy,88,"glowstone")
            elif 48<=radius<=65:
                s.block(49+dx,13+dy,84,"cut_copper")
                s.block(49,13+dy,84+dx,"quartz_bricks")
    if kind=="orrery":
        s.fill(48,3,83,50,12,85,"quartz_pillar")
        s.fill(48,13,83,50,15,85,"sea_lantern")
        s.block(55,3,80,"cartography_table")
    else:
        s.fill(47,3,88,51,6,88,p.post)


def feature(s,p,kind):
    if kind in ("pagoda","dojo","stage","longhouse","assembly","great_forge","keep"):
        grand_hall(s,p,kind)
    elif kind in ("sun","moon","orrery"):
        celestial_court(s,p,kind)
    elif kind=="sea_gate":
        basin(s,p,33,75,66,92)
        s.fill(47,1,74,52,1,93,"warped_planks")
        for z,h in ((77,10),(83,14),(89,18)):
            for x in range(37,63):
                offset=min(x-37,62-x)
                y=h-5+min(5,offset)
                s.fill(x,y,z,x,y+1,z+1,"dark_prismarine")
            for x in (37,62):
                s.fill(x,1,z,x,h-5,z+1,"prismarine_bricks")
            s.block(50,h+2,z,"sea_lantern")
        s.fill(34,1,82,65,1,84,"warped_planks")
    elif kind=="wintergarden":
        s.fill(33,1,75,66,1,92,"mud_bricks")
        glasshouse(s,p,49,76,15,16)
        for x in (40,58):
            s.block(x,2,88,"composter")
    elif kind=="belfry":
        for x in (39,58):
            for z in (77,89):
                s.fill(x,2,z,x+2,21,z+2,"deepslate_bricks")
                for y in (8,15,21):
                    s.rim(x-1,y,z-1,x+3,z+3,"chiseled_deepslate")
        s.frame(40,78,59,90,19,p.post)
        s.hip(35,74,64,93,22,p.roof,7)
        s.fill(40,18,84,59,18,84,"dark_oak_log",axis="x")
        for x,length in ((44,5),(50,8),(55,5)):
            s.fill(x,18-length,84,x,17,84,"chain")
            s.block(x,17-length,84,"bell",attachment="ceiling",facing="north")
        s.block(50,2,80,"bell",attachment="floor",facing="north")
    elif kind=="ruins":
        quarry(s,p,50,75,16,17)
        for x in (39,46,54,61):
            s.fill(x-1,-1,86,x+1,8+(x%3),88,"chiseled_sandstone")
        s.fill(38,10,86,47,12,88,"cut_sandstone")
        s.fill(53,10,86,62,11,88,"cut_sandstone")
        s.fill(46,12,86,54,13,88,"smooth_sandstone")
        s.block(50,14,87,"decorated_pot")
    else:
        raise ValueError(kind)


def build(s,hero,name,core,meeting):
    p=PLANS[hero]
    # A continuous outer sill, corner piers and four openings establish real 100-block boundaries.
    for y in range(-s.footing,1):
        s.rim(0,y,0,99,99,p.trim)
    s.rim(0,1,0,99,99,p.path)
    for side in (0,99):
        for along in range(100):
            if 45<=along<=54: continue
            points=((side,along),(along,side))
            for x,z in points:
                if along%8==0 or along in (0,99):
                    s.fill(x,2,z,x,4,z,p.post)
                    s.block(x,5,z,p.roof+"_slab")
                elif p.gate=="fort":
                    s.fill(x,2,z,x,3,z,p.wall)
                elif along%4:
                    s.block(x,2,z,p.roof+"_slab")
    for inset in range(3,7):
        s.rim(inset,1,inset,99-inset,99-inset,p.path)
    for a,b in ((28,32),(67,71)):
        s.fill(a,1,5,b,1,94,p.path)
        s.fill(5,1,a,94,1,b,p.path)
    s.fill(46,1,0,53,1,99,p.path)
    s.fill(0,1,48,99,1,51,p.path)
    s.fill(33,1,12,66,1,27,p.path)
    s.rim(33,1,12,66,27,p.trim)
    for x in range(39,61):
        for z in range(13,27):
            dx,dz=x-50,z-20
            if 26<=dx*dx+dz*dz<=35 or (dx==0 and abs(dz)<4):
                s.block(x,1,z,p.trim)
    doorway(s,p,p.gate)
    for (cx,z),kind in zip(((17,11),(82,11),(17,76),(82,76)),p.yards):
        yard(s,p,cx,z,kind)
    wing(s,p,17,35,p.wings[0])
    wing(s,p,82,35,p.wings[1])
    feature(s,p,p.wings[2])
    # Embed the familiar mentor court into the middle district without duplicating its resident.
    ox,oz=50-core.width//2,36
    for (x,y,z),state in core.blocks.items():
        s.blocks[ox+x,y,oz+z]=state
    mentor_x,mentor_z=ox+meeting[0],oz+meeting[1]
    assert s.blocks[mentor_x,1,mentor_z][0] not in ("water","air")
    assert all(s.blocks.get((mentor_x,y,mentor_z),("air",))[0]=="air" for y in (2,3,4))
    s.sign(44,3,[name,"导师在中庭","沿主路直行"])
    s.sign(45,30,["西侧 · "+p.names[0],"前方 · 导师中庭","东侧 · "+p.names[1]])
    s.sign(46,70,[p.names[2],"沿路向前"])
    for cx,z,label in ((16,33,p.names[0]),(81,33,p.names[1]),(43,73,p.names[2])):
        s.sign(cx,z,[label])
    for px in (32,67):
        for pz in (9,26,34,65,72,91):
            s.post(px,pz,3,p.post)
            s.block(px,4,pz,p.light)
    return mentor_x,mentor_z
