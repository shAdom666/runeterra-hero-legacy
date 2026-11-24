package local.runeterra;

/** Orders are part of the save format: Q, W, E, R, passive. */
enum Art {
    Q("Q", "欺诈宝珠", "掷出魂玉后侧移，可以改变它的回程路线。", "折返", "再按一次施放键，让飞出的宝珠提前返回。",
            "凝魂", "去程、回程命中同一目标时，回程额外造成 3 点伤害。",
            "灵爆", "每次施放，回程首次命中去程未击中的敌人时，对周围 3 格的其他敌人造成 3 点伤害。",
            "一次施放中，去程命中一只试炼灵，回程命中另一只。",
            "让宝珠来回命中同一只移动的精英试炼灵，完成 3 次。",
            "守住魂灯，一次施放的回程穿过两只靠近魂灯的试炼灵。",
            "限时 45 秒，四次让宝珠来回命中移动的精英试炼灵。", 1,3,1,4),
    W("W", "妖异狐火", "三团狐火优先追击敌人，先打被你魅惑的敌人。附近只有动物时也会锁定。", "踏火", "施放狐火时获得 2 秒速度 I。",
            "猎焰", "同一轮三团狐火全中同一敌人，第三团额外造成 3 点伤害。",
            "散华", "每轮第一团命中时，向 3 格内其他敌人溅射 2 点伤害。",
            "让同一轮的三团狐火全部命中敌人，完成 2 轮。",
            "让同一轮三团狐火命中同一敌人，完成 3 轮。",
            "让同一轮狐火击中至少两名不同敌人，完成 3 轮。",
            "限时 90 秒，完成 5 轮三团全部命中的狐火。", 2,3,3,5),
    E("E", "魅惑妖术", "对最先命中的敌人或动物造成伤害，并魅惑它，使其停止攻击、向你靠近。", "惑心涟漪", "宝珠命中被你魅惑的目标，会令其周围 3 格的其他敌人缓慢 II，持续 2 秒。",
            "倾心", "魅惑妖术的持续时间从 3 秒延长到 4 秒。",
            "余音", "每枚宝珠首次在回程命中被魅惑的目标时，魅惑附近另一名敌人 1.5 秒。",
            "先魅惑敌人，再用宝珠命中它，完成 3 次。",
            "让宝珠往返都命中同一名被魅惑的敌人，完成 4 次。",
            "在另一名敌人距目标 3 格内时，用宝珠命中被魅惑的目标，完成 3 次。",
            "限时 90 秒，完成 6 次魅惑后宝珠双段命中。", 3,4,3,6),
    R("R", "灵魄突袭", "向移动方向突进。灵弹优先追击落点附近的敌人，附近只有动物时也会锁定。", "灵火留痕", "突进起点留下 3 秒灵火，首名触碰的敌人受到 3 点伤害。",
            "汲灵", "留痕命中敌人时，为你回复 2 点生命。",
            "燎原", "留痕命中时，对 3 格内的其他敌人造成 3 点伤害。",
            "用突袭灵弹命中敌人 3 次。",
            "在同一轮突袭中，让三段灵弹全部命中，完成 2 轮。",
            "在同一轮突袭中用灵弹命中两名不同敌人，完成 2 轮。",
            "限时 100 秒，完成 3 轮三段灵弹全部命中。", 3,2,2,3),
    P("被动", "摄魂夺魄", "击败敌对生物可收集魂魄，积满后自动回复生命。", "盈魂", "触发回复时若有过量治疗，获得 6 秒伤害吸收 I。",
            "汲魄", "每 7 次击杀就能触发一次摄魂夺魄。",
            "回春", "每次触发摄魂夺魄，还会获得 4 秒生命恢复 II。",
            "以任意方式亲手击败 9 个敌对生物。",
            "亲手击败 4 种不同的敌对生物。",
            "连续击败 7 个敌对生物，中途受到敌人伤害会重新计数。",
            "限时 100 秒，亲手击败 12 个敌对生物。", 9,4,7,12);

    static final Art[] ALL = values();
    static final int[] START = {1,0,1,0};
    static final int[] TIER_LEVEL = {6,12,12,16};
    static final String[] NODES = {"一阶","二阶 A","二阶 B","宗师"};
    final String key, title, description;
    final String[] names, effects, tasks;
    final int[] goals;

    Art(String key, String title, String description, String first, String baseEffect,
        String a, String effectA, String b, String effectB, String t0, String t1, String t2, String t3,
        int g0,int g1,int g2,int g3) {
        this.key=key; this.title=title; this.description=description;
        names=new String[]{first,a,b}; effects=new String[]{baseEffect,effectA,effectB};
        tasks=new String[]{t0,t1,t2,t3}; goals=new int[]{g0,g1,g2,g3};
    }

    int maxRank() { return this == P ? 1 : this == R ? 3 : 5; }
    int gate(int rank) { return this == R ? 6 + 5*(rank-1) : 2*rank-1; }
    int cooldown(int rank) {
        return switch (this) {
            case Q -> 80; case W -> 120; case E -> 160-10*(rank-1);
            case R -> 480-40*(rank-1); case P -> 0;
        };
    }
    float damage(int rank) {
        return switch (this) {
            case Q -> 3+rank; case W -> 2+.5f*rank; case E -> 2; case R -> 4; case P -> 0;
        };
    }
    String stats(int rank,int evolution) {
        if (rank == 0) return "未学习";
        String cd = "冷却 " + num(cooldown(rank)/20f) + " 秒";
        return switch (this) {
            case Q -> "每段 " + num(damage(rank)) + " 伤害"+(evolution==2 ? " · 双中 +3" : "")+" · " + cd;
            case W -> "3 团 × " + num(damage(rank)) + " 伤害"+(evolution==2 ? " · 集火 +3" : "")+" · 7 格 · " + cd;
            case E -> "2 伤害 · 魅惑 "+(evolution==2 ? 4 : 3)+" 秒 · " + cd;
            case R -> "每段 6 格 / 4 伤害 · 8 秒内 3 段 · " + cd;
            case P -> "每 "+(evolution==2 ? 7 : 9)+" 次击杀回复 5 点生命";
        };
    }
    private static String num(float n) { return n==(int)n ? Integer.toString((int)n) : Float.toString(n); }
    static int cost(int pick) { return pick == 0 ? 0 : pick == 1 ? 1 : 2; }
    int bit(int node) { return 1 << (ordinal()*4 + node); }
}
