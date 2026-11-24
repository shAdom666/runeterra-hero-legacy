"""Workshop drawings for the ten field mentors. All silhouettes use the existing animated OBJ rig."""
from dataclasses import dataclass
from math import cos, pi, sin
from PIL import Image, ImageDraw

EXTRA_COLORS = {
    "pine":"22584D","leaf":"639858","mint":"9EEDAC","jade":"3AA693","sea":"6DC7B4",
    "wine":"702F48","rose":"D75678","copper":"B16F48","ember":"E57648","ruby":"A93D43",
    "violet":"756298","lavender":"C9B8EA","coal":"343440","bone":"CAD8AA","brass":"CC9252",
    "turquoise":"39A4C4","lagoon":"206E83","saffron":"F8BC4D","bark":"695243",
}

@dataclass(frozen=True)
class Style:
    coat:str
    lining:str
    trim:str
    hair:str
    skin:str
    iris:str
    build:float
    robe:bool=False

STYLES={
    "yasuo":Style("navy","azure","steel","umber","tan","umber",1.02),
    "leona":Style("bronze","wine","shine","copper","tan","honey",1.03),
    "diana":Style("slate","violet","silver","icehair","skin","lavender",.98),
    "nami":Style("pine","lagoon","brass","teal","sea","gold",.91),
    "sona":Style("lagoon","royal","gold","turquoise","skin","iris",.88,True),
    "vi":Style("wine","coal","copper","rose","skin","teal",1.03),
    "ornn":Style("coal","ruby","brass","rosewood","slate","ember",1.32),
    "zyra":Style("pine","wine","leaf","ruby","sea","gold",.90),
    "thresh":Style("deep","pine","jade","jade","bone","mint",1.04,True),
    "ezreal":Style("brown","azure","gold","blonde","skin","iris",.93),
}

def panel(m,xy,z,depth,color,edge=None):
    m.plate([(x,y,z) for x,y in xy],depth,color,edge)

def hoop(m,cx,cy,z,rx,ry,color,thick=.13,count=18):
    pts=[(cx+rx*cos(i*2*pi/count),cy+ry*sin(i*2*pi/count),z,thick) for i in range(count)]
    m.tube(pts+[pts[0]],color,6)

def blade(m,outline,z,color,edge):
    panel(m,outline,z,.28,color,edge)
    m.tube([(x,y,z-.025,.08 if i else .12) for i,(x,y) in enumerate(outline[:3])],edge,5)

def hair(m,s,long=False):
    m.loft([(-7.12,.15,.20,0,.10),(-6.76,1.71,1.67,0,.10),(-5.98,2.56,2.28,0,.10),
            (-5.13,2.73,2.37,0,.14)],s.hair,18)
    tip=.8 if long else -2.32
    m.loft([(-6.42,1.8,1.84,0,.13),(-5.36,2.75,2.38,0,.14),(-3.56,2.64,2.37,0,.19),
            (tip,1.98,1.89,0,.43)],s.hair,18,(1.06,2*pi-1.06))
    for i in range(5):
        x=-1.8+i*.72
        m.tube([(x*.75,-6.76,-1,.18),(x,-5.92,-1.93,.53),
                (x+.32,-5.06,-2.16,.38),(x+.62,-4.45+.23*sin(i),-2.13,.025)],s.hair,7,.57)
    if long:
        for i in range(5):
            t=(i-2)*.57
            m.tube([(2.25*sin(t),-4.98,.40+1.88*cos(t),.48),(2.69*sin(t),-2.1,.51+2.04*cos(t),.64),
                    (2.89*sin(t),.58,.73+2.08*cos(t),.48),(3.23*sin(t+.1),3+.35*cos(i),1+2.07*cos(t),.04)],s.hair,8,.67)

