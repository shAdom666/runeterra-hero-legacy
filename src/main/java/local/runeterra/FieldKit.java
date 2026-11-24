package local.runeterra;

import static local.runeterra.FieldKit.Form.*;
import static local.runeterra.FieldKit.Impact.*;

import java.util.Arrays;
import net.minecraft.core.particles.DustParticleOptions;
import org.joml.Vector3f;

/** Minecraft combat kits. Distances are in blocks and cooldowns in ticks. */
enum FieldKit {
    YASUO(0x85cfd3,0,"踏风","连招完成时获得 3 秒速度 II。",
            attack("斩风突刺",LINE,PLAIN,10,0,4,70), support("风障架势",WARD,0,4,180),
            attack("踏前斩",LUNGE,PLAIN,8,0,5,100), attack("风卷残云",WAVE,LIFT,23,0,11,380)),
    LEONA(0xffbf58,2,"耀斑","连招使目标虚弱 4 秒。",
            attack("日盾震击",RING,ROOT,0,5,4,95), support("日蚀壁垒",WARD,4,5,190),
            attack("天顶突袭",LUNGE,ROOT,13,0,5,115), attack("日冕耀斑",BLAST,ROOT,23,5,12,410)),
    DIANA(0xb5b5fc,0,"月纹","连招唤起 4 秒伤害吸收 I。",
            attack("弦月斩",FAN,REVEAL,16,0,4,82), support("苍月庇护",WARD,0,5,170),
            attack("月影突袭",LUNGE,PLAIN,12,0,5,110), attack("月落牵引",RING,PULL,0,7,12,395)),
    NAMI(0x6adccc,0,"逐浪","连招为自己及附近 6 格的玩家恢复 2 点生命。",
            attack("浮泡水牢",BLAST,LIFT,15,2,4,115), support("回潮",MEND,6,4,155),
            attack("潮汐灵珠",CHAIN,CHILL,17,4,4,105), attack("怒潮",WAVE,LIFT,27,0,10,420)),
    SONA(0x78bee9,2,"和声","连招为附近 6 格的玩家施加 4 秒伤害吸收 I。",
            attack("双弦共鸣",CHAIN,PLAIN,17,5,4,90), support("静谧回音",MEND,7,5,175),
            attack("迅捷变奏",FAN,SWIFT,14,0,3,88), attack("终章震音",WAVE,ROOT,22,0,10,395)),
    VI(0xf59cb5,0,"爆破护盾","连招给予 4 秒抗性提升 I。",
            attack("强能冲拳",LUNGE,PUSH,9,0,5,105), support("引擎超频",HASTE,0,5,150),
            attack("透体拳",WAVE,PLAIN,8,0,5,100), attack("重拳落地",BLAST,LIFT,14,4,13,400)),
    ORNN(0xef995e,2,"回火","连招给予 8 秒防火。",
            attack("地脉裂隙",LINE,CHILL,14,0,5,110), attack("风箱吐息",FAN,BURN,10,0,4,135),
            attack("锻炉震击",RING,PUSH,0,6,5,135), attack("熔岩奔流",WAVE,LIFT,25,0,13,425)),
    ZYRA(0xa7d174,2,"荆棘之种","连招使目标中毒 4 秒。",
            attack("棘芽爆绽",BLAST,PLAIN,18,3,4,105), support("花露复苏",MEND,4,3,145),
            attack("缠绕藤蔓",LINE,ROOT,16,0,4,125), attack("绞杀花园",BLAST,LIFT,20,5,11,410)),
    THRESH(0x65ddab,0,"缚魂","连招为自己恢复 3 点生命。",
            attack("夺魂钩",BOLT,PULL,17,0,4,120), support("魂灯庇护",WARD,7,4,170),
            attack("厄运横扫",FAN,PUSH,10,0,5,95), attack("幽牢",RING,ROOT,0,7,12,410)),
    EZREAL(0xe4c982,2,"咒能脉冲","连招使自己的 Q 冷却缩短 2 秒。",
            attack("秘术射击",BOLT,PLAIN,21,0,5,78), support("遗迹步法",HASTE,0,4,145),
            attack("奥术跃击",LUNGE,REVEAL,13,0,4,115), attack("精准弧光",LINE,PLAIN,36,0,13,410));

