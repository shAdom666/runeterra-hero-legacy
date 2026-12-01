"""Build the original 1.21.1 structure templates and worldgen data (Python + nbtlib 2)."""
import gzip
import io
import json
import struct
from pathlib import Path

from nbtlib import Byte, Compound, Double, File, Float, Int, List, String

import mentor_homes
import estates
import landscapes
import monuments

RES = Path(__file__).resolve().parents[1] / "src/main/resources"
DATA = RES / "data/runeterra"
BIOMES = {
    "green": ("平原、繁花森林或樱花林", "plains sunflower_plains forest flower_forest birch_forest cherry_grove"),
    "alpine": ("草甸、针叶林或山坡", "meadow taiga snowy_taiga grove snowy_slopes windswept_hills stony_peaks"),
    "sun": ("平原、热带草原或沙漠", "plains sunflower_plains savanna savanna_plateau badlands desert"),
    "shore": ("海滩、石岸、河岸或草甸", "beach stony_shore snowy_beach river frozen_river meadow"),
    "gloom": ("黑森林、沼泽或针叶林", "dark_forest swamp mangrove_swamp taiga"),
    "roads": ("平原、草甸或林地", "plains sunflower_plains meadow forest birch_forest taiga savanna"),
}


def resource(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_template(name, size, records, entities):
    if name.startswith(("landscapes/","monuments/","civic/","precincts/","boroughs/")):
        write_section(DATA/"structure"/(name+".nbt"),size,records,entities)
        return
    palette,indices,blocks=[],{},[]
    for (x,y,z),(block,props,nbt) in sorted(records,key=lambda v:(v[0][1],v[0][2],v[0][0])):
        key=(block,props)
        if key not in indices:
            entry=Compound(Name=String("minecraft:"+block))
            if props:
                entry["Properties"]=Compound({k:String(v) for k,v in props})
            indices[key]=len(palette)
            palette.append(entry)
        entry=Compound(pos=List[Int]([x,y,z]),state=Int(indices[key]))
        if nbt is not None: entry["nbt"]=nbt
        blocks.append(entry)
    tag=File({"DataVersion":Int(3955),"size":List[Int](size),
              "palette":List[Compound](palette),"blocks":List[Compound](blocks),"entities":List[Compound](entities)})
    path=DATA/"structure"/(name+".nbt")
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as out, gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as gz:
        tag.write(gz)


def write_section(path,size,records,entities):
    # Section palettes are small, but their block lists contain millions of identical NBT
    # record headers across the estates. Stream those fixed fields without boxed integer tags.
    palette=[];indices={};encoded=bytearray();count=0
    pos_header=b"\x09\x00\x03pos\x03\x00\x00\x00\x03"
    state_header=b"\x03\x00\x05state"
    for (x,y,z),(name,props,tag) in sorted(records,key=lambda row:(row[0][1],row[0][2],row[0][0])):
        key=name,props
        if key not in indices:
            indices[key]=struct.pack(">i",len(palette))
            entry=Compound(Name=String("minecraft:"+name))
            if props:entry["Properties"]=Compound({k:String(v) for k,v in props})
            palette.append(entry)
        encoded.extend(pos_header);encoded.extend(struct.pack(">iii",x,y,z))
        encoded.extend(state_header);encoded.extend(indices[key])
        if tag is not None:
            payload=io.BytesIO();tag.write(payload)
            encoded.extend(b"\x0a\x00\x03nbt");encoded.extend(payload.getvalue())
        encoded.append(0);count+=1
    prefix=File({"DataVersion":Int(3955),"size":List[Int](size),"palette":List[Compound](palette),
                 "entities":List[Compound](entities)})
    header=io.BytesIO();prefix.write(header)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("wb") as out,gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0,compresslevel=5) as gz:
        gz.write(header.getvalue()[:-1]);gz.write(b"\x09\x00\x06blocks\x0a")
        gz.write(struct.pack(">i",count));gz.write(encoded);gz.write(b"\x00")