def body(m,h,s):
    b=s.build; m.group="body"
    m.loft([(-.02,1.12,1.08,0,0),(.84,3.34*b,1.79,0,0),(2.74,3.57*b,2.01,0,0),
            (5.3,2.81*b,1.73,0,0),(7.5,2.34*b,1.43,0,0),(10.3,2.85*b,1.71,0,.1)],
           [s.lining,s.coat,s.coat,s.coat,s.lining],16)
    for side in [-1,1]:
        m.plate([(side*.12,1.15,-1.74),(side*2.83*b,.72,-1.10),(side*3.08*b,2.1,-1.38),
                 (side*1.54,5.0,-1.83),(side*.10,4.34,-1.88)],.24,s.lining,s.trim)
        m.tube([(side*2.87*b,.92,-1.32,.11),(side*1.70,2.92,-1.91,.15),(side*.08,4.48,-2.02,.09)],s.trim,6)
    m.loft([(6.85,2.48*b,1.60,0,0),(7.13,2.65*b,1.73,0,0),(7.81,2.59*b,1.70,0,.02)],
           [s.trim,"leather"],14)
    m.oval(0,7.46,-1.76,.51,.43,.17,s.trim,9,4)
    for side in [-1,1]:
        m.group="left" if side<0 else "right"
        m.tube([(side*3*b,1.16,0,.96),(side*(3.76*b),3.5,.08,.96),
                (side*(4.08*b),5.54,-.11,.77),(side*4.7,8.35,-.83,.58)],
               [s.coat,s.skin if h in ("yasuo","nami","zyra","vi") else s.lining,s.coat],10)
        m.oval(side*4.7,8.53,-.88,.65,.79,.65,s.skin,10,5)
        if h in ("leona","diana","ornn","thresh"):
            m.loft([(-.16,.20,.21,side*3.6*b,0),(.46,1.27,1.39,side*3.6*b,0),
                    (1.94,1.49,1.64,side*3.6*b,.01),(2.43,1.21,1.46,side*3.6*b,.02)],
                   [s.trim,s.lining,s.trim],12)
    if h=="nami":
        m.group="body"
        m.tube([(0,8.68,.18,2.38),(0,11.6,.76,2.68),(.29,15.5,1.63,2.29),
                (1.08,19.24,2.87,1.57),(1.53,22.15,4.41,.88),(.61,23.10,5.88,.50)],
               ["jade","sea","jade","pine","teal"],18,.85)
        m.group="tailfin"
        for side in [-1,1]:
            m.plate([(.63,22.43,5.12),(.60+side*1.8,21.42,6.86),
                     (.6+side*3.65,20.17,7.40),(.53+side*2.02,23.16,7.3),(.66,23.7,6.12)],.36,"jade","mint")
        return
    if s.robe:
        m.group="body"
        m.loft([(7.75,2.52*b,1.64,0,0),(12,3.38*b,2.05,0,.24),(17,3.95*b,2.52,0,.56),
                (22,4.93*b,2.94,0,.65),(22.5,5*b,2.98,0,.65)], [s.lining,s.coat,s.coat,s.trim],18)
        for side in [-1,1]:
            panel(m,[(side*.12,8.08),(side*1.31,8.3),(side*3.7,21.9),(side*1.66,21.6)],-1.68,.28,s.lining,s.trim)
    for side in [-1,1]:
        m.group="bootL" if side<0 else "bootR"
        x=side*1.45*b
        m.loft([(9.52,1.11,1.28,x,.10),(12.4,1.34,1.43,x,.12),(15.54,1.12,1.16,x,.04),
                (17.68,1.05,1.21,x,.04),(20.58,.83,1.13,x,.08),(22.62,.89,1.18,x,0)],
               [s.coat,s.coat,s.trim,"leather","boot"],12)
        m.loft([(21.7,.91,1.13,x,-.08),(22.54,1.04,1.56,x,-.42),(23.55,1.13,1.71,x,-.53),
                (23.89,1.12,1.70,x,-.53)],["boot","leather","boot"],12)

