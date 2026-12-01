# 十四座主建筑 · 从正门走到上层

Minecraft Java 1.21.1 · NeoForge 21.1.266 · 1.4-grand-halls-test

每座领地的七印终站位于主楼前的印台。沿原有进殿台阶通过门槛，在主厅能找到本区原有的核心装置。登原楼梯后，新延伸的上层工作台看向殿内。寻找导师本人仍应去会面庭院。旧结构起点会继续使用生成当时保存的组件；新版主房出现在新生成的领地起点。

## 主体尺寸与空间

尺寸按建筑自身入口方向记录，单位为格。依次为面宽、进深和构件总高，包含檐角、塔冠及原址下沉部分。逐格读取主房作者模型，统计实际非空气构件的最小包围盒。独立的门庭、附属街区、天然地面均在该测量之外。第二张表另列含原有基台、台阶、侧殿的完整主建筑群范围，便于区分外缘与中央主体。

| 主建筑 | 1.3 主体 | 1.4 主体 | 从正面到室内 | 构图参考 |
|---|---:|---:|---|---|
| 月见大殿 · 月见千灯殿 | 51×40×61 | 63×47×69 | 沿双排狐灯穿过木构拜廊，开敞的下层藻井让视线穿进上层梁架。后殿的白月环对着祭席。 | Japanese Temple、Japanese Castle |
| 天球仪广场 · 棱光天仪馆 | 43×43×56 | 53×52×68 | 沿子午灯入圆厅，外围新设十二道石英柱和透光鼓墙。铜冠斜环围住原天球，二层测星案面向仪器。 | When Dungeons Arise、Sky-high Sanctuary |
| 霜梁议事厅 · 霜梁议火厅 | 43×52×51 | 59×52×57 | 冰蓝窗后的横向宴厅切入长屋主脊。前后桁架、火塘边长席与上层箭作席构成议事、进食和巡猎三处。 | Towns and Towers、Dungeons and Taverns |
| 军议主堡 · 双旗军议堡 | 53×43×66 | 63×47×76 | 从两座多棱角堡之间走进军议厅，三道石拱托住覆顶。蓝色轴线通向后方高塔，军械台俯视议事长席。 | IDAS Large Castle、Lone Citadel |
| 御风演武堂 · 听风渡剑堂 | 51×38×63 | 56×48×70 | 偏置的练剑堂向竹桥一侧舒展。低飞檐压住前场，偏后的高塔越过屋脊；竹道划出转身练步的边界。 | Japanese Temple、Towns and Towers |
| 旭日大祭坛 · 旭日仪仗殿 | 43×40×58 | 55×49×71 | 从前排金顶方柱进场，越过日影台阶登坛。两列长廊绕过祭台实体，抬头可见双臂朝向后方日轮。 | When Dungeons Arise、Dungeons Enhanced |
| 弯月镜庭 · 双弦静月庭 | 41×32×57 | 55×49×66 | 穿月环到水镜中央的白石步道。高低不等的两道弯廊沿水岸回转，抄经席向月影敞开。 | Japanese Temple、Dungeons Enhanced |
| 潮汐三重门 · 三潮领航殿 | 53×48×70 | 55×52×77 | 低潮拱框住后方三叉尖顶。沿干燥的观潮廊看玻璃栏外的水池，从横栈回主轴，双航塔给出岸侧方向。 | YUNG’s Better Ocean Monuments、Atlantis |
| 露天音乐厅 · 七弦回声厅 | 45×39×52 | 56×44×62 | 穿过观众席中央走向管风琴台。扇形反声板从观众头顶渐升，双侧承音柱和调音席面向舞台。 | When Dungeons Arise 的竞技场、IDAS 的功能分翼 |
| 皮城装配厂 · 双跨总装厂 | 47×39×60 | 60×46×70 | 砖拱后的装配车间连着不对称的第二跨。透光锯齿顶下是检修台和吊链，原装配线仍从两条生产跨之间通过。 | IDAS Tinker’s Workshop、Dungeons and Taverns |
| 山心熔炉 · 山腹铸火殿 | 53×41×65 | 56×47×73 | 入口熔窗收束视线，入内后拱肋突然挑高。中段开凿旧低顶，双灯沟与悬锤围绕中心炉床。沿炉内有顶石梯可到上层试锤台。 | Dungeons Enhanced、Dwarven Blacksmith Forge |
| 穹顶大温室 · 三瓣母株宫 | 57×39×52 | 61×46×61 | 穿过根拱进玻璃中庭，左右异色的两瓣温室与母株穹顶相交。花床之间开有互通的授粉走道。 | Towns and Towers、Dungeons and Taverns |
| 守夜大钟楼 · 渡夜悬钟堂 | 37×37×74 | 49×43×82 | 由外扶壁下的夜渡入口进入高窄钟堂，吊灯沿两侧长席引向钟体，紫色天窗下的铜环与高塔相应。 | When Dungeons Arise 的灯塔、Lone Citadel |
| 出土古门 · 断代遗门厅 | 50×34×58 | 55×44×68 | 从斜断柱看入下沉的原址探方。保留半边采光廊顶和另一侧缺柱，东侧样品记录带与坑底形成完整剖面。 | Dungeons Enhanced、IDAS 的功能分翼 |

## 位置与原交互

