package local.runeterra;

import java.util.Arrays;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

final class ChampionRoster {
    static final int OPEN=11,SUMMON=12,EQUIP=13,RANK=14,EVOLVE=15,RESET=16,CHALLENGE=17;
    static final int PRACTICE=1,REPORT=2,LEARNED=3;
    static final int[] LEVELS={6,12,16}, GOALS={2,3,4};
    private static final String ACTIVE="RuneterraActiveHero",COMBAT="RuneterraHeroCombatUntil",WISP="PracticeWisp";
    private ChampionRoster() {}

    static Champion active(ServerPlayer p) { return Champion.byId(Trial.data(p).getString(ACTIVE)); }
    private static String key(Champion hero) { return "RuneterraChampion_"+hero.id; }
    static CompoundTag data(ServerPlayer p,Champion hero) { return Trial.data(p).getCompound(key(hero)); }
    static int stage(ServerPlayer p,Champion h) {
        return h==Champion.AHRI ? Trial.data(p).getInt("RuneterraAhriStage") : data(p,h).getInt("Stage");
    }
    static long combatUntil(ServerPlayer p) {
        return Math.max(Trial.data(p).getLong(COMBAT),Trial.data(p).getCompound("RuneterraAhriCareer").getLong("CombatUntil"));
    }
    static void combat(ServerPlayer p) { Trial.data(p).putLong(COMBAT,Career.now(p)+200); }
    static boolean equip(ServerPlayer p,Champion hero) {
        if (!p.isAlive() || p.isSpectator()) return false;
        if (active(p)==hero) return true;
        if (combatUntil(p)>Career.now(p)) {
            p.displayClientMessage(Component.literal("脱战 10 秒后可切换传承。"),true); return false;
        }
        AhriSkills.clearCasts(p);
        Trial.data(p).putString(ACTIVE,hero.id);
        if (hero==Champion.AHRI) Mastery.restore(p);
        AhriSkills.sync(p);
        Network.profile(p,0);
        return true;
    }
    static boolean isTarget(ServerPlayer p,LivingEntity e) {
        if (!(e instanceof TrialWisp w) || !p.getUUID().equals(w.student)) return false;
        Champion h=active(p);
        if (h==Champion.AHRI) return false;
        var d=data(p,h);
        return d.getInt("Stage")==PRACTICE && d.hasUUID(WISP) && d.getUUID(WISP).equals(w.getUUID());
    }
    static void passTrial(ServerPlayer p,LivingEntity target) {
        if (!isTarget(p,target)) return;
        Champion h=active(p);
        var d=data(p,h); d.putInt("Stage",REPORT); d.remove(WISP);
        target.discard();
        Career.tell(p,"试炼达成！回到"+h.title+"身边，右键领取永久传承。");
        AhriSkills.sync(p); Network.profile(p,0);
    }
    static void interact(ServerPlayer p,ChampionMentor mentor) {
        Champion h=mentor.champion;
        if (active(p)!=h && combatUntil(p)>Career.now(p)) { equip(p,h); return; }
        if (!p.isAlive() || p.isSpectator()) return;
        var d=data(p,h);
        int stage=d.getInt("Stage");
        if (stage==0 || stage==PRACTICE) {
            if (!Trial.placeWisp(p,p.serverLevel(),d,WISP)) {
                Career.tell(p,"转向前方有约五格空地的方向，再与"+h.title+"交谈。"); return;
            }
            var w=(TrialWisp)p.serverLevel().getEntity(d.getUUID(WISP));
            w.setNoAi(true);
            w.setCustomName(Component.literal(h.title+"的试炼灵"));
            d.putInt("Stage",PRACTICE);
            Trial.data(p).put(key(h),d);
            equip(p,h);
            Career.tell(p,h.title+"："+h.trial);
        } else if (stage==REPORT) {
            d.putInt("Stage",LEARNED); d.putInt("Level",2);
            d.putIntArray("Ranks",h.startingRanks()); d.putIntArray("Picks",new int[4]);
            equip(p,h);
            p.serverLevel().playSound(null,mentor.blockPosition(),SoundEvents.PLAYER_LEVELUP,SoundSource.PLAYERS,.8f,1);
            Career.tell(p,"学成「"+h.epithet+"」传承。击败敌对生物获得职业经验，每升一级获得一个技能点。");
        } else equip(p,h);
        AhriSkills.sync(p); Network.profile(p,stage==PRACTICE || stage==0 ? 0 : 1);
    }
    static int rank(ServerPlayer p,Champion h,int slot) {
        var d=data(p,h);
        return switch(d.getInt("Stage")) {
            case PRACTICE,REPORT -> h.startingRanks()[slot];
            case LEARNED -> d.getIntArray("Ranks")[slot];
            default -> 0;
        };
    }
    static int pick(CompoundTag d,int slot) {
        return d.getInt("Stage")==LEARNED ? d.getIntArray("Picks")[slot] : 0;
    }
    static void kill(ServerPlayer p,Champion h) {
        var d=data(p,h);
        if (d.getInt("Stage")!=LEARNED || d.getInt("Level")>=Career.MAX_LEVEL) return;
        int lvl=d.getInt("Level"), xp=d.getInt("XP")+10;
        if (xp>=Career.needXp(lvl)) {
            xp-=Career.needXp(lvl); lvl++;
            d.putInt("Level",lvl); Career.tell(p,h.title+"传承升至 "+lvl+" 级，技能点 +1。");
        }
        d.putInt("XP",lvl>=Career.MAX_LEVEL ? 0 : xp); Network.profile(p,0);
    }
    static void credit(ServerPlayer p,Champion h,int tier) {
        var d=data(p,h);
        if (d.getInt("Stage")!=LEARNED || !d.getBoolean("Challenge") || d.getInt("Stars")!=tier) return;
        int count=d.getInt("Progress")+1;
        if (count>=GOALS[tier]) {
            d.putInt("Stars",tier+1); d.remove("Challenge"); d.remove("Progress");
            Career.tell(p,h.title+"：专精挑战完成，进化点 +1。");
        } else {
            d.putInt("Progress",count);
            p.displayClientMessage(Component.literal("专精挑战  "+count+" / "+GOALS[tier]),true);
        }
        Network.profile(p,0);
    }
    private static ChampionMentor nearby(ServerPlayer p,Champion h,int radius) {
        return p.serverLevel().getNearestEntity(p.serverLevel().getEntitiesOfClass(ChampionMentor.class,
                p.getBoundingBox().inflate(radius),m->m.champion==h && m.isAlive() && p.distanceToSqr(m)<=radius*radius),
                net.minecraft.world.entity.ai.targeting.TargetingConditions.forNonCombat().ignoreLineOfSight().ignoreInvisibilityTesting(),
                p,p.getX(),p.getY(),p.getZ());
    }
    private static String summon(ServerPlayer p,Champion h) {
        if (h==Champion.AHRI) return "唤灵符可用纸、红色染料和青金石无序合成，对地面使用可召来阿狸。";
        var existing=nearby(p,h,24);
        if (existing!=null) {
            var pos=existing.blockPosition();
            return h.title+"就在附近（"+pos.getX()+"，"+pos.getY()+"，"+pos.getZ()+"），右键与导师交谈。";
        }
        var level=p.serverLevel();
        var mentor=Runeterra.mentorType(h).create(level);
        if (mentor==null) return "导师暂时无法出现。";
        Vec3 ahead=Vec3.directionFromRotation(0,p.getYRot());
        for (double turn:new double[]{0,.65,-.65,1.35,-1.35,Math.PI}) {
            var base=BlockPos.containing(p.position().add(ahead.yRot((float)turn).scale(3)));
            for (int dy:new int[]{0,1,-1,-2}) {
                var at=base.above(dy); var floor=at.below();
                if (!level.hasChunkAt(at) || !level.getBlockState(floor).isFaceSturdy(level,floor,Direction.UP)) continue;
                mentor.moveTo(at.getX()+.5,at.getY(),at.getZ()+.5,p.getYRot()+180,0);
                if (!level.getWorldBorder().isWithinBounds(mentor.getBoundingBox()) || !level.noCollision(mentor)
                        || level.containsAnyLiquid(mentor.getBoundingBox()) || !p.hasLineOfSight(mentor)
                        || !level.getEntitiesOfClass(LivingEntity.class,mentor.getBoundingBox().inflate(.18,0,.18),
                                e->e.isAlive() && !e.isSpectator()).isEmpty()) continue;
                if (!level.addFreshEntity(mentor)) return "导师暂时无法出现。";
                level.sendParticles(ParticleTypes.END_ROD,mentor.getX(),mentor.getY()+1,mentor.getZ(),18,.3,.5,.3,.01);
                return h.title+"已到达。关闭面板，右键导师开始试炼。";
            }
        }
        return "身边空间不足，请到平地上再召唤导师。";
    }
    static void snapshot(ServerPlayer p,CompoundTag view,Champion active) {
        view.putString("Hero",active.id);
        int[] stages=new int[Champion.ALL.length];
        for (Champion h:Champion.ALL) stages[h.ordinal()]=stage(p,h);
        view.putIntArray("RosterStages",stages);
        view.putLong("SwitchUntil",combatUntil(p));
        if (active!=Champion.AHRI) {
            view.putBoolean("Near",nearby(p,active,7)!=null);
            if (view.getInt("Stage")!=LEARNED) view.putIntArray("Ranks",active.startingRanks());
        }
    }
    static void action(ServerPlayer p,int op,int arg,int choice) {
        if (!p.isAlive() || p.isSpectator()) return;
        if (op==OPEN) { Network.profile(p,3); return; }
        Champion h=active(p);
        if (op==SUMMON || op==EQUIP) {
            if (arg<0 || arg>=Champion.ALL.length) return;
            Champion selected=Champion.ALL[arg];
            if (op==SUMMON) Network.profile(p,3,summon(p,selected));
            else if (selected!=Champion.AHRI && stage(p,selected)==0)
                Network.profile(p,3,"先与导师交谈，领取入门试炼。");
            else if (equip(p,selected)) Network.profile(p,1,"已切换到"+selected.title+"。");
            else Network.profile(p,3,"脱战 10 秒后可切换。");
            return;
        }
        if (h==Champion.AHRI || stage(p,h)!=LEARNED) return;
        var d=data(p,h); String msg="";
        if (op==CHALLENGE) {
            int tier=d.getInt("Stars");
            if (tier>=3) msg="三项专精挑战均已完成。";
            else if (d.getBoolean("Challenge")) msg="当前目标："+h.challenge(tier)+"。";
            else if (nearby(p,h,7)==null) msg="请到"+h.title+"身边接取挑战。";
            else if (d.getInt("Level")<LEVELS[tier]) msg="需要职业 "+LEVELS[tier]+" 级。";
            else { d.putBoolean("Challenge",true); d.putInt("Progress",0); msg="挑战已接取："+h.challenge(tier)+"。"; }
        } else if (op==RESET) {
            if (combatUntil(p)>Career.now(p)) msg="脱战后可以重置配点。";
            else { d.putIntArray("Ranks",h.startingRanks()); d.putIntArray("Picks",new int[4]); msg="已退还基础和进化配点。"; }
        } else if (arg>=0 && arg<4) {
            var art=Art.ALL[arg]; int[] ranks=d.getIntArray("Ranks").clone(), picks=d.getIntArray("Picks").clone();
            if (op==RANK) {
                int next=ranks[arg]+1;
                if (next>art.maxRank()) msg="技能已满级。";
                else if (d.getInt("Level")<art.gate(next)) msg="需要职业 "+art.gate(next)+" 级。";
                else if (Career.normalFree(d)<1) msg="需要 1 个技能点。";
                else { ranks[arg]=next; d.putIntArray("Ranks",ranks); msg=h.skills[arg].name()+"升至 "+next+" 级。"; }
            } else if (op==EVOLVE && choice>=1 && choice<=3) {
                int cost=Art.cost(choice)-Art.cost(picks[arg]);
                if (ranks[arg]==0 || (choice>1 && picks[arg]==0)) msg="请先学习基础技能并装备一阶。";
                else if (cost<=0 && combatUntil(p)>Career.now(p)) msg="脱战后可调整分支。";
                else if (cost>d.getInt("Stars")-Arrays.stream(picks).map(Art::cost).sum()) msg="可用进化点不足。";
                else { picks[arg]=choice; d.putIntArray("Picks",picks); msg="技能进化已更新。"; }
            }
        }
        AhriSkills.sync(p); Network.profile(p,0,msg);
    }
}