    enum Form { BOLT, LINE, WAVE, FAN, RING, BLAST, CHAIN, LUNGE, WARD, MEND, HASTE }
    enum Impact { PLAIN, ROOT, CHILL, LIFT, PULL, PUSH, BURN, SWIFT, REVEAL }

    record Move(Form form, Impact impact, int range, int radius, Champion.Skill skill) {}

    final DustParticleOptions dust;
    final int color, opener;
    final String passive, passiveText;
    final Move[] moves;

    FieldKit(int color, int opener, String passive, String passiveText, Move... moves) {
        this.color=color;
        this.dust=new DustParticleOptions(new Vector3f((color>>16)/255f, (color>>8&255)/255f, (color&255)/255f),1);
        this.opener=opener;
        this.passive=passive;
        this.passiveText=passiveText;
        this.moves=moves;
    }

    String trial() {
        return "用 "+key(opener)+"「"+moves[opener].skill.name()+"」命中试炼灵，6 秒内用 "
                +key(2-opener)+"「"+moves[2-opener].skill.name()+"」命中同一个目标。";
    }

    private static String key(int slot) { return slot==0 ? "Q" : "E"; }
    Champion.Skill[] skills() { return Arrays.stream(moves).map(Move::skill).toArray(Champion.Skill[]::new); }

    private static Move support(String name, Form form, int radius, int power, int cooldown) {
        String who=radius==0 ? "自己" : "自己与 "+radius+" 格内的友方玩家";
        String effect=switch(form) {
            case MEND -> "恢复生命";
            case WARD -> "获得伤害吸收 I 和抗性提升 I";
            case HASTE -> "获得速度 II";
            default -> throw new IllegalArgumentException("Invalid support form "+form);
        };
        return new Move(form,PLAIN,0,radius,new Champion.Skill(name,who+effect+"。",power,1,cooldown,7,
                form==MEND ? "点治疗" : "秒持续时间"));
    }

    private static Move attack(String name, Form form, Impact impact, int range, int radius, int power, int cooldown) {
        String reach=switch(form) {
            case BOLT -> "击中准星 "+range+" 格内的首个目标";
            case LINE,WAVE -> "沿"+(form==WAVE?"宽阔波面":"直线")+"贯穿 "+range+" 格内的目标";
            case FAN -> "向前方 "+range+" 格射出扇形攻击，每个目标只受一次伤害";
            case RING -> "命中自身周围 "+radius+" 格内的目标";
            case BLAST -> "在 "+range+" 格内的瞄准点引爆，波及周围 "+radius+" 格";
            case CHAIN -> "命中 "+range+" 格内的目标，再向附近 "+radius+" 格的目标弹射，最多三次命中";
            case LUNGE -> "击中 "+range+" 格内的目标并向其突进，最多 3 格";
            default -> throw new IllegalArgumentException("Invalid attack form "+form);
        };
        String suffix=switch(impact) {
            case PLAIN -> "";
            case ROOT -> "并束缚 1.5 秒";
            case CHILL -> "并减速 3 秒";
            case LIFT -> "并将目标击起";
            case PULL -> "并将目标拉近";
            case PUSH -> "并将目标推开";
            case BURN -> "并点燃 3 秒";
            case SWIFT -> "，命中后自身加速 3 秒";
            case REVEAL -> "并使目标发光 5 秒";
        };
        return new Move(form,impact,range,radius,new Champion.Skill(name,reach+suffix+"。",power,
                cooldown>=350?2:1,cooldown,cooldown>=350?25:6,"伤害"));
    }
}