class Site:
    def __init__(self, width, depth, foundation, paving, footing=0, *, prepare=True, centered=False):
        self.width, self.depth = width, depth
        # Builders use y=1 for the walking surface. Shift negative foundation layers into the NBT.
        self.footing = footing
        self.min_x=-(width//2) if centered else 0
        self.min_z=-(depth//2) if centered else 0
        assert not centered or not prepare
        self.blocks, self.entities = {}, []
        if not prepare:
            return
        self.fill(1, 0, 1, width-2, 0, depth-2, foundation)
        self.fill(1, 1, 1, width-2, 1, depth-2, paving)
        if footing:
            for x in range(1, width-1):
                for z in range(1, depth-1):
                    if x in (1, width-2) or z in (1, depth-2) or (x % 6 == 2 and z % 6 == 2):
                        self.fill(x, -footing, z, x, -1, z, foundation)
            self.fill(width//2-2, -footing, 0, width//2+2, -1, 0, foundation)
            self.fill(width//2-2, 2, 0, width//2+2, 4, 0, "air")
        # Entry stoop. The first template layer sits one block below the projected surface.
        for x in range(width//2-2, width//2+3):
            self.block(x, 0, 0, foundation)
            self.block(x, 1, 0, "stone_brick_stairs", facing="south")

    def block(self, x, y, z, name, nbt=None, **props):
        assert self.min_x <= x < self.min_x+self.width and self.min_z <= z < self.min_z+self.depth and y >= -self.footing, (x,y,z,name)
        self.blocks[x,y,z] = (name, tuple(sorted(props.items())), nbt)

    def fill(self, x1, y1, z1, x2, y2, z2, name, **props):
        for x in range(x1, x2+1):
            for y in range(y1, y2+1):
                for z in range(z1, z2+1):
                    self.block(x,y,z,name,**props)

    def post(self, x, z, top, material):
        self.fill(x,2,z,x,top,z,material)

    def rim(self, x1, y, z1, x2, z2, material):
        for x in (x1, x2):
            self.fill(x, y, z1, x, y, z2, material)
        for z in (z1, z2):
            self.fill(x1, y, z, x2, y, z, material)

    def arcade(self, x, z1, z2, columns, height, pillar, roof, trim):
        for z in columns:
            self.post(x, z, height-1, pillar)
        self.fill(x-2, height, z1, x+2, height, z2, roof)
        for side in (x-2, x+2):
            self.fill(side, height+1, z1, side, height+1, z2, trim)

    def rail(self, x1,z1,x2,z2,wood="spruce"):
        along_x = z1==z2
        for x in range(x1,x2+1):
            for z in range(z1,z2+1):
                self.block(x,2,z,wood+"_fence", west=str(along_x and x>x1).lower(),
                           east=str(along_x and x<x2).lower(), north=str(not along_x and z>z1).lower(),
                           south=str(not along_x and z<z2).lower())

    def frame(self, x1,z1,x2,z2,top,beam):
        for x in [x1,x2]:
            for z in [z1,z2]:
                self.post(x,z,top,beam)
            self.fill(x,top,z1,x,top,z2,beam)
        for z in [z1,z2]:
            self.fill(x1,top,z,x2,top,z,beam)

    def room(self,x1,z1,x2,z2,top,wall,pillar,glass="glass"):
        self.frame(x1,z1,x2,z2,top,pillar)
        for z in [z1,z2]:
            self.fill(x1+1,2,z,x2-1,top-1,z,wall)
            for x in [x1+2,x2-2]:
                self.block(x,4,z,glass)
        for x in [x1,x2]:
            self.fill(x,2,z1+1,x,top-1,z2-1,wall)
            self.fill(x,4,z1+2,x,4,z2-2,glass)
        middle=(x1+x2)//2
        self.fill(middle-1,2,z1,middle+1,4,z1,"air")

    def gable(self,x1,z1,x2,z2,eave,roof,wall):
        for x in range(x1,x2+1):
            rise=min(x-x1,x2-x)
            if x==(x1+x2)//2:
                self.fill(x,eave+rise,z1,x,eave+rise,z2,roof+"_slab")
            else:
                self.fill(x,eave+rise,z1,x,eave+rise,z2,roof+"_stairs",
                          facing="east" if x<(x1+x2)//2 else "west")
            for z in [z1+1,z2-1]:
                self.fill(x,eave,z,x,eave+rise-1,z,wall)

    def hip(self,x1,z1,x2,z2,y,roof,levels):
        for i in range(levels):
            a,b,c,d=x1+i,z1+i,x2-i,z2-i
            for z,facing in [(b,"south"),(d,"north")]:
                self.fill(a,y+i,z,c,y+i,z,roof+"_stairs",facing=facing)
            for x,facing in [(a,"east"),(c,"west")]:
                self.fill(x,y+i,b+1,x,y+i,d-1,roof+"_stairs",facing=facing)
        i=levels
        self.fill(x1+i,y+i,z1+i,x2-i,y+i,z2-i,roof+"_slab")

    def lantern(self,x,z,height=4,soul=False):
        self.post(x,z,height-1,"dark_oak_fence")
        self.block(x,height,z,"soul_lantern" if soul else "lantern")

    def sign(self,x,z,text):
        lines=[json.dumps({"text":s},ensure_ascii=False) for s in text]
        face=Compound(messages=List[String](lines+['""']*(4-len(lines))),color=String("black"),
                      has_glowing_text=Byte(0))
        self.block(x,2,z,"spruce_sign",Compound(id=String("minecraft:sign"),front_text=face,back_text=face),rotation="8")

    def chest(self,x,z,loot):
        self.block(x,2,z,"chest",Compound(id=String("minecraft:chest"),LootTable=String("minecraft:"+loot)),facing="north")

    def bed(self,x,z,color):
        for part,dz in [("foot",0),("head",1)]:
            self.block(x,2,z+dz,color+"_bed",Compound(id=String("minecraft:bed")),facing="south",part=part)

    def inhabit(self,x,y,z,entity,**extra):
        y += self.footing
        pos=List[Double]([x+.5,float(y),z+.5])
        tag=Compound(id=String(entity),Pos=pos,Rotation=List[Float]([180.,0.]),PersistenceRequired=Byte(1),**extra)
        self.entities.append(Compound(pos=pos,blockPos=List[Int]([x,y,z]),nbt=tag))

    def save(self,name):
        high=max(y for x,y,z in self.blocks)+1
        # Carve clearance inside the construction footprint. Keep terrain outside the lot intact.
        for x in range(1,self.width-1):
            for z in range(1,self.depth-1):
                for y in range(2,high):
                    self.blocks.setdefault((x,y,z),("air",(),None))
        records=(((x,y+self.footing,z),state) for (x,y,z),state in self.blocks.items())
        write_template(name,[self.width,high+self.footing,self.depth],records,self.entities)


def save_estate(site, estate):
    # Coordinates here match MentorEstate. Chunk placement only reads intersecting 25-block pieces.
    tile, height = 25, 48
    assert estate.width == estate.depth == tile*4 and estate.footing == 6
    sections = {(x,z): {} for z in range(4) for x in range(4)}
    peaks = {}
    for (x,y,z), state in estate.blocks.items():
        assert 0 <= y+estate.footing < height, (site,x,y,z)
        sections[x//tile,z//tile][x%tile,y+estate.footing,z%tile] = state
        peaks[x,z] = max(peaks.get((x,z),0),y)
    assert len(estate.entities) == 1
    resident = estate.entities[0]
    x,y,z = map(int,resident["blockPos"])
    owner = x//tile,z//tile
    local = List[Double]([x%tile+.5,float(y),z%tile+.5])
    resident["pos"] = resident["nbt"]["Pos"] = local
    resident["blockPos"] = List[Int]([x%tile,y,z%tile])
    for (tx,tz), records in sections.items():
        for dx in range(tile):
            for dz in range(tile):
                top = max(9, peaks[tx*tile+dx,tz*tile+dz]+1)
                for dy in range(2,top+1):
                    records.setdefault((dx,dy+estate.footing,dz),("air",(),None))
        write_template(f"estates/{site}/{tx}_{tz}",[tile,height,tile],records.items(),
                       [resident] if owner == (tx,tz) else [])
        records.clear()


def inn(s):
    s.room(3,5,15,14,6,"white_terracotta","stripped_dark_oak_log")
    s.gable(2,4,16,15,7,"spruce","white_terracotta")
    s.fill(13,6,12,14,12,13,"bricks")
    for x in [4,7,11]:s.bed(x,11,"red")
    s.block(14,2,8,"smoker",facing="west");s.block(13,2,8,"crafting_table")
    s.chest(4,8,"chests/village/village_taiga_house")
    for x in [6,12]:s.lantern(x,3)


def market(s):
    for x,z,color in [(4,5,"red"),(14,5,"blue"),(4,12,"yellow"),(14,12,"green")]:
        s.frame(x-2,z-1,x+2,z+1,4,"stripped_oak_log")
        for dx in range(-2,3):
            s.fill(x+dx,5,z-2,x+dx,5,z+2,("white" if dx%2 else color)+"_wool")
        s.fill(x-1,2,z-1,x+1,2,z-1,"oak_planks")
    for x,z,work in [(4,5,"composter"),(14,5,"fletching_table"),(4,12,"loom"),(14,12,"stonecutter")]:
        s.block(x+1,2,z,work)
    for x,job in [(4,"farmer"),(14,"fletcher")]:
        s.inhabit(x,2,5,"minecraft:villager",VillagerData=Compound(type=String("minecraft:plains"),
                  profession=String("minecraft:"+job),level=Int(1)))
    s.block(9,2,8,"bell",attachment="floor")


def arena(s):
    for x in [2,16]:s.rail(x,2,x,14)
    s.rail(2,14,16,14)
    for x in [5,9,13]:
        s.fill(x-1,2,12,x+1,3,12,"hay_block");s.block(x,4,12,"target")
        s.fill(x-1,1,4,x+1,1,4,"white_concrete")
    for x in [3,15]:s.lantern(x,7)
    s.block(3,2,3,"fletching_table");s.block(15,2,3,"grindstone")
    items=List[Compound]([Compound(Slot=Byte(0),id=String("minecraft:bow"),count=Int(1)),
                          Compound(Slot=Byte(1),id=String("minecraft:arrow"),count=Int(16))])
    s.block(4,2,3,"barrel",Compound(id=String("minecraft:barrel"),Items=items),facing="up")


def library(s):
    s.room(3,4,15,14,7,"calcite","stripped_oak_log","yellow_stained_glass")
    s.hip(2,3,16,15,8,"deepslate_tile",4)
    for x in [4,14]:s.fill(x,2,6,x,4,12,"bookshelf")
    # A walkable enchanting nook and separate cartography desk.
    for x in range(7,12):
        s.block(x,2,13,"bookshelf");s.block(x,3,13,"bookshelf")
    for x in [7,11]:s.fill(x,2,10,x,3,12,"bookshelf")
    s.block(9,2,11,"enchanting_table");s.block(5,2,6,"cartography_table")
    pages=["导师驻地志\n\n从城镇出发，留意路旁建筑的木牌。右键导师领取试炼，再回到导师身边复命。英雄名册里能查看个人进度。"]
    for climate,(region,_) in BIOMES.items():
        sites=[row[2] for row in SITES if row[1] and row[4]==climate]
        if sites: pages.append(region+"\n\n"+"\n".join(sites))
    content=Compound(title=String("导师驻地志"),author=String("旅行公会"),
                     pages=List[String]([json.dumps({"text":p},ensure_ascii=False) for p in pages]),resolved=Byte(1))
    book=Compound(id=String("minecraft:written_book"),count=Int(1),
                  components=Compound({"minecraft:written_book_content":content}))
    s.block(13,2,6,"lectern",Compound(id=String("minecraft:lectern"),Book=book,Page=Int(0)),
            facing="north",has_book="true")
    s.chest(5,9,"chests/stronghold_library")


# ID, resident, names, climate, base materials and the footprint/builder of the original inner court.
SITES = [
    ("ahri_shrine","ahri","樱月狐祠","Foxblossom Shrine","green","stone_bricks","polished_andesite",29,27,mentor_homes.fox_shrine),
    ("lux_observatory","lux","棱光观星台","Prism Observatory","green","stone_bricks","smooth_quartz",25,25,mentor_homes.prism_spire),
    ("ashe_lodge","ashe","霜哨猎舍","Frostwatch Lodge","alpine","cobblestone","spruce_planks",31,25,mentor_homes.frost_lodge),
    ("garen_keep","garen","先锋卫堡","Vanguard Keep","roads","stone_bricks","andesite",31,29,mentor_homes.keep),
    ("yasuo_dojo","yasuo","听风道场","Windcourt Dojo","green","stone_bricks","bamboo_mosaic",31,27,mentor_homes.wind_dojo),
    ("leona_bastion","leona","日轮圣坛","Sundisc Bastion","sun","sandstone","smooth_sandstone",29,25,mentor_homes.sun_bastion),
    ("diana_cloister","diana","弦月回廊","Crescent Cloister","alpine","deepslate_bricks","polished_andesite",27,27,mentor_homes.moon_cloister),
    ("nami_sanctuary","nami","唤潮水庭","Tidecourt Sanctuary","shore","prismarine","prismarine_bricks",31,29,mentor_homes.tide_sanctuary),
    ("sona_pavilion","sona","回声琴亭","Echo Pavilion","green","bricks","birch_planks",29,25,mentor_homes.echo_pavilion),
    ("vi_workshop","vi","蒸汽拳套工坊","Piston Workshop","roads","stone_bricks","polished_tuff",31,27,mentor_homes.piston_workshop),
    ("ornn_forge","ornn","炉心锻堂","Emberheart Forge","alpine","blackstone","polished_basalt",31,29,mentor_homes.ember_forge),
    ("zyra_conservatory","zyra","荆棘温室","Thorn Conservatory","green","mud_bricks","mossy_stone_bricks",29,27,mentor_homes.thorn_house),
    ("thresh_belfry","thresh","幽灯钟楼","Ghostlight Belfry","gloom","deepslate_bricks","polished_deepslate",25,27,mentor_homes.lantern_belfry),
    ("ezreal_camp","ezreal","遗迹勘探营","Relic Survey Camp","sun","sandstone","packed_mud",31,27,mentor_homes.relic_camp),
    ("wayfarer_inn",None,"旅人驿站","Wayfarer Inn","roads","cobblestone","spruce_planks",19,17,inn),
    ("caravan_market",None,"商队集市","Caravan Market","roads","stone_bricks","bricks",19,17,market),
    ("training_yard",None,"公会训练场","Guild Training Yard","roads","cobblestone","packed_mud",19,17,arena),
    ("guild_library",None,"公会图书馆","Guild Library","roads","stone_bricks","birch_planks",19,17,library),
]


def generate():
    sets={"mentor_homes":[], "public_landmarks":[]}
    for climate,(_,biomes) in BIOMES.items():
        resource(DATA/f"tags/worldgen/biome/landmark/{climate}.json",{"replace":False,"values":["minecraft:"+b for b in biomes.split()]})
    for site,hero,name,en,climate,stone,floor,w,d,build in SITES:
        s=Site(w,d,stone,floor,footing=2 if hero else 0)
        meeting=build(s)
        s.sign(w//2-4 if hero else 2,1,[name, en] if len(en)<=16 else [name])
        if hero:
            x,z=meeting
            assert s.blocks[x,1,z][0] not in ("air","water"), (site,x,z)
            for y in [2,3,4]: assert s.blocks.get((x,y,z),("air",))[0]=="air", (site,x,y,z)
            s.inhabit(x,2,z,"runeterra:"+hero,Invulnerable=Byte(1),Health=Float(40))
            # Existing structure starts refer to these sixteen templates by name.
            if not all((DATA/f"structure/estates/{site}/{tx}_{tz}.nbt").is_file() for tx in range(4) for tz in range(4)):
                estate=Site(100,100,stone,estates.PLANS[hero].ground,footing=6)
                mentor_x,mentor_z=estates.build(estate,hero,name,s,meeting)
                estate.inhabit(mentor_x,2,mentor_z,"runeterra:"+hero,Invulnerable=Byte(1),Health=Float(40))
                save_estate(site,estate)
            district=landscapes.build(hero,name,s,meeting,stone)
            layout="precincts/"+site
            sectors=landscapes.export_sections(layout,district.canvas,district.ground,
                (landscapes.ORIGIN,landscapes.ORIGIN),landscapes.HEIGHT,write_template)
        # Saved pieces in 0.4.0 and 0.4.1 refer to the original and expanded template IDs.
        template="expanded/"+site if hero else site
        s.save(template)
        if not hero:
            template="boroughs/"+site
            venue=monuments.public_landmark(site,s,name,stone,floor)
            cx,cz=venue.width//2,venue.depth//2
            ground={(x-cx,z-cz):0 for x,y,z in venue.blocks}
            layout="precincts/"+site
            sectors=landscapes.export_sections(layout,venue,ground,(cx,cz),56,write_template)
            # The single-piece pool remains usable for manual jigsaw placement.
            # Only occupied columns receive air; clipped corners retain their terrain.
            high=max(y for x,y,z in venue.blocks)+1
            for x,z in ground:
                for y in range(2,high):venue.blocks.setdefault((x+cx,y,z+cz),("air",(),None))
            write_template(template,[venue.width,high,venue.depth],venue.blocks.items(),venue.entities)
        key="runeterra:"+site
        resource(DATA/f"worldgen/template_pool/{site}.json",{"name":key,"fallback":"minecraft:empty","elements":[{
            "weight":1,"element":{"element_type":"minecraft:single_pool_element","location":"runeterra:"+template,
                                  "processors":"minecraft:empty","projection":"rigid"}}]})
        config={"type":"runeterra:mentor_estate","layout":"runeterra:"+layout,"sections":sectors,
                "biomes":"#runeterra:landmark/"+climate,"step":"surface_structures",
                "spawn_overrides":{},"terrain_adaptation":"beard_thin"}
        if hero:
            config.update(section_height=landscapes.HEIGHT,survey=district.survey)
            if hero=="nami":
                old=[json.loads(Path(__file__).with_name("nami_moorings_"+v+".json").read_text(encoding="utf-8"))
                     for v in ("0_6","0_7")]
                config.update(waterfront=True,piers=district.piers,previous_moorings=old)
        else:
            config.update(section_height=56,project_center=True)
        resource(DATA/f"worldgen/structure/{site}.json",config)
        sets["mentor_homes" if hero else "public_landmarks"].append({"structure":key,"weight":1})
    for group,spacing,separation,salt in [("mentor_homes",26,17,52627117),("public_landmarks",31,15,92476387)]:
        placement={"type":"minecraft:random_spread","spacing":spacing,"separation":separation,"salt":salt}
        if group=="public_landmarks":
            placement["exclusion_zone"]={"other_set":"runeterra:mentor_homes","chunk_count":11}
        resource(DATA/f"worldgen/structure_set/{group}.json",{"structures":sets[group],"placement":placement})
    for lang in ["zh_cn","en_us"]:
        path=RES/f"assets/runeterra/lang/{lang}.json"; texts=json.loads(path.read_text(encoding="utf-8"))
        for site,hero,zh,en,climate,*_ in SITES:
            texts["structure.runeterra."+site]=zh if lang=="zh_cn" else en
            if hero: texts["landmark.runeterra."+hero]=("驻地 · "+zh+"　"+BIOMES[climate][0]) if lang=="zh_cn" else "Home · "+en
        resource(path,texts)

    from adventure_routes import generate as generate_adventures
    generate_adventures()
    from approaches import generate as generate_approaches
    generate_approaches()
    from grand_halls import generate as generate_halls
    generate_halls()
    from megastructures import export as generate_megastructures
    generate_megastructures()
    from mentor_galleries import generate as generate_galleries
    generate_galleries()


if __name__=="__main__":
    generate()
