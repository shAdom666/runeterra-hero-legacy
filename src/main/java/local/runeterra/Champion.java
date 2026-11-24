package local.runeterra;

/** The numbers here are the Minecraft adaptation. Durations and cooldowns use server ticks. */
public enum Champion {
    AHRI("ahri","阿狸","九尾妖狐","魅惑试炼灵，再让宝珠的去程与回程穿过它。","摄魂夺魄","击败敌对生物收集魂魄，积满后恢复生命。",0xb99ae5),
    LUX("lux","拉克丝","光辉女郎","用 Q 束缚自己的试炼灵，瞄准它按 E 布下光区，在束缚结束前再按一次 E 引爆。",
            "光芒四射","Q、E 给目标留下 5 秒光印。普攻或 R 引爆光印，额外造成 3 点伤害。",0xffdb81,
            new Skill("光之束缚","光束最多束缚沿途两个目标，持续 2 秒。",4,1,110,6,"伤害"),
            new Skill("曲光屏障","给自己以及前方 12 格光路上的玩家施加 4 点伤害吸收。",4,1,145,8,"秒护盾"),
            new Skill("透光奇点","瞄准目标或地面放置光区，减速半径 3.5 格内的目标，2 秒后爆炸。再次施放可提前引爆。",5,1,135,6,"爆炸伤害"),
            new Skill("终极闪光","射出 30 格穿透光束，击中沿途所有目标并引爆光印。",12,3,440,35,"伤害")),
    ASHE("ashe","艾希","寒冰射手","先用 W 的扇形冰箭减速自己的试炼灵，再用 Q 的连射命中它。",
            "冰霜射击","普攻和伤害技能会使目标缓慢 3 秒。",0x83ddfa,
            new Skill("射手的专注","沿准星方向连续射出三支冰箭，每支都能施加冰霜。",2,0.5f,95,5,"每箭伤害"),
            new Skill("万箭齐发","朝前方扇形射出七支冰箭，同一目标每轮受到一次伤害。",4,1,125,6,"伤害"),
            new Skill("鹰击长空","放出鹰灵侦察瞄准位置，显现半径 8 格内的敌对生物。",5,1,200,10,"秒显形"),
            new Skill("魔法水晶箭","水晶箭最远飞行 36 格，冻结首个目标。命中距离越远，冻结越久，附近目标承受一半伤害。",9,2,410,30,"伤害")),
    GAREN("garen","盖伦","德玛西亚之力","用 Q 强化后亲手普攻击中自己的试炼灵，然后靠近它，用 E 的剑刃命中。",
            "坚韧","脱战 10 秒后，每 2 秒恢复 1 点生命。",0xe6b964,
            new Skill("致命打击","解除缓慢并加速，4 秒内的下一次近战普攻造成额外伤害。",4,1,110,6,"强化伤害"),
            new Skill("勇气","获得抗性提升 I 和 4 点伤害吸收。",3,0.5f,185,9,"秒防护"),
            new Skill("审判","以自己为中心旋转 6 次，可边走边攻击，剑刃半径 3 格。",1.5f,0.5f,155,7,"每段伤害"),
            new Skill("德玛西亚正义","审判准星 6 格内的目标，追加其已损失生命的 20%，追加伤害至多 12 点。",8,2,425,30,"基础伤害")),
    YASUO("yasuo","亚索","疾风剑豪",FieldKit.YASUO),
    LEONA("leona","蕾欧娜","曙光女神",FieldKit.LEONA),
    DIANA("diana","戴安娜","皎月女神",FieldKit.DIANA),
    NAMI("nami","娜美","唤潮鲛姬",FieldKit.NAMI),
    SONA("sona","娑娜","琴瑟仙女",FieldKit.SONA),
    VI("vi","蔚","皮城执法官",FieldKit.VI),
    ORNN("ornn","奥恩","山隐之焰",FieldKit.ORNN),
    ZYRA("zyra","婕拉","荆棘之兴",FieldKit.ZYRA),
    THRESH("thresh","锤石","魂锁典狱长",FieldKit.THRESH),
    EZREAL("ezreal","伊泽瑞尔","探险家",FieldKit.EZREAL);

    public static final Champion[] ALL=values();
    static final String[] SLOTS={"Q","W","E","R"};
    public final String id, title, epithet, trial, passive, passiveText;
    public final int color;
    final Skill[] skills;
    final FieldKit kit;

    Champion(String id,String title,String epithet,String trial,String passive,String passiveText,int color,Skill... skills) {
        this.id=id; this.title=title; this.epithet=epithet; this.trial=trial;
        this.passive=passive; this.passiveText=passiveText; this.color=color; this.skills=skills; this.kit=null;
    }
    Champion(String id,String title,String epithet,FieldKit kit) {
        this.id=id; this.title=title; this.epithet=epithet; this.trial=kit.trial(); this.color=kit.color;
        this.passive=kit.passive; this.passiveText=kit.passiveText; this.skills=kit.skills(); this.kit=kit;
    }
    static Champion byId(String id) {
        for (Champion hero:ALL) if (hero.id.equals(id)) return hero;
        return AHRI;
    }
    int[] startingRanks() { return this==ASHE ? new int[]{1,1,0,0} : Art.START.clone(); }

    String challenge(int tier) {
        if (kit!=null) return switch(tier) {
            case 0 -> "对敌对生物完成一次入门连招";
            case 1 -> "同一次施法命中两名敌对生物";
            default -> "用 R 的直接伤害击败敌对生物";
        };
        return switch(this) {
            case LUX -> switch(tier) { case 0 -> "在束缚期间用 E 爆炸命中敌人"; case 1 -> "一次 R 贯穿至少两名敌人"; default -> "用 R 引爆敌人的光印"; };
            case ASHE -> switch(tier) { case 0 -> "对已被减速的敌人打出 Q 连射"; case 1 -> "一次 W 击中至少两名敌人"; default -> "从至少 12 格外用 R 击中敌人"; };
            case GAREN -> switch(tier) { case 0 -> "用 Q 强化普攻命中敌人"; case 1 -> "一轮 E 击中至少两名敌人"; default -> "用 R 击败敌人"; };
            default -> "";
        };
    }
    record Skill(String name,String description,float base,float growth,int cooldown,int reduction,String unit) {
        float power(int rank,int pick) { return (base+growth*(rank-1))*(pick==2 ? 1.25f : 1); }
        int cooldown(int rank,int pick) {
            return Math.round((cooldown-reduction*(rank-1))*(pick==3 ? .65f : pick>0 ? .85f : 1));
        }
        String stats(int rank,int pick) {
            if (rank==0) return "尚未学习";
            return number(power(rank,pick))+" "+unit+"   ·   冷却 "+number(cooldown(rank,pick)/20f)+" 秒";
        }
        private static String number(float n) { return java.math.BigDecimal.valueOf(Math.round(n*100)/100d).stripTrailingZeros().toPlainString(); }
    }
}
