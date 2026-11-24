package local.runeterra;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.UUID;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/** Short-lived, server-ticked spell paths. Particles are sent to nearby clients by the level. */
final class AhriFlights {
    static final DustParticleOptions SPIRIT = new DustParticleOptions(new Vector3f(.16F,.84F,1F), 1F);
    private static final DustParticleOptions VIOLET = new DustParticleOptions(new Vector3f(.74F,.38F,1F), .85F);
    private static final DustParticleOptions ROSE = new DustParticleOptions(new Vector3f(1F,.28F,.62F), 1.15F);

    interface Spell {
        /** True when this spell has finished. */
        boolean tick(ServerPlayer caster);
    }

    static void trail(ServerLevel level, ParticleOptions particle, Vec3 from, Vec3 to) {
        int samples = Math.max(1, (int)Math.ceil(from.distanceTo(to) * 2));
        for (int i = 1; i <= samples; i++) {
            Vec3 p = from.lerp(to, (double)i / samples);
            level.sendParticles(particle, p.x, p.y, p.z, 2, .045, .045, .045, .008);
        }
    }

    private static HitResult clip(ServerPlayer caster, Vec3 a, Vec3 b) {
        return caster.level().clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, caster));
    }

    private static List<LivingEntity> targets(ServerPlayer p, Vec3 a, Vec3 b, double radius) {
        AABB path = new AABB(a, b).inflate(radius);
        return p.serverLevel().getEntitiesOfClass(LivingEntity.class, path, e -> AhriSkills.target(p,e));
    }

    private static Vec3 contact(LivingEntity entity, Vec3 a, Vec3 b, double radius) {
        AABB box = entity.getBoundingBox().inflate(radius);
        return box.contains(a) ? a : box.clip(a,b).orElse(null);
    }

    static LivingEntity nearest(ServerPlayer p, Vec3 origin, double radius) {
        LivingEntity best = null;
        int bestPriority = Integer.MAX_VALUE;
        double bestDistance = Double.POSITIVE_INFINITY;
        for (LivingEntity entity : targets(p, origin, origin, radius)) {
            Vec3 point = entity.getBoundingBox().getCenter();
            double distance = origin.distanceToSqr(point);
            if (distance > radius * radius || clip(p, origin, point).getType() != HitResult.Type.MISS) continue;
            // Prefer enemies and trial wisps over wildlife, then charm, then distance.
            int priority = (entity instanceof Enemy ? 0 : 2) + (AhriSkills.charmedBy(p,entity) ? 0 : 1);
            if (priority < bestPriority || (priority == bestPriority && distance < bestDistance)) {
                bestPriority = priority;
                bestDistance = distance;
                best = entity;
            }
        }
        return best;
    }

    private static List<LivingEntity> neighbors(ServerPlayer p,LivingEntity center) {
        Vec3 from=center.getBoundingBox().getCenter();
        return targets(p,from,from,3).stream().filter(e->e!=center && e.getBoundingBox().getCenter().distanceToSqr(from)<=9
                && clip(p,from,e.getBoundingBox().getCenter()).getType()==HitResult.Type.MISS).toList();
    }
    private static void splash(ServerPlayer p,LivingEntity center,float damage) {
        for (LivingEntity other:neighbors(p,center)) AhriSkills.hit(p,other,damage);
        Vec3 at=center.getBoundingBox().getCenter();
        p.serverLevel().sendParticles(VIOLET,at.x,at.y,at.z,12,.65,.3,.65,.05);
    }

    static final class Orb implements Spell {
        private Vec3 position;
        private final Vec3 heading;
        private final HashSet<UUID> outwardHits = new HashSet<>(), returnHits = new HashSet<>(), combo = new HashSet<>();
        private int ticks;
        private final int evolution, charmEvolution;
        private final float damage;
        private boolean returning, exploded, echoed, credited;

        Orb(ServerPlayer p) {
            position = p.getEyePosition();
            heading = p.getLookAngle().normalize();
            evolution=Career.pick(p,Art.Q);
            charmEvolution=Career.pick(p,Art.E);
            damage=Art.Q.damage(Career.rank(p,Art.Q));
        }

        boolean recall() {
            if (returning || evolution==0) return false;
            returning=true;
            return true;
        }
        @Override public boolean tick(ServerPlayer p) {
            if (++ticks > 60) return true;
            Vec3 hand = p.getEyePosition();
            double distance = position.distanceTo(hand);
            Vec3 step = returning ? hand.subtract(position).normalize().scale(Math.min(1.6,distance)) : heading.scale(1.3);
            Vec3 end = position.add(step);
            HitResult wall = clip(p,position,end);
            boolean blocked = wall.getType() != HitResult.Type.MISS;
            if (blocked) {
                double allowed = Math.max(0, position.distanceTo(wall.getLocation()) - .05);
                end = position.add(step.normalize().scale(allowed));
            }
            var hits = returning ? returnHits : outwardHits;
            for (LivingEntity e : targets(p,position,end,.32)) {
                UUID id = e.getUUID();
                if (hits.contains(id) || contact(e,position,end,.32) == null) continue;
                boolean charmed = AhriSkills.charmedBy(p,e);
                boolean damaged = AhriSkills.hit(p,e,damage+(returning && evolution==2 && outwardHits.contains(id) ? 3 : 0));
                // Trial targets may deliberately absorb hits without losing health.
                if (damaged || Trial.isTarget(p,e)) {
                    hits.add(id);
                    if (!returning && charmed) combo.add(id);
                    if (returning && evolution==3 && !outwardHits.contains(id) && !exploded) {
                        exploded=true; splash(p,e,3);
                    }
                    if (charmed) {
                        var nearby=neighbors(p,e);
                        if (charmEvolution>0) for (LivingEntity other:nearby)
                            other.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN,40,1));
                        if (returning && charmEvolution==3 && !echoed) {
                            for (LivingEntity other:nearby) if (other instanceof Mob mob) {
                                AhriSkills.charm(p,mob,30); echoed=true; break;
                            }
                        }
                        if (!credited) credited=Mastery.orb(p,e,returning,outwardHits,returnHits,combo.contains(id),true,
                                nearby.stream().anyMatch(other -> Career.hostile(p,other)));
                    } else if (!credited) {
                        credited=Mastery.orb(p,e,returning,outwardHits,returnHits,false,false,false);
                    }
                    if (returning && combo.contains(id) && charmed) Trial.combo(p,e);
                }
            }
            trail(p.serverLevel(), returning ? VIOLET : SPIRIT, position,end);
            p.serverLevel().sendParticles(ParticleTypes.END_ROD, end.x,end.y,end.z, 1,.05,.05,.05,0);
            position = end;
            if (returning) return distance <= 1.6 || blocked;
            if (ticks >= 12 || blocked) returning = true;
            return false;
        }
    }

    static final class Heart implements Spell {
        private Vec3 position;
        private final Vec3 step;
        private int ticks;
        private final int duration;

        Heart(ServerPlayer p) {
            position = p.getEyePosition();
            step = p.getLookAngle().normalize().scale(1.12);
            duration=Career.pick(p,Art.E)==2 ? 80 : 60;
        }

        @Override public boolean tick(ServerPlayer p) {
            HitResult wall = clip(p,position,position.add(step));
            Vec3 end = wall.getLocation();
            Mob first = null;
            double firstDistance = Double.POSITIVE_INFINITY;
            Vec3 firstContact = end;
            for (LivingEntity e : targets(p,position,end,.27)) {
                if (!(e instanceof Mob mob)) continue;
                Vec3 touch = contact(e,position,end,.27);
                if (touch == null) continue;
                double d = touch.distanceToSqr(position);
                if (d < firstDistance) {
                    first = mob;
                    firstDistance = d;
                    firstContact = touch;
                }
            }
            trail(p.serverLevel(),ROSE,position,firstContact);
            if (first != null) {
                if (AhriSkills.hit(p,first,Art.E.damage(1)) || Trial.isTarget(p,first)) {
                    AhriSkills.charm(p,first,duration);
                    p.serverLevel().sendParticles(ParticleTypes.HEART,first.getX(),first.getY(.85),first.getZ(),
                            5,.22,.14,.22,0);
                }
                return true;
            }
            position = end;
            return wall.getType() != HitResult.Type.MISS || ++ticks >= 14;
        }
    }

    static final class FoxFire implements Spell {
        private final List<Bolt> bolts = new ArrayList<>(3);
        private final float damage;
        private final Volley volley;
        private int released;
        private int ticks;

        FoxFire(int rank,int evolution) { damage=Art.W.damage(rank); volley=new Volley(Art.W,evolution); }

        @Override public boolean tick(ServerPlayer p) {
            ticks++;
            for (int i = released; i < 3 && ticks <= 90; i++) {
                double angle = ticks * .19 + Math.PI*2*i/3;
                Vec3 position = p.position().add(Math.cos(angle)*.85,1.15 + .2*Math.sin(angle),Math.sin(angle)*.85);
                p.serverLevel().sendParticles(ParticleTypes.SOUL_FIRE_FLAME,position.x,position.y,position.z,1,0,0,0,0);
                if (i == released && ticks % 5 == 0) {
                    LivingEntity chosen = nearest(p,position,7);
                    if (chosen != null) {
                        bolts.add(new Bolt(position,chosen,damage,volley));
                        released++;
                        break;
                    }
                }
            }
            bolts.removeIf(b -> b.tick(p));
            return (released == 3 || ticks > 90) && bolts.isEmpty();
        }
    }

    static final class Volley {
        private final Art art;
        private final int evolution;
        private final HashSet<UUID> victims=new HashSet<>();
        private int hits;
        private int enemyHits;
        private int distinctEnemies;
        Volley(Art art,int evolution) { this.art=art; this.evolution=evolution; }
        void impact(ServerPlayer p,LivingEntity e,float damage) {
            boolean sameThree=hits==2 && victims.size()==1 && victims.contains(e.getUUID());
            if (!AhriSkills.hit(p,e,damage+(art==Art.W && evolution==2 && sameThree ? 3 : 0))) return;
            hits++;
            boolean fresh=victims.add(e.getUUID());
            if (art==Art.W && evolution==3 && hits==1) splash(p,e,2);
            if (Career.hostile(p,e)) {
                if (fresh) distinctEnemies++;
                enemyHits++;
                Mastery.volley(p,art,enemyHits,distinctEnemies,fresh);
            }
        }
    }
    static final class Ember implements Spell {
        private final Vec3 origin;
        private final int evolution;
        private int ticks;
        Ember(Vec3 origin,int evolution) { this.origin=origin; this.evolution=evolution; }
        @Override public boolean tick(ServerPlayer p) {
            if (++ticks%4!=0) return false;
            p.serverLevel().sendParticles(ParticleTypes.SOUL_FIRE_FLAME,origin.x,origin.y,origin.z,3,.28,.12,.28,.01);
            LivingEntity target=nearest(p,origin,1.65);
            if (target!=null && AhriSkills.hit(p,target,3)) {
                if (evolution==2) p.heal(2);
                if (evolution==3) splash(p,target,3);
                return true;
            }
            return ticks>=60;
        }
    }
    static final class Bolt implements Spell {
        private Vec3 position;
        private final UUID target;
        private final float damage;
        private final Volley volley;
        private int ticks;

        Bolt(Vec3 origin,LivingEntity target,float damage,Volley volley) {
            position = origin;
            this.target = target.getUUID();
            this.damage = damage;
            this.volley=volley;
        }

        @Override public boolean tick(ServerPlayer p) {
            if (++ticks > 24 || !(p.serverLevel().getEntity(target) instanceof LivingEntity entity)
                    || !AhriSkills.target(p,entity)) return true;
            Vec3 aim = entity.getBoundingBox().getCenter().subtract(position);
            Vec3 end = position.add(aim.normalize().scale(Math.min(.95,aim.length())));
            HitResult wall = clip(p,position,end);
            Vec3 touch = contact(entity,position,wall.getLocation(),.12);
            trail(p.serverLevel(),VIOLET,position,touch == null ? wall.getLocation() : touch);
            if (touch != null) {
                volley.impact(p,entity,damage);
                return true;
            }
            position = end;
            return wall.getType() != HitResult.Type.MISS;
        }
    }
}
