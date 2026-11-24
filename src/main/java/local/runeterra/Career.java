package local.runeterra;

import java.util.Arrays;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;

@EventBusSubscriber(modid="runeterra")
final class Career {
    static final int MAX_LEVEL=18;
    static final int OPEN=0, RANK=1, EVOLVE=2, RESET_RANKS=3, RESET_EVOS=4,
            SAVE=5, LOAD=6, CHALLENGE=7, COMMISSION=8, LEAVE=9, REFRESH=10;
    private static final String KEY="RuneterraAhriCareer";

    private static CompoundTag create(ServerPlayer p, boolean legacy) {
        CompoundTag d=new CompoundTag();
        d.putInt("Level",legacy ? 6 : 2);
        d.putIntArray("Ranks",legacy ? new int[]{1,1,1,1} : Art.START.clone());
        d.putIntArray("Picks",new int[5]);
        Trial.data(p).put(KEY,d);
        return d;
    }

    static void graduate(ServerPlayer p) { create(p,false); }
    static CompoundTag data(ServerPlayer p) {
        CompoundTag persisted=Trial.data(p);
        if (!persisted.contains(KEY,10) && Trial.learned(p)) return create(p,true);
        return persisted.getCompound(KEY);
    }
    static int rank(ServerPlayer p, Art art) {
        if (Trial.isTraining(p)) return 1;
        if (!Trial.learned(p)) return 0;
        return art==Art.P ? 1 : data(p).getIntArray("Ranks")[art.ordinal()];
    }
    static int pick(ServerPlayer p, Art art) {
        return Trial.learned(p) ? data(p).getIntArray("Picks")[art.ordinal()] : 0;
    }
    static int needXp(int level) { return 100+50*(level-2); }
    static int normalFree(CompoundTag d) {
        return d.getInt("Level")-Arrays.stream(d.getIntArray("Ranks")).sum();
    }
    static boolean known(int blueprints, Art art, int node) {
        return (blueprints & art.bit(node))!=0;
    }
    static int earned(int blueprints) {
        int tiers=0;
        for (Art art:Art.ALL) for (int n=0;n<4;n++)
            if (known(blueprints,art,n)) tiers |= 1 << (n==0 ? 0 : n==3 ? 2 : 1);
        return Integer.bitCount(tiers);
    }
    static int evoFree(CompoundTag d) {
        return earned(d.getInt("Blueprints"))-Arrays.stream(d.getIntArray("Picks")).map(Art::cost).sum();
    }
    static long now(ServerPlayer p) { return p.serverLevel().getGameTime(); }
    static boolean locked(CompoundTag d,long now) { return now<d.getLong("CombatUntil"); }

    static void xp(ServerPlayer p, int amount) {
        CompoundTag d=data(p);
        int previous=d.getInt("Level"),level=previous;
        if (level>=MAX_LEVEL) return;
        int xp=d.getInt("XP")+amount;
        while (level<MAX_LEVEL && xp>=needXp(level)) { xp-=needXp(level); level++; }
        d.putInt("XP",level==MAX_LEVEL ? 0 : xp);
        d.putInt("Level",level);
        if (level>previous) tell(p,"阿狸传承升至 "+level+" 级，获得 "+(level-previous)+" 个技能点。");
    }
    static boolean hostile(ServerPlayer p, LivingEntity mob) {
        return mob instanceof Enemy && !(mob instanceof TrialWisp) && !p.isAlliedTo(mob);
    }
    static void kill(ServerPlayer p, LivingEntity enemy) {
        CompoundTag d=data(p);
        xp(p,10);
        if (d.getBoolean("Patrol")) d.putInt("PatrolKills",Math.min(6,d.getInt("PatrolKills")+1));
        Mastery.kill(p,enemy);
        Network.profile(p,0);
    }
    @SubscribeEvent public static void melee(LivingDamageEvent.Pre e) {
        if (e.getSource().getEntity() instanceof ServerPlayer p) {
            Champion h=ChampionRoster.active(p);
            if (h!=Champion.AHRI) ChampionSkills.melee(e,p,h);
        }
    }
    @SubscribeEvent public static void damage(LivingDamageEvent.Post e) {
        if (e.getNewDamage()<=0) return;
        var attacker=e.getSource().getEntity();
        if (attacker instanceof ServerPlayer p &&
                (hostile(p,e.getEntity()) || (e.getEntity() instanceof ServerPlayer other && other!=p && !p.isAlliedTo(other)))) {
            ChampionRoster.combat(p);
            if (ChampionRoster.active(p)==Champion.AHRI && Trial.learned(p)) data(p).putLong("CombatUntil",now(p)+200);
        }
        if (e.getEntity() instanceof ServerPlayer p && attacker instanceof LivingEntity enemy &&
                (hostile(p,enemy) || (enemy instanceof ServerPlayer && enemy!=p && !p.isAlliedTo(enemy)))) {
            ChampionRoster.combat(p);
            if (ChampionRoster.active(p)==Champion.AHRI && Trial.learned(p)) {
                data(p).putLong("CombatUntil",now(p)+200); Mastery.hurt(p);
            }
        }
    }
    static boolean nearMentor(ServerPlayer p) {
        return !p.serverLevel().getEntitiesOfClass(AhriMentor.class,p.getBoundingBox().inflate(7),
                a -> a.isAlive() && p.distanceToSqr(a)<=49 && p.hasLineOfSight(a)).isEmpty();
    }
    static void tell(ServerPlayer p,String text) { p.sendSystemMessage(Component.literal(text)); }
    static void action(ServerPlayer p,int op,int arg,int choice) {
        if (op>=ChampionRoster.OPEN) { ChampionRoster.action(p,op,arg,choice); return; }
        if (op==OPEN || op==REFRESH) { Network.profile(p,op==OPEN ? 1 : 0); return; }
        if (ChampionRoster.active(p)!=Champion.AHRI) return;
        if (!Trial.learned(p) || !p.isAlive() || p.isSpectator()) return;
        CompoundTag d=data(p);
        Art art=arg>=0 && arg<Art.ALL.length ? Art.ALL[arg] : null;
        String message;
        boolean changesBranch=op==EVOLVE && art!=null && choice>=1 && choice<=3 &&
                Art.cost(choice)<=Art.cost(d.getIntArray("Picks")[arg]);
        if ((op==RESET_RANKS || op==RESET_EVOS || op==LOAD || changesBranch) && locked(d,now(p))) {
            message="战斗中，脱战 10 秒后可以调整配点。";
        } else {
            message=switch(op) {
                case RANK -> increase(d,art);
                case EVOLVE -> evolve(d,art,choice);
                case RESET_RANKS -> {
                    int[] picks=d.getIntArray("Picks").clone();
                    for (int i=0;i<4;i++) if (Art.START[i]==0) picks[i]=0;
                    d.putIntArray("Ranks",Art.START.clone());
                    d.putIntArray("Picks",picks);
                    yield "已退还基础配点，未学习技能的进化点也已退回。";
                }
                case RESET_EVOS -> { d.putIntArray("Picks",new int[5]); yield "已退还全部进化点。"; }
                case SAVE,LOAD -> preset(d,op,arg);
                case CHALLENGE -> nearMentor(p) ? Mastery.start(p,art,choice) : "请在阿狸身边领取挑战。";
                case COMMISSION -> nearMentor(p) ? commission(p,d) : "请回到阿狸身边接取或交付巡林委托。";
                case LEAVE -> Mastery.abandon(p);
                default -> "";
            };
        }
        if (!message.isEmpty()) p.displayClientMessage(Component.literal(message),true);
        Network.profile(p,0,message);
        if (op==RANK || op==RESET_RANKS || op==LOAD) AhriSkills.sync(p);
    }