下表相对领地生成锚记录 X、Y、Z。门向为模板未随机旋转时的入口朝向，世界生成时随整座领地一同旋转。层高列给出从主厅台面到旧楼梯上端的高差。所有终站印台均保留其原坐标，主楼上层的工作方块可用于原版交互。不同种子的地貌与植被会改变从外部第一次看到屋脊的位置。

| 主楼 | 基准锚 | 门向 | 台面高出基准 | 原厅内关键站位 | 楼梯高差与上层用途 | 含台阶和侧殿的完整建筑群前后尺寸 |
|---|---|---|---:|---|---|---|
| 月见千灯殿 | 49, 12, 76 | 西 | 4 | 56, 17, 76 | 10 · 祭衣织座 | 99×63×64 → 99×63×72 |
| 棱光天仪馆 | 75, 15, -80 | 西 | 4 | 79, 20, -86 | 12 · 测星抄台 | 93×66×59 → 93×66×71 |
| 霜梁议火厅 | 71, 14, -53 | 南 | 4 | 71, 19, -48 | 10 · 巡猎编箭席 | 95×67×54 → 95×67×60 |
| 双旗军议堡 | 17, 13, 80 | 西 | 5 | 21, 19, 80 | 14 · 军械审验台 | 100×67×71 → 100×67×80 |
| 听风渡剑堂 | 84, 15, 67 | 西 | 4 | 88, 20, 70 | 11 · 修剑台 | 99×63×66 → 99×64×73 |
| 旭日仪仗殿 | 46, 17, -80 | 西 | 5 | 53, 31, -86 | 13 · 镜盾检视台 | 99×67×63 → 99×67×75 |
| 双弦静月庭 | 80, 13, 56 | 北 | 4 | 80, 18, 60 | 11 · 月历誊本席 | 95×65×59 → 95×65×68 |
| 三潮领航殿 | 80, 9, 18 | 北 | 3 | 80, 13, 25 | 13 · 潮图案 | 97×68×71 → 97×68×78 |
| 七弦回声厅 | 57, 11, 72 | 西 | 3 | 68, 18, 72 | 10 · 侧台调音席 | 99×63×55 → 99×63×64 |
| 双跨总装厂 | 80, 11, -28 | 北 | 4 | 80, 16, -27 | 12 · 吊车检修台 | 99×64×64 → 99×64×73 |
| 山腹铸火殿 | 78, 20, -67 | 西 | 5 | 78, 26, -67 | 14 · 试锤台 | 101×67×68 → 101×67×76 |
| 三瓣母株宫 | 39, 11, 80 | 西 | 4 | 43, 16, 80 | 12 · 花粉工作台 | 99×64×55 → 99×64×64 |
| 渡夜悬钟堂 | 80, 14, -21 | 南 | 4 | 80, 19, -24 | 15 · 渡册点名席 | 94×64×78 → 94×64×85 |
| 断代遗门厅 | 80, 13, -62 | 西 | 3 | 83, 11, -62 | 11 · 地层记录台 | 99×64×58 → 99×64×68 |

## 参考与原创取舍

公网页面用于比较塔、厅、功能翼的高低关系及它们在不同地貌中的可读性。IDAS 的城堡和工坊分别用于思考盖伦的主次塔与蔚的生产跨。贴近水面的航廊和高出航廊的两座航塔，是娜美在本项目既有水池与干燥步道上的原创设计。所有成品都由仓库的 Python 方块生成器和原版材料构成。

- [When Dungeons Arise](https://www.curseforge.com/minecraft/mc-mods/when-dungeons-arise) · [Integrated Dungeons and Structures 图集](https://www.curseforge.com/minecraft/mc-mods/idas/gallery) · [YUNG’s Better Ocean Monuments 图集](https://www.curseforge.com/minecraft/mc-mods/yungs-better-ocean-monuments/gallery)
- [Dungeons Enhanced](https://modrinth.com/mod/dungeons-enhanced) · [Dungeons and Taverns](https://modrinth.com/mod/dungeons-and-taverns) · [Lone Citadel、Piglin Donjon 版本页](https://modrinth.com/mod/dungeons-and-taverns/version/v5.0.0%2Bmod) · [Towns and Towers 图集](https://modrinth.com/datapack/towns-and-towers/gallery)
- [Japanese Castle](https://modrinth.com/project/japanese-castle) · [Japanese Temple](https://modrinth.com/datapack/japanese-temple)

四条视频的播放页本次访问失败。上表的视频构图概念来自委托中附带的说明。另核对了 Lemuron 的[作者项目页](https://www.planetminecraft.com/project/sky-high-sanctuary-inspired-by-dragon-quest-9-s-observatory-with-interior-archtecture-series/)，作者说明外部柱廊与步道完整，内部仅部分完成。拉克丝的设计把实走范围集中在主厅与一个能使用的观测层。

- [BlueNerd · Japanese Castle/Temple](https://www.youtube.com/watch?v=VgG0QYLj4v8) · [GeminiTay 社区 · Atlantis](https://www.youtube.com/watch?v=jRuB0KIXFdw) · [Dwarven Blacksmith Forge](https://www.youtube.com/watch?v=bRquHhdQyac) · [Lemuron · Sky-high Sanctuary](https://www.youtube.com/watch?v=DLVYSXp8KE8)
