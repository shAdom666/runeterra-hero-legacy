package local.runeterra;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

final class FieldSkills {
    private FieldSkills() {}

    static boolean cast(ServerPlayer player,Champion hero,int slot,float power,ChampionSkills.Effects effects,long now) {
        FieldKit kit=hero.kit;
        FieldKit.Move move=kit.moves[slot];
        switch(move.form()) {
            case WARD,MEND,HASTE -> {
                support(player,kit,move,power);
                return false;
            }
            default -> {}
        }
        int enemies=0;
        boolean combo=false, enemyCombo=false, finisher=false;
        for (LivingEntity mob : targets(player,kit,move)) {
            boolean enemy=Career.hostile(player,mob);
            if (!ChampionSkills.hit(player,mob,power)) continue;
            if (enemy) enemies++;
            if (slot==3 && enemy && !mob.isAlive()) finisher=true;
            ChampionSkills.Mark mark=effects.mark(mob);
            if (slot==kit.opener) mark.lesson=now+120;
            if (slot==2-kit.opener && now<mark.lesson) {
                mark.lesson=0;
                if (!combo && ChampionRoster.stage(player,hero)==ChampionRoster.LEARNED) passive(player,hero,mob);
                ChampionRoster.passTrial(player,mob);
                combo=true;
                enemyCombo|=enemy;
            }
            if (mob.isAlive()) impact(player,mob,move.impact());
        }
        if (enemyCombo) ChampionRoster.credit(player,hero,0);
        if (enemies>=2) ChampionRoster.credit(player,hero,1);
        if (finisher) ChampionRoster.credit(player,hero,2);
        return combo;
    }

    private static Set<LivingEntity> targets(ServerPlayer player,FieldKit kit,FieldKit.Move move) {
        Set<LivingEntity> found=new LinkedHashSet<>();
        Vec3 dir=player.getLookAngle();
        if (move.form()==FieldKit.Form.RING) {
            Vec3 center=player.position().add(0,1,0);
            ChampionSkills.ring(player,center,move.radius(),kit.dust);
            found.addAll(ChampionSkills.around(player,center,move.radius()));
            return found;
        }
        if (move.form()==FieldKit.Form.FAN) {
            for (int i=-2;i<=2;i++) {
                var ray=ChampionSkills.shoot(player,dir.yRot(.14f*i),move.range(),.38,kit.dust,1);
                for (var contact:ray.hits()) found.add(contact.mob());
            }
            return found;
        }
        boolean wave=move.form()==FieldKit.Form.WAVE;
        boolean piercing=wave || move.form()==FieldKit.Form.LINE;
        var ray=ChampionSkills.shoot(player,dir,move.range(),wave?1.2:.34,kit.dust,piercing?Integer.MAX_VALUE:1);
        for (var contact:ray.hits()) found.add(contact.mob());
        LivingEntity first=ray.hits().isEmpty()?null:ray.hits().getFirst().mob();
        switch(move.form()) {
            case BLAST -> {
                Vec3 center=first==null?ray.end().subtract(dir.scale(.18)):first.getBoundingBox().getCenter();
                ChampionSkills.ring(player,center,move.radius(),kit.dust);
                found.addAll(ChampionSkills.around(player,center,move.radius()));
            }
            case CHAIN -> {
                LivingEntity last=first;
                while (last!=null && found.size()<3) {
                    Vec3 from=last.getBoundingBox().getCenter();
                    last=ChampionSkills.around(player,from,move.radius()).stream().filter(e->!found.contains(e))
                            .min(Comparator.comparingDouble(e->e.distanceToSqr(from))).orElse(null);
                    if (last!=null) {
                        AhriFlights.trail(player.serverLevel(),kit.dust,from,last.getBoundingBox().getCenter());
                        found.add(last);
                    }
                }
            }
            case LUNGE -> { if (first!=null) advance(player,first); }
            default -> {}
        }
        return found;
    }

