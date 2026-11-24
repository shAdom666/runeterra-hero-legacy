package local.runeterra;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.ambient.AmbientCreature;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.WaterAnimal;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

@EventBusSubscriber(modid = "runeterra")
public final class AhriSkills {
    private static final String STATE = "runeterra_ahri_spells";
    private static final String[] READY = {"Q", "W", "E", "R"};
    private static final int RECAST_WINDOW = 160;
    private static final Map<ServerPlayer, List<AhriFlights.Spell>> FLIGHTS = new WeakHashMap<>();
    private static final Map<ServerPlayer, AhriFlights.Volley> RUSHES = new WeakHashMap<>();
    private record Charm(UUID caster, long end) {}
    private static final Map<Mob, Charm> CHARMS = new WeakHashMap<>();
    private static final ResourceKey<DamageType> MAGIC = ResourceKey.create(Registries.DAMAGE_TYPE,
            ResourceLocation.fromNamespaceAndPath("runeterra", "ahri_magic"));

    private AhriSkills() {}

    private static CompoundTag state(ServerPlayer player) {
        CompoundTag data = player.getPersistentData();
        if (!data.contains(Player.PERSISTED_NBT_TAG)) data.put(Player.PERSISTED_NBT_TAG, new CompoundTag());
        CompoundTag persisted = data.getCompound(Player.PERSISTED_NBT_TAG);
        if (!persisted.contains(STATE)) persisted.put(STATE, new CompoundTag());
        return persisted.getCompound(STATE);
    }

    private static long time(ServerPlayer player) { return player.serverLevel().getGameTime(); }

    private static int rushRemaining(CompoundTag data, long now) {
        if (now < data.getLong("RushWindow")) return data.getInt("RushCount");
        return now >= data.getLong("R") ? 3 : 0;
    }

    public static void sync(ServerPlayer player) {
        Champion hero=ChampionRoster.active(player);
        if (hero!=Champion.AHRI) { ChampionSkills.sync(player,hero); return; }
        boolean active = Trial.canCast(player);
        long[] ends = new long[4];
        int charges = 0;
        if (active) {
            CompoundTag data = state(player);
            for (int i = 0; i < ends.length; i++) ends[i] = data.getLong(READY[i]);
            charges = rushRemaining(data, time(player));
            if (charges > 0) ends[3] = data.getLong("RushNext");
        }
        Network.sync(player, active, ends, charges);
    }

    public static void cast(ServerPlayer player, int slot) { cast(player, slot, 0, 0); }