def field_model(m,h,s,face):
    male=h in ("yasuo","ornn","thresh","ezreal")
    if h=="thresh":
        m.group="head"
        m.loft([(-7.02,.65,.68,0,.12),(-6.23,2.36,1.99,0,.10),(-4.65,2.54,2.21,0,0),
                (-3.31,2.07,1.96,0,-.06),(-1.32,1.19,1.36,0,.03),(-.48,.63,.76,0,.07)],
               ["jade","bone","bone","pine","deep"],16)
        for side in [-1,1]:
            panel(m,[(side*.19,-4.24),(side*1.92,-4.60),(side*1.62,-3.55),(side*.45,-3.48)],-2.04,.32,"deep")
            m.oval(side*.97,-3.92,-2.12,.41,.20,.13,"mint",8,4)
            m.tube([(side*1.72,-5.58,.40,.78),(side*2.92,-7.21,.91,.78),
                    (side*2.62,-8.83,1.42,.54),(side*3.47,-10.4,1.89,.04)],["deep","jade","mint"],9)
        for x in [-.9,-.28,.34,.95]:m.tube([(x,-2.65,-1.65,.21),(x*.83,-1.69,-1.52,.07)],"bone",6)
    else:
        face(m,male,s.skin,s.hair,s.iris)
        if h not in ("ornn","nami"): hair(m,s,h in ("leona","diana","sona","zyra"))
    body(m,h,s)
    m.group="head"
    if h=="yasuo":
        m.oval(0,-6.72,1.85,1.32,1.29,1.41,"umber",12)
        m.tube([(0,-7.18,1.74,.76),(.18,-9.01,2.03,1.01),(.91,-9.83,3.11,1.14),
                (1.10,-8.08,4.24,.96),(.87,-5.21,5.16,.65),(1.82,-3.38,5.73,.06)],"umber",11)
        m.group="cape"
        m.tube([(-2.1,-.32,1.03,1.28),(-2.88,2.28,2.02,1.02),(-3.54,6.69,3.53,.72),(-4.44,9.76,4.68,.04)],"azure",8,.36)
        m.group="weapon"
        m.tube([(-4.67,7.2,-.91,.22),(-4.67,10.74,-.91,.30)],"navy",9)
        m.oval(-4.67,10.47,-.91,1.04,.24,.66,"bronze",10)
        blade(m,[(-5,10.49),(-5.27,16.33),(-6.54,22.26),(-7.90,24.0),(-6.21,18.08),(-4.35,10.49)],-1.12,"silver","snow")
    elif h=="leona":
        for side in [-1,1]:
            panel(m,[(0,-5.40),(side*2.04,-6.28),(side*2.58,-7.66),(side*1.08,-6.80),(0,-6.27)],-1.62,.30,"gold","shine")
        m.group="right"
        panel(m,[(4.88,1.85),(7.90,3.45),(8.41,8.32),(7.17,12.56),(5.35,14.05),(2.66,11.43),(2.17,4.06)],-2.32,.82,"bronze","gold")
        hoop(m,5.32,6.39,-2.51,1.76,1.79,"shine",.25)
        m.oval(5.32,6.39,-2.54,.92,.94,.28,"saffron",11,5)
        for i in range(8):
            t=i*pi/4; m.tube([(5.32+1.8*cos(t),6.39+1.8*sin(t),-2.5,.20),(5.32+2.45*cos(t),6.39+2.52*sin(t),-2.49,.04)],"shine",6)
        m.group="weapon"
        m.tube([(-4.7,6.82,-.9,.31),(-4.7,10.45,-.9,.33)],"wine")
        blade(m,[(-5.39,10.14),(-5.21,17.73),(-4.7,21.14),(-4.0,17.73),(-4.05,10.15)],-1.29,"gold","shine")
        m.tube([(-6.18,9.50,-.96,.14),(-4.71,10.13,-.96,.31),(-3.12,9.51,-.96,.14)],"gold")
    elif h=="diana":
        m.tube([(-.50,-5.85,-2.16,.11),(-.57,-5.30,-2.24,.13),(0,-4.92,-2.27,.12),(.57,-5.39,-2.23,.045)],"lavender",6)
        m.group="weapon";m.tube([(-4.73,6.70,-1,.27),(-4.73,16.07,-1,.30)],"deep")
        m.tube([(-4.73,7.03,-1,.52),(-6.49,4.56,-1,.80),(-7.19,1.75,-1,.79),
                (-6.41,-.83,-1,.67),(-4.38,-2.73,-1,.50),(-2.89,-3.03,-1,.04)],["steel","silver","pearl","silver","pearl"],8,.38)
    elif h=="nami":
        m.group="head";m.loft([(-7.78,.16,.27,0,.38),(-6.6,1.73,1.71,0,.30),(-5.17,2.51,2.26,0,.14)],["gold","pine"],14)
        for side in [-1,1]:
            for i in range(3):
                panel(m,[(side*1.9,-5.61+i*.65),(side*(4.31-i*.30),-7.0+i*1.30),
                         (side*(3.58-i*.21),-4.94+i*1.05),(side*2.08,-3.43+i*.32)],.02+i*.24,.16,"sea","jade")
        m.group="weapon"
        m.tube([(-4.67,20.16,-1,.15),(-4.67,8.33,-1,.28),(-4.67,-2.11,-1,.32)],"brass",10)
        for side in [-1,1]:
            m.tube([(-4.67,-1.54,-1,.31),(-4.67+side*1.61,-3.19,-1,.37),
                    (-4.67+side*1.71,-5.25,-1,.31),(-4.67+side*1.10,-6.51,-1,.05)],"gold",8)
        m.group="gem";m.oval(-4.67,-4.18,-1,.84,1.09,.78,"aqua",12)
    elif h=="sona":
        for side in [-1,1]:
            m.oval(side*2.48,-4.89,.58,.66,.93,.70,"gold",10,5)
            m.tube([(side*2.75,-4.73,.66,.65),(side*3.39,-2.18,1.12,.83),(side*3.7,1.83,1.98,.90),
                    (side*4.82,5.85,3.1,.78),(side*5.13,10.62,3.39,.45),(side*4.56,14.29,3.77,.04)],s.hair,10)
        m.group="instrument"
        panel(m,[(-6.92,7.02),(-4.22,7.49),(0,8.48),(4.28,7.52),(6.88,6.94),(5.30,10.68),
                 (2.38,11.82),(0,12.19),(-2.62,11.7),(-5.32,10.64)],-3.81,.91,"gold","bronze")
        panel(m,[(-5.89,8.05),(0,9.09),(5.86,8.04),(3.40,10.24),(0,11.2),(-3.34,10.24)],-3.95,.14,"lagoon")
        for i in range(6):
            m.tube([(-4.35+i*.32,8.27+i*.35,-4.02,.057),(4.35-i*.32,8.27+i*.35,-4.02,.057)],"cream",5)
    elif h=="vi":
        m.group="head"
        for x in [-.75,.75]:hoop(m,x,-5.98,-2.04,.55,.38,"brass",.17,10)
        for side in [-1,1]:
            m.group="left" if side<0 else "right";x=side*4.98
            m.loft([(4.44,1.04,1.06,x,0),(5.12,1.56,1.57,x,0),(6.02,1.87,1.73,x,-.16),
                    (8.52,2.01,1.85,x,-.55),(9.94,1.66,1.65,x,-.71)],["brass","copper","bronze","steel"],10)
            for j in range(3):
                m.oval(x-.94+j*.92,9.48,-1.62,.52,.80,.61,"brass",7,5)
            hoop(m,x,6.71,-1.77,1.10,1.03,"brass",.17,11)
            m.oval(x,6.71,-1.8,.62,.62,.2,"aqua",9,5)
    elif h=="ornn":
        for side in [-1,1]:
            m.tube([(side*1.64,-5.70,.24,1.20),(side*3.20,-6.94,.36,1.19),(side*4.22,-6.63,-.14,1.07),
                    (side*4.6,-5.50,-.66,.87),(side*4.13,-4.64,-1.08,.65),(side*3.23,-4.78,-1.29,.34),
                    (side*3.03,-5.46,-1.50,.04)],["coal","bark","brass","bark","brass","ivory"],12)
        for i in range(-3,4):
            m.tube([(i*.60,-2.60,-1.40+.09*abs(i),.62),(i*.61,-1.32,-1.80,.66),
                    (i*.46,.43+.12*abs(i),-1.87,.53),(i*.43,2.37-.39*abs(i),-1.53,.06)],"ruby" if i%2 else "rosewood",8)
        m.group="weapon"
        m.tube([(-4.72,10.42,-1,.38),(-4.72,2.37,-1,.42)],"brown",10)
        panel(m,[(-7.67,.78),(-2.16,.78),(-1.99,2.98),(-3.14,4.06),(-6.91,4.06),(-7.67,3.31)],-2.16,2.31,"coal","copper")
        panel(m,[(-6.09,.87),(-4.98,1.86),(-5.32,2.47),(-4.48,3.83),(-5.96,2.68),(-5.69,1.96)],-2.24,.09,"ember")
    elif h=="zyra":
        for side in [-1,1]:
            m.group="head"
            m.tube([(side*1.52,-5.65,0,.35),(side*2.65,-6.60,.42,.44),(side*3.12,-7.84,1.01,.29),(side*3.02,-9.08,1.38,.04)],"pine")
            for i in range(3):
                panel(m,[(side*(1.47+i*.39),-6.22-i*.46),(side*(2.40+i*.47),-7.89-i*.31),
                         (side*(2.56+i*.39),-6.85-i*.35)],.32*i,.17,"leaf","mint")
            m.group="left" if side<0 else "right"
            m.tube([(side*3.31,1.18,-.80,.45),(side*4.25,3.44,-.73,.42),(side*3.83,5.42,-.91,.36),
                    (side*4.92,7.26,-1.24,.31),(side*5.60,9.55,-1.55,.036)],"leaf",8)
            for i in range(4):
                y=2+i*1.38;x=side*(3.78+i*.20)
                panel(m,[(x,y+.78),(x+side*1.46,y-.98),(x+side*1.24,y+.52),(x,y+1.05)],-.86,.24,"ruby" if i==0 else "pine","leaf")
    elif h=="thresh":
        m.group="weapon"
        for i in range(6):hoop(m,-4.86-.28*i,8.35+i*.91,-.90,.31 if i%2==0 else .20,.59,"steel",.12,8)
        blade(m,[(-6.22,12.86),(-7.81,13.41),(-8.20,15.34),(-7.55,16.81),(-7.35,14.81),(-6.03,13.91)],-1.08,"jade","mint")
        m.group="right";hoop(m,4.74,9.80,-.69,.73,1.13,"metal")
        m.loft([(10.63,.30,.31,4.79,-.71),(11.51,1.49,1.31,4.79,-.71),(12,1.32,1.21,4.79,-.71),
                (14.63,1.10,.99,4.79,-.71),(15.23,.44,.41,4.79,-.71)],["metal","jade","mint","coal"],6)
        for x in [3.78,5.79]:m.tube([(x,11.41,-1.62,.13),(x,14.60,-1.42,.17)],"coal",6)
    else:  # Ezreal's survey goggles, map pack and left relic gauntlet.
        m.group="head"
        for side in [-1,1]:
            m.oval(side*.9,-5.9,-1.91,.79,.46,.24,"brass",10,5)
            m.oval(side*.9,-5.9,-2.08,.56,.30,.17,"lagoon",10,5)
        m.group="body"
        panel(m,[(-2.12,1.21),(2.14,1.21),(2.43,6.43),(1.89,7.54),(-2.18,7.39)],1.08,2.30,"brown","leather")
        m.tube([(-2.88,1.04,-1.31,.32),(-.54,3.85,-2.06,.36),(2.44,7.29,-1.51,.29)],"leather",7)
        m.group="left"
        m.loft([(4.40,.88,.91,-4.15,-.27),(5.06,1.25,1.31,-4.24,-.4),(7.82,1.01,1.18,-4.72,-.72),
                (8.92,.67,.75,-4.77,-.88)],["brass","gold","bronze"],10)
        panel(m,[(-4.57,5.30),(-3.87,6.42),(-4.51,7.82),(-5.24,6.44)],-1.62,.26,"aqua","gold")


