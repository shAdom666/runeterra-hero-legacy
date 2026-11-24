package local.runeterra;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.Predicate;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import org.joml.Vector3f;

final class ChampionSkills {
    private static final ResourceKey<DamageType> DAMAGE=ResourceKey.create(Registries.DAMAGE_TYPE,
            ResourceLocation.fromNamespaceAndPath("runeterra","champion_skill"));
    private static final DustParticleOptions LIGHT=new DustParticleOptions(new Vector3f(1,.85f,.37f),1);
    private static final DustParticleOptions ICE=new DustParticleOptions(new Vector3f(.3f,.82f,1),1);
    private static final DustParticleOptions STEEL=new DustParticleOptions(new Vector3f(.88f,.83f,.57f),1);
    private static final Map<ServerPlayer,Effects> ACTIVE=new WeakHashMap<>();
    record Contact(LivingEntity mob,Vec3 point) {}
    record Ray(Vec3 end,List<Contact> hits) {}
    private record Zone(Vec3 at,long end,float power) {}
    static final class Mark { long light,bound,frost,volley,struck,lesson; long expires(){return Math.max(lesson,Math.max(Math.max(light,bound),Math.max(frost,struck)));} }
    static final class Effects {
        final Map<UUID,Mark> marks=new HashMap<>();
        final HashSet<UUID> spinEnemies=new HashSet<>();
        Zone zone;
        long flurryAt,spinAt,empoweredUntil;
        int arrows,spins;
        float arrowPower,spinPower,strikePower;
        Mark mark(LivingEntity e){return marks.computeIfAbsent(e.getUUID(),ignored->new Mark());}
    }
    private ChampionSkills() {}
    static void clear(ServerPlayer p) { ACTIVE.remove(p); }
    static void sync(ServerPlayer p,Champion h) {
        var d=ChampionRoster.data(p,h);
        long[] ends=d.getLongArray("Ready");
        Network.sync(p,d.getInt("Stage")!=0,ends.length==4 ? ends : new long[4],0);
    }
    private static boolean target(ServerPlayer p,LivingEntity e) {
        if (e instanceof TrialWisp) return e.isAlive() && ChampionRoster.isTarget(p,e);
        return AhriSkills.normalTarget(p,e,ChampionRoster.stage(p,ChampionRoster.active(p))==ChampionRoster.LEARNED);
    }
    static boolean hit(ServerPlayer p,LivingEntity e,float power) {
        if (ChampionRoster.isTarget(p,e)) return true;
        var type=p.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(DAMAGE);
        return e.hurt(new DamageSource(type,p),power);
    }
    static void preserveMeleeWindow(LivingIncomingDamageEvent e) {
        // A spell must not give its target fresh vanilla immunity to the basic attack that follows it.
        if (e.getSource().is(DAMAGE)) e.getContainer().setPostAttackInvulnerabilityTicks(e.getEntity().invulnerableTime);
    }
    private static Vec3 clip(ServerPlayer p,Vec3 from,Vec3 to) {
        return p.level().clip(new ClipContext(from,to,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p)).getLocation();
    }
    private static Ray ray(ServerPlayer p,Vec3 dir,double length,double spread,Predicate<LivingEntity> eligible) {
        Vec3 eye=p.getEyePosition(), end=clip(p,eye,eye.add(dir.scale(length)));
        var hits=new ArrayList<Contact>();
        for (var mob:p.serverLevel().getEntitiesOfClass(LivingEntity.class,new AABB(eye,end).inflate(spread),eligible)) {
            var box=mob.getBoundingBox().inflate(spread);
            Vec3 contact=box.contains(eye) ? eye : box.clip(eye,end).orElse(null);
            if (contact!=null) hits.add(new Contact(mob,contact));
        }
        hits.sort(Comparator.comparingDouble(c->eye.distanceToSqr(c.point)));
        return new Ray(end,hits);
    }
    static Ray shoot(ServerPlayer p,Vec3 dir,double range,double spread,DustParticleOptions color,int pierce) {
        Ray ray=ray(p,dir,range,spread,e->target(p,e));
        int count=Math.min(pierce,ray.hits.size());
        Vec3 end=count==pierce ? ray.hits.get(count-1).point : ray.end;
        AhriFlights.trail(p.serverLevel(),color,p.getEyePosition(),end);
        return new Ray(end,ray.hits.subList(0,count));
    }
    static List<LivingEntity> around(ServerPlayer p,Vec3 at,double radius) {
        return p.serverLevel().getEntitiesOfClass(LivingEntity.class,AABB.ofSize(at,radius*2,radius*2,radius*2),e->{
            var center=e.getBoundingBox().getCenter();
            return center.distanceToSqr(at)<=radius*radius && target(p,e) &&
                    p.level().clip(new ClipContext(at,center,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p)).getType()==HitResult.Type.MISS;
        });
    }
    static void slow(LivingEntity mob,int ticks,int strength) {
        mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN,ticks,strength));
        if (strength>=5 && mob instanceof Mob m) m.getNavigation().stop();
    }
    private static void shield(LivingEntity e,int ticks) { e.addEffect(new MobEffectInstance(MobEffects.ABSORPTION,ticks,0)); }
    static void ring(ServerPlayer p,Vec3 at,double radius,DustParticleOptions color) {
        for(int i=0;i<18;i++) {
            double angle=i*Math.PI/9;
            p.serverLevel().sendParticles(color,at.x+Math.cos(angle)*radius,at.y,at.z+Math.sin(angle)*radius,1,0,.03,0,0);
        }
    }
    static void cast(ServerPlayer p,Champion hero,int slot) {
        if (slot<0 || slot>=4 || !p.isAlive() || p.isSpectator() || p.isSleeping()) return;
        int rank=ChampionRoster.rank(p,hero,slot);
        if (rank==0) { p.displayClientMessage(net.minecraft.network.chat.Component.literal("此技能尚未学习。"),true); return; }
        var d=ChampionRoster.data(p,hero);
        int pick=ChampionRoster.pick(d,slot);
        long now=Career.now(p);
        Effects fx=ACTIVE.computeIfAbsent(p,unused->new Effects());
        if (hero==Champion.LUX && slot==2 && fx.zone!=null) { burst(p,fx,now); return; }
        long[] ready=d.getLongArray("Ready"); if (ready.length!=4) ready=new long[4];
        if (now<ready[slot]) return;
        var skill=hero.skills[slot]; float power=skill.power(rank,pick);
        boolean combo=false;
        if (hero.kit!=null) {
            combo=FieldSkills.cast(p,hero,slot,power,fx,now);
        } else if (hero==Champion.GAREN && slot==3) {
            var aim=shoot(p,p.getLookAngle(),6,.35,STEEL,1);
            if (aim.hits.isEmpty()) { p.displayClientMessage(net.minecraft.network.chat.Component.literal("瞄准 6 格内的目标再施放。"),true); return; }
            var mob=aim.hits.getFirst().mob;
            float extra=Math.min(12,(mob.getMaxHealth()-mob.getHealth())*.2f);
            if (hit(p,mob,power+extra) && !mob.isAlive() && Career.hostile(p,mob)) ChampionRoster.credit(p,hero,2);
            var pos=mob.getBoundingBox().getCenter();
            AhriFlights.trail(p.serverLevel(),LIGHT,pos.add(0,4,0),pos);
        } else switch(hero) {
            case LUX -> lux(p,slot,power,fx,now);
            case ASHE -> ashe(p,slot,power,fx,now);
            case GAREN -> garen(p,slot,power,fx,now);
            default -> { return; }
        }
        ready[slot]=now+skill.cooldown(rank,pick);
        if (combo && hero==Champion.EZREAL) ready[0]=Math.max(now,ready[0]-40);
        d.putLongArray("Ready",ready);
        p.serverLevel().playSound(null,p.blockPosition(),switch(hero) {
            case ASHE -> SoundEvents.ARROW_SHOOT; case GAREN -> SoundEvents.PLAYER_ATTACK_SWEEP; default -> SoundEvents.AMETHYST_BLOCK_CHIME;
        },SoundSource.PLAYERS,.65f,slot==3 ? .7f : 1.15f);
        sync(p,hero);
    }
    private static void lux(ServerPlayer p,int slot,float power,Effects fx,long now) {
        Vec3 dir=p.getLookAngle();
        switch(slot) {
            case 0 -> {
                for (var contact:shoot(p,dir,18,.28,LIGHT,2).hits) if (hit(p,contact.mob,power)) {
                    var mark=fx.mark(contact.mob); mark.light=now+100; mark.bound=now+40;
                    slow(contact.mob,40,7);
                }
            }
            case 1 -> {
                shield(p,Math.round(power*20));
                var beam=ray(p,dir,12,.85,e->e instanceof Player && e!=p && !e.isSpectator() && e.isAlive());
                AhriFlights.trail(p.serverLevel(),LIGHT,p.getEyePosition(),beam.end);
                for (var c:beam.hits) shield(c.mob,Math.round(power*20));
            }
            case 2 -> {
                var aim=shoot(p,dir,16,.3,LIGHT,1);
                Vec3 at=aim.hits.isEmpty()?aim.end.subtract(dir.scale(.12)):aim.hits.getFirst().mob.getBoundingBox().getCenter();
                fx.zone=new Zone(at,now+40,power); ring(p,at,3.5,LIGHT);
            }
            case 3 -> {
                int enemies=0; boolean marked=false;
                for(var c:shoot(p,dir,30,.58,LIGHT,Integer.MAX_VALUE).hits) {
                    var mark=fx.mark(c.mob); boolean lit=mark.light>now;
                    if (hit(p,c.mob,power+(lit ? 3 : 0))) {
                        mark.light=0;
                        if (Career.hostile(p,c.mob)) { enemies++; marked|=lit; }
                    }
                }
                if(enemies>=2) ChampionRoster.credit(p,Champion.LUX,1);
                if(marked) ChampionRoster.credit(p,Champion.LUX,2);
            }
        }
    }
    private static void burst(ServerPlayer p,Effects fx,long now) {
        var zone=fx.zone; fx.zone=null; boolean qualified=false;
        ring(p,zone.at,3.5,LIGHT);
        p.serverLevel().sendParticles(ParticleTypes.FLASH,zone.at.x,zone.at.y,zone.at.z,1,0,0,0,0);
        for (var mob:around(p,zone.at,3.5)) if (hit(p,mob,zone.power)) {
            var mark=fx.mark(mob); mark.light=now+100;
            if (mark.bound>now) {
                qualified|=Career.hostile(p,mob);
                ChampionRoster.passTrial(p,mob);
            }
        }
        if (qualified) ChampionRoster.credit(p,Champion.LUX,0);
    }
    private static void frost(LivingEntity e,Effects fx,long now) { slow(e,60,0); fx.mark(e).frost=now+60; }
    private static void ashe(ServerPlayer p,int slot,float power,Effects fx,long now) {
        Vec3 dir=p.getLookAngle();
        switch(slot) {
            case 0 -> { fx.arrows=3; fx.arrowPower=power; fx.flurryAt=now; }
            case 1 -> {
                var victims=new HashSet<UUID>(); int enemies=0;
                for (int i=-3;i<=3;i++) for(var c:shoot(p,dir.yRot(i*.115f),16,.17,ICE,1).hits) {
                    if (victims.add(c.mob.getUUID()) && hit(p,c.mob,power)) {
                        frost(c.mob,fx,now); fx.mark(c.mob).volley=now+60; if(Career.hostile(p,c.mob)) enemies++;
                    }
                }
                if (enemies>=2) ChampionRoster.credit(p,Champion.ASHE,1);
            }
            case 2 -> {
                var aim=ray(p,dir,24,.4,e->Career.hostile(p,e));
                var at=aim.hits.isEmpty()?aim.end:aim.hits.getFirst().mob.getBoundingBox().getCenter();
                AhriFlights.trail(p.serverLevel(),ICE,p.getEyePosition(),at); ring(p,at,8,ICE);
                for (var e:p.serverLevel().getEntitiesOfClass(LivingEntity.class,AABB.ofSize(at,16,16,16),
                        m->Career.hostile(p,m) && m.isAlive() && m.getBoundingBox().getCenter().distanceToSqr(at)<=64))
                    e.addEffect(new MobEffectInstance(MobEffects.GLOWING,Math.round(power*20),0));
            }
            case 3 -> {
                var aim=shoot(p,dir,36,.36,ICE,1);
                if (aim.hits.isEmpty()) return;
                var c=aim.hits.getFirst(); var at=c.mob.getBoundingBox().getCenter();
                double distance=p.getEyePosition().distanceTo(c.point);
                if (hit(p,c.mob,power)) {
                    frost(c.mob,fx,now); slow(c.mob,20+Math.min(50,(int)(distance*2)),7);
                    if (distance>=12 && Career.hostile(p,c.mob)) ChampionRoster.credit(p,Champion.ASHE,2);
                }
                for (var e:around(p,at,3)) if(e!=c.mob && hit(p,e,power*.5f)) frost(e,fx,now);
                ring(p,at,3,ICE);
            }
        }
    }
    private static void garen(ServerPlayer p,int slot,float power,Effects fx,long now) {
        switch(slot) {
            case 0 -> {
                fx.empoweredUntil=now+80; fx.strikePower=power; p.removeEffect(MobEffects.MOVEMENT_SLOWDOWN);
                p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED,60,0));
            }
            case 1 -> { int ticks=Math.round(power*20); shield(p,ticks); p.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE,ticks,0)); }
            case 2 -> { fx.spins=6; fx.spinAt=now; fx.spinPower=power; fx.spinEnemies.clear(); }
        }
    }
    static void melee(LivingDamageEvent.Pre event,ServerPlayer p,Champion h) {
        if (h.kit!=null) return;
        if (!event.getSource().is(DamageTypes.PLAYER_ATTACK) || event.getNewDamage()<=0) return;
        var e=event.getEntity();
        if (!target(p,e)) return;
        var fx=ACTIVE.computeIfAbsent(p,k->new Effects()); long now=Career.now(p); var mark=fx.mark(e);
        if (h==Champion.GAREN && fx.empoweredUntil>now) {
            fx.empoweredUntil=0; mark.struck=now+100;
            // A real melee swing should leave the student's target available for the spin.
            event.setNewDamage(ChampionRoster.isTarget(p,e)?0:event.getNewDamage()+fx.strikePower);
            if (Career.hostile(p,e)) ChampionRoster.credit(p,h,0);
        } else if (ChampionRoster.stage(p,h)==ChampionRoster.LEARNED) {
            if (h==Champion.ASHE) frost(e,fx,now);
            if (h==Champion.LUX && mark.light>now) { mark.light=0; event.setNewDamage(event.getNewDamage()+3); }
        }
    }
    static void tick(ServerPlayer p,Champion h) {
        long now=Career.now(p);
        if(h==Champion.GAREN && now%40==0 && p.isAlive() && !p.isSpectator() && p.getHealth()<p.getMaxHealth()
                && ChampionRoster.stage(p,h)==ChampionRoster.LEARNED && now>=ChampionRoster.combatUntil(p)) p.heal(1);
        var fx=ACTIVE.get(p);
        if(fx==null) return;
        if(!p.isAlive() || p.isSpectator()) { clear(p); return; }
        if (fx.zone!=null) {
            if(now>=fx.zone.end) burst(p,fx,now);
            else if(now%8==0) { ring(p,fx.zone.at,3.5,LIGHT); for(var e:around(p,fx.zone.at,3.5)) slow(e,12,1); }
        }
        if(fx.arrows>0 && now>=fx.flurryAt) {
            boolean first=fx.arrows==3; fx.arrows--; fx.flurryAt=now+3;
            for(var c:shoot(p,p.getLookAngle(),20,.22,ICE,1).hits) if(hit(p,c.mob,fx.arrowPower)) {
                if(first && fx.mark(c.mob).frost>now) {
                    if (fx.mark(c.mob).volley>now) ChampionRoster.passTrial(p,c.mob);
                    if (Career.hostile(p,c.mob)) ChampionRoster.credit(p,h,0);
                }
                frost(c.mob,fx,now);
            }
        }
        if(fx.spins>0 && now>=fx.spinAt) {
            fx.spins--; fx.spinAt=now+4;
            var at=p.position().add(0,.9,0); ring(p,at,3,STEEL);
            for(var e:around(p,at,3)) if(hit(p,e,fx.spinPower)) {
                if(fx.mark(e).struck>now) ChampionRoster.passTrial(p,e);
                if(Career.hostile(p,e) && fx.spinEnemies.add(e.getUUID()) && fx.spinEnemies.size()==2)
                    ChampionRoster.credit(p,h,1);
            }
        }
        if(now%40==0) fx.marks.values().removeIf(m->m.expires()<=now);
    }
}