    public static void cast(ServerPlayer player, int slot, int forward, int left) {
        Champion hero=ChampionRoster.active(player);
        if (hero!=Champion.AHRI) { ChampionSkills.cast(player,hero,slot); return; }
        if (slot < 0 || slot >= 4 || !player.isAlive() || player.isSpectator() || player.isSleeping()
                || !Trial.canCast(player)) return;
        Art art=Art.ALL[slot];
        int rank=Career.rank(player,art);
        if (rank==0) {
            player.displayClientMessage(Component.literal("尚未学习"+art.title+"，请打开职业面板分配技能点。"),true);
            return;
        }
        int evolution=Career.pick(player,art);
        long now = time(player);
        CompoundTag data = state(player);
        if (slot == 3) {
            int charges = rushRemaining(data, now);
            if (charges == 0 || now < data.getLong("RushNext") || player.isPassenger()) return;
            // Training is a local practice encounter. Recasts cannot carry temporary
            // mobility outside it, or anywhere after the wisp has been dismissed.
            if (Trial.isTraining(player) && player.serverLevel().getEntitiesOfClass(TrialWisp.class,
                    player.getBoundingBox().inflate(8), w -> Trial.isTarget(player,w)
                            && player.distanceToSqr(w) <= 64 && player.hasLineOfSight(w)).isEmpty()) {
                player.displayClientMessage(Component.literal("临时突袭只能在自己的试炼灵附近施放。"), true);
                return;
            }
            var volley=charges==3 ? new AhriFlights.Volley(Art.R,0) :
                    RUSHES.getOrDefault(player,new AhriFlights.Volley(Art.R,0));
            if (!dash(player,Integer.signum(forward),Integer.signum(left),volley,evolution)) {
                player.displayClientMessage(Component.literal("前方空间不足，无法突袭。"), true);
                return;
            }
            RUSHES.put(player,volley);
            if (charges == 3) {
                data.putLong("RushWindow", now + RECAST_WINDOW);
                data.putLong("R", now + RECAST_WINDOW + art.cooldown(rank));
            }
            if (charges == 1) {
                data.remove("RushWindow");
                data.putLong("R", now + art.cooldown(rank));
            }
            data.putInt("RushCount", charges - 1);
            data.putLong("RushNext", now + 8);
        } else {
            if (slot==0 && evolution>=1) {
                var spells=FLIGHTS.get(player);
                if (spells!=null) for (var spell:spells)
                    if (spell instanceof AhriFlights.Orb orb && orb.recall()) return;
            }
            if (now < data.getLong(READY[slot])) return;
            AhriFlights.Spell spell = switch (slot) {
                case 0 -> new AhriFlights.Orb(player);
                case 1 -> new AhriFlights.FoxFire(rank,evolution);
                default -> new AhriFlights.Heart(player);
            };
            if (slot==1 && evolution>0)
                player.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED,40,0));
            FLIGHTS.computeIfAbsent(player, ignored -> new ArrayList<>()).add(spell);
            data.putLong(READY[slot], now + art.cooldown(rank));
            sound(player, slot == 2 ? SoundEvents.ALLAY_ITEM_GIVEN : SoundEvents.AMETHYST_BLOCK_CHIME,
                    slot == 0 ? .95F : 1.35F);
        }
        sync(player);
    }

    private static boolean dash(ServerPlayer p,int forward,int left,AhriFlights.Volley volley,int evolution) {
        Vec3 facing = Vec3.directionFromRotation(0, p.getYRot());
        Vec3 direction = forward == 0 && left == 0 ? facing : facing.scale(forward)
                .add(facing.z * left, 0, -facing.x * left).normalize();
        ServerLevel level = p.serverLevel();
        Vec3 start = p.position();
        Vec3 offset = Vec3.ZERO;
        // Sweep the whole player, including thin collision shapes, in sub-block increments.
        for (int step = 1; step <= 24; step++) {
            Vec3 next = direction.scale(step * .25);
            AABB bounds = p.getBoundingBox().move(next);
            if (!level.hasChunkAt(BlockPos.containing(start.add(next))) || !level.getWorldBorder().isWithinBounds(bounds)
                    || !level.noCollision(p, bounds)) break;
            offset = next;
        }
        if (offset.lengthSqr() < .25) return false;
        Vec3 destination = start.add(offset);
        AhriFlights.trail(level, AhriFlights.SPIRIT, start.add(0,.8,0), destination.add(0,.8,0));
        p.teleportTo(destination.x, destination.y, destination.z);
        sound(p, SoundEvents.ENDERMAN_TELEPORT, 1.45F);
        if (evolution>0) FLIGHTS.computeIfAbsent(p,ignored->new ArrayList<>())
                .add(new AhriFlights.Ember(start.add(0,.55,0),evolution));
        LivingEntity target = AhriFlights.nearest(p, destination.add(0,1,0), 7);
        if (target != null) FLIGHTS.computeIfAbsent(p, ignored -> new ArrayList<>())
                .add(new AhriFlights.Bolt(p.getEyePosition(),target,Art.R.damage(1),volley));
        return true;
    }

    static boolean target(ServerPlayer player, LivingEntity entity) {
        if (entity instanceof TrialWisp)
            return entity.isAlive() && !entity.isRemoved() && !player.isAlliedTo(entity)
                    && (Trial.isTarget(player, entity) || Mastery.owns(player, entity));
        return normalTarget(player,entity,!Trial.isTraining(player));
    }
    static boolean normalTarget(ServerPlayer player,LivingEntity entity,boolean allowEnemies) {
        if (!entity.isAlive() || entity.isRemoved() || entity.isSpectator() || player.isAlliedTo(entity) || entity instanceof TrialWisp) return false;
        if (entity instanceof OwnableEntity owned && owned.getOwnerUUID() != null) return false;
        if (entity instanceof Enemy) return allowEnemies;
        return entity instanceof Animal || entity instanceof WaterAnimal || entity instanceof AmbientCreature;
    }

    static boolean hit(ServerPlayer p, LivingEntity target, float damage) {
        if (Mastery.owns(p,target)) return true;
        var holder = p.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(MAGIC);
        return target.hurt(new DamageSource(holder, p), damage);
    }

    static void charm(ServerPlayer caster,Mob mob,int duration) {
        CHARMS.put(mob, new Charm(caster.getUUID(), time(caster) + duration));
        mob.setTarget(null);
        mob.getNavigation().stop();
    }

    private static Charm currentCharm(LivingEntity entity) {
        if (entity.level().isClientSide || !(entity instanceof Mob mob)) return null;
        Charm charm = CHARMS.get(mob);
        if (charm != null && charm.end <= mob.level().getGameTime()) {
            CHARMS.remove(mob);
            return null;
        }
        return charm;
    }

    static boolean charmedBy(ServerPlayer caster, LivingEntity entity) {
        Charm charm = currentCharm(entity);
        return charm != null && charm.caster.equals(caster.getUUID());
    }

    private static void sound(ServerPlayer p, SoundEvent sound, float pitch) {
        p.serverLevel().playSound(null, p.blockPosition(), sound, SoundSource.PLAYERS, .65F, pitch);
    }

    @SubscribeEvent
    public static void onTarget(LivingChangeTargetEvent event) {
        if (event.getNewAboutToBeSetTarget() != null && currentCharm(event.getEntity()) != null)
            event.setNewAboutToBeSetTarget(null);
    }

    @SubscribeEvent
    public static void onDamage(LivingIncomingDamageEvent event) {
        ChampionSkills.preserveMeleeWindow(event);
        if (event.getSource().getEntity() instanceof Mob attacker && currentCharm(attacker) != null)
            event.setCanceled(true);
    }

    @SubscribeEvent
    public static void onMobTick(EntityTickEvent.Post event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob.level() instanceof ServerLevel level)) return;
        Charm charm = currentCharm(mob);
        if (charm == null) return;
        if (!(level.getPlayerByUUID(charm.caster) instanceof ServerPlayer owner) || !owner.isAlive()
                || ChampionRoster.active(owner)!=Champion.AHRI || !Trial.canCast(owner)) {
            CHARMS.remove(mob);
            return;
        }
        mob.getLookControl().setLookAt(owner, 30, 30);
        if (mob instanceof TrialWisp) {
            // The practice target holds its marked spot so aiming twice remains
            // reproducible even with Vex flight acceleration and a low ceiling.
            mob.getNavigation().stop();
            mob.getMoveControl().setWantedPosition(mob.getX(), mob.getY(), mob.getZ(), 0);
            mob.setDeltaMovement(Vec3.ZERO);
        } else if (mob.distanceToSqr(owner) > 4) {
            if (mob.tickCount % 5 == 0) mob.getNavigation().moveTo(owner, .85);
            mob.getMoveControl().setWantedPosition(owner.getX(), owner.getY(), owner.getZ(), .85);
        } else {
            mob.getNavigation().stop();
            mob.getMoveControl().setWantedPosition(mob.getX(), mob.getY(), mob.getZ(), 0);
        }
        if (mob.tickCount % 9 == 0) level.sendParticles(ParticleTypes.HEART, mob.getX(),
                mob.getY(.9), mob.getZ(), 1, .12, .08, .12, 0);
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof ServerPlayer dead) clear(dead);
        if (!(event.getSource().getEntity() instanceof ServerPlayer p) || !Career.hostile(p,event.getEntity())) return;
        Champion hero=ChampionRoster.active(p);
        if (hero!=Champion.AHRI) { ChampionRoster.kill(p,hero); return; }
        if (!Trial.learned(p)) return;
        Career.kill(p,event.getEntity());
        CompoundTag data = state(p);
        int evolution=Career.pick(p,Art.P), limit=evolution==2 ? 7 : 9;
        int count = data.getInt("Essence") + 1;
        data.putInt("Essence",count>=limit ? 0 : count);
        if (count >= limit) {
            if (evolution>0 && p.getHealth()+5>p.getMaxHealth())
                p.addEffect(new MobEffectInstance(MobEffects.ABSORPTION,120,0));
            if (evolution==3) p.addEffect(new MobEffectInstance(MobEffects.REGENERATION,80,1));
            p.heal(5);
            p.serverLevel().sendParticles(ParticleTypes.HAPPY_VILLAGER, p.getX(), p.getY(0.6),
                    p.getZ(), 15, .35, .4, .35, .1);
            p.displayClientMessage(Component.literal("摄魂夺魄 · 生命恢复"), true);
        }
    }

    @SubscribeEvent
    public static void onTick(LevelTickEvent.Post event) {
        if (event.getLevel() instanceof ServerLevel level && level.tickRateManager().runsNormally()) {
            for (ServerPlayer player : level.players()) tickSpells(player);
        }
    }

    private static void tickSpells(ServerPlayer p) {
        Champion hero=ChampionRoster.active(p);
        if (hero!=Champion.AHRI) { ChampionSkills.tick(p,hero); return; }
        Mastery.tick(p);
        var flights = FLIGHTS.get(p);
        if (flights != null) {
            if (p.isAlive() && Trial.canCast(p)) flights.removeIf(spell -> spell.tick(p));
            else flights.clear();
            if (flights.isEmpty()) FLIGHTS.remove(p);
        }
        if (Trial.canCast(p)) {
            CompoundTag data = state(p);
            long now = time(p);
            if (data.contains("RushWindow") && now >= data.getLong("RushWindow")) {
                data.remove("RushWindow");
                sync(p);
            } else if (data.getLong("R") == now) sync(p);
        }
    }

    @SubscribeEvent public static void login(PlayerEvent.PlayerLoggedInEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) { Mastery.restore(p); sync(p); Network.profile(p,0); }
    }
    @SubscribeEvent public static void respawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) { Mastery.restore(p); sync(p); Network.profile(p,0); }
    }
    @SubscribeEvent public static void logout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) clear(p);
    }
    @SubscribeEvent public static void changedDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer p) {
            clear(p);
            Mastery.restore(p);
            sync(p);
            Network.profile(p,0);
        }
    }
    static void clearCasts(ServerPlayer p) {
        ChampionSkills.clear(p);
        FLIGHTS.remove(p);
        RUSHES.remove(p);
    }
    private static void clear(ServerPlayer p) {
        clearCasts(p);
        Mastery.detach(p);
    }
}