    private static String increase(CompoundTag d,Art art) {
        if (art==null || art==Art.P) return "被动随传承自动获得。";
        int[] ranks=d.getIntArray("Ranks").clone();
        int next=ranks[art.ordinal()]+1;
        if (next>art.maxRank()) return "技能已满级。";
        if (d.getInt("Level")<art.gate(next)) return "需要职业 "+art.gate(next)+" 级。";
        if (normalFree(d)<1) return "需要 1 个基础技能点。";
        ranks[art.ordinal()]=next;
        d.putIntArray("Ranks",ranks);
        return art.title+"已升至 "+next+" 级。";
    }
    private static String evolve(CompoundTag d,Art art,int pick) {
        if (art==null || pick<1 || pick>3) return "";
        int slot=art.ordinal();
        if (art!=Art.P && d.getIntArray("Ranks")[slot]==0) return "请先学习这个基础技能。";
        if (!known(d.getInt("Blueprints"),art,pick-1)) return "请先完成相应的导师挑战。";
        int[] picks=d.getIntArray("Picks").clone();
        if (pick>1 && picks[slot]==0) return "请先投入一阶进化点。";
        if (Art.cost(pick)-Art.cost(picks[slot])>evoFree(d)) return "可用进化点不足。";
        picks[slot]=pick;
        d.putIntArray("Picks",picks);
        return "已启用「"+art.names[pick-1]+"」。";
    }
    private static String preset(CompoundTag d,int op,int index) {
        if (index<0 || index>1) return "";
        String key="Build"+index;
        if (op==SAVE) {
            CompoundTag build=new CompoundTag();
            build.putIntArray("Ranks",d.getIntArray("Ranks").clone());
            build.putIntArray("Picks",d.getIntArray("Picks").clone());
            d.put(key,build);
            return "已保存当前配点。";
        }
        if (!d.contains(key,10)) return "这个预设还是空的。";
        var build=d.getCompound(key);
        int[] ranks=build.getIntArray("Ranks"), picks=build.getIntArray("Picks");
        if (!valid(d,ranks,picks)) return "当前等级、点数或蓝图不足以使用此预设。";
        d.putIntArray("Ranks",ranks.clone());
        d.putIntArray("Picks",picks.clone());
        return "已应用预设。";
    }
    private static boolean valid(CompoundTag d,int[] ranks,int[] picks) {
        if (ranks.length!=4 || picks.length!=5) return false;
        int level=d.getInt("Level"), bp=d.getInt("Blueprints"), spent=0, evolutions=0;
        for (Art art:Art.ALL) {
            int i=art.ordinal(), r=art==Art.P ? 1 : ranks[i], k=picks[i];
            if (art!=Art.P) {
                if (r<Art.START[i] || r>art.maxRank() || (r>0 && art.gate(r)>level)) return false;
                spent+=r;
            }
            if (k<0 || k>3 || (k>0 && (r==0 || !known(bp,art,0) || !known(bp,art,k-1)))) return false;
            evolutions+=Art.cost(k);
        }
        return spent<=level && evolutions<=earned(bp);
    }
    private static String commission(ServerPlayer p,CompoundTag d) {
        if (!d.getBoolean("Patrol")) {
            d.putBoolean("Patrol",true); d.putInt("PatrolKills",0);
            return "巡林途中亲手击败 6 个敌对生物，再来找阿狸领取报酬。";
        }
        if (d.getInt("PatrolKills")<6) return "巡林进度 "+d.getInt("PatrolKills")+" / 6。";
        d.remove("Patrol"); d.remove("PatrolKills"); xp(p,60);
        return "巡林完成，获得 60 职业经验。" + WaystoneRewards.completePatrol(p,d);
    }
}