    private static void advance(ServerPlayer player,LivingEntity target) {
        Vec3 difference=target.position().subtract(player.position()).multiply(1,0,1);
        Vec3 direction=difference.normalize();
        double limit=Math.min(3,difference.length()-1.3);
        var level=player.serverLevel();
        Vec3 dest=player.position();
        for(double distance=.25;distance<=limit;distance+=.25) {
            Vec3 delta=direction.scale(distance), next=player.position().add(delta);
            var box=player.getBoundingBox().move(delta);
            var floor=BlockPos.containing(next.add(0,-.1,0));
            if (!level.hasChunkAt(floor) || !level.getWorldBorder().isWithinBounds(box)
                    || !level.noCollision(player,box) || level.containsAnyLiquid(box)
                    || !level.getBlockState(floor).isFaceSturdy(level,floor,Direction.UP)) break;
            dest=next;
        }
        if (dest.distanceToSqr(player.position())>.01) player.teleportTo(dest.x,dest.y,dest.z);
    }

    private static List<ServerPlayer> allies(ServerPlayer player,int radius) {
        List<ServerPlayer> team=new ArrayList<>();
        team.add(player);
        if (radius>0) team.addAll(player.serverLevel().getEntitiesOfClass(ServerPlayer.class,
                player.getBoundingBox().inflate(radius),p->p!=player && p.isAlive() && !p.isSpectator()
                        && (player.isAlliedTo(p) || player.getTeam()==null && p.getTeam()==null)
                        && player.distanceToSqr(p)<=radius*radius && player.hasLineOfSight(p)));
        return team;
    }

    private static void support(ServerPlayer player,FieldKit kit,FieldKit.Move move,float power) {
        ChampionSkills.ring(player,player.position().add(0,.25,0),Math.max(1,move.radius()),kit.dust);
        int ticks=Math.round(power*20);
        for (var ally:allies(player,move.radius())) {
            switch(move.form()) {
                case WARD -> {
                    ally.addEffect(new MobEffectInstance(MobEffects.ABSORPTION,ticks,0));
                    ally.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE,ticks,0));
                }
                case MEND -> ally.heal(power);
                case HASTE -> ally.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED,ticks,1));
                default -> {}
            }
        }
    }

    private static void impact(ServerPlayer player,LivingEntity mob,FieldKit.Impact effect) {
        if (effect==FieldKit.Impact.SWIFT) player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED,60,0));
        if (mob instanceof TrialWisp) return;
        switch(effect) {
            case ROOT -> ChampionSkills.slow(mob,30,7);
            case CHILL -> ChampionSkills.slow(mob,60,1);
            case REVEAL -> mob.addEffect(new MobEffectInstance(MobEffects.GLOWING,100,0));
            case BURN -> mob.igniteForSeconds(3);
            case LIFT -> mob.push(0,.58,0);
            case PUSH,PULL -> {
                Vec3 delta=mob.position().subtract(player.position()).multiply(1,0,1).normalize()
                        .scale(effect==FieldKit.Impact.PUSH?.85:-.85);
                mob.push(delta.x,.18,delta.z);
            }
            default -> {}
        }
    }

    private static void passive(ServerPlayer p,Champion hero,LivingEntity target) {
        switch(hero) {
            case YASUO -> p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED,60,1));
            case LEONA -> target.addEffect(new MobEffectInstance(MobEffects.WEAKNESS,80,0));
            case DIANA -> p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION,80,0));
            case NAMI -> allies(p,6).forEach(ally->ally.heal(2));
            case SONA -> allies(p,6).forEach(ally->ally.addEffect(new MobEffectInstance(MobEffects.ABSORPTION,80,0)));
            case VI -> p.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE,80,0));
            case ORNN -> p.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE,160,0));
            case ZYRA -> target.addEffect(new MobEffectInstance(MobEffects.POISON,80,0));
            case THRESH -> p.heal(3);
            default -> {} // Ezreal's cooldown refund is applied after the triggering spell enters cooldown.
        }
    }
}