GLYPHS={
    "yasuo":("slash","ward","lunge","wind"),"leona":("sun","ward","lunge","sunburst"),
    "diana":("moon","ward","lunge","vortex"),"nami":("bubble","heal","chain","wave"),
    "sona":("chain","heal","notes","wave"),"vi":("fist","haste","wave","impact"),
    "ornn":("crack","flame","hammer","ram"),"zyra":("flower","heal","vine","vines"),
    "thresh":("hook","lantern","fan","cage"),"ezreal":("bolt","haste","lunge","beam"),
}

def add_icons(sheet):
    colors=["94DAEB","FFBE55","C9C2FF","64E0CE","80CBDD","FA8DA8","FF9B5A","B7DC80","75E3B4","FFCF76"]
    for row,(hero,glyphs) in enumerate(GLYPHS.items(),3):
        col=tuple(bytes.fromhex(colors[row-3])); bg=tuple(int(n*.20) for n in col)
        for slot,glyph in enumerate(glyphs):
            im=Image.new("RGB",(16,16),bg); d=ImageDraw.Draw(im)
            d.rectangle((0,0,15,15),outline=tuple(int(n*.65) for n in col))
            def line(*xy): d.line(xy,fill=col,width=2)
            def ring(box): d.ellipse(box,outline=col,width=2)
            if glyph in ("lunge","bolt","beam","slash"):line((2,13),(11,4),(9,6),(14,2));line((6,7),(9,10))
            elif glyph=="ward":d.polygon([(3,3),(12,3),(12,8),(8,13),(3,9)],outline=col,width=2)
            elif glyph in ("sun","sunburst","bubble","impact"):ring((4,4,11,11));line((7,1),(7,3));line((12,11),(14,13))
            elif glyph=="moon":d.arc((2,2,13,13),50,278,fill=col,width=3)
            elif glyph in ("vortex","wind","wave","haste"):line((2,9),(5,6),(9,6),(12,3));line((3,12),(8,10),(12,10),(14,7))
            elif glyph=="heal":line((7,3),(7,12));line((3,7),(12,7))
            elif glyph=="chain":ring((2,8,8,13));ring((7,3,13,8))
            elif glyph=="notes":line((5,11),(5,4),(12,2),(12,9));d.ellipse((2,10,6,13),fill=col);d.ellipse((9,8,13,11),fill=col)
            elif glyph in ("fist","hammer"):line((4,13),(10,5));d.polygon([(6,4),(9,2),(14,6),(11,9)],fill=col)
            elif glyph in ("crack","flame","vine","vines"):line((5,13),(8,9),(6,6),(11,2));line((6,8),(3,5))
            elif glyph=="ram":ring((2,4,7,9));ring((9,4,14,9));line((6,6),(8,13),(10,6))
            elif glyph=="flower":
                for x,y in [(5,3),(8,5),(5,8),(2,6)]:ring((x,y,x+5,y+5))
            elif glyph=="hook":line((12,2),(8,6),(7,11),(4,12),(2,8))
            elif glyph in ("lantern","cage"):line((3,6),(8,2),(13,6),(11,13),(5,13),(3,6));line((8,6),(8,11))
            else:line((3,12),(5,4));line((3,12),(12,4));line((3,12),(13,9))
            im.putpixel((7,7),(255,250,227))
            sheet.paste(im,(slot*16,row*16))
