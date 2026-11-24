package local.runeterra;

import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;

@EventBusSubscriber(modid="runeterra")
public final class Trial {
    private static final int PRACTICE=1, REPORT=2, LEARNED=3;
    private static final String STAGE="RuneterraAhriStage", TARGET="RuneterraPracticeTarget";

    static CompoundTag data(ServerPlayer player) {
        var entityData = player.getPersistentData();
        if (!entityData.contains(Player.PERSISTED_NBT_TAG, 10))
            entityData.put(Player.PERSISTED_NBT_TAG, new CompoundTag());
        return entityData.getCompound(Player.PERSISTED_NBT_TAG);
    }

    public static boolean isTraining(ServerPlayer player) {
        int stage = data(player).getInt(STAGE);
        return stage == PRACTICE || stage == REPORT;
    }

    public static boolean canCast(ServerPlayer player) {
        return data(player).getInt(STAGE) != 0;
    }

    static boolean learned(ServerPlayer player) { return data(player).getInt(STAGE)==LEARNED; }

    public static boolean isTarget(ServerPlayer player, LivingEntity target) {
        var tag = data(player);
        return target instanceof TrialWisp wisp && player.getUUID().equals(wisp.student)
                && tag.getInt(STAGE)==PRACTICE && tag.hasUUID(TARGET) && tag.getUUID(TARGET).equals(wisp.getUUID());
    }

    @SubscribeEvent
    public static void welcome(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        var tag = data(player);
        if (!tag.getBoolean("RuneterraReceivedCharm")) {
            var charm = new ItemStack(Runeterra.CHARM.get());
            if (!player.addItem(charm)) player.drop(charm,false);
            tag.putBoolean("RuneterraReceivedCharm",true);
            player.sendSystemMessage(Component.literal("九尾之约：你收到了唤灵符。在空地上对地面右键，召来导师阿狸。")
                    .withStyle(ChatFormatting.AQUA));
        } else if (isTraining(player)) {
            player.sendSystemMessage(Component.literal("九尾之约：你的试炼进度已保留。右键阿狸即可继续。"));
        }
    }

    public static void interact(ServerPlayer player, AhriMentor mentor) {
        if (!ChampionRoster.equip(player,Champion.AHRI)) return;
        var tag = data(player);
        switch (tag.getInt(STAGE)) {
            case REPORT -> {
                tag.putInt(STAGE, LEARNED);
                Career.graduate(player);
                WaystoneRewards.claimGraduation(player);
                AhriSkills.sync(player);
                Network.profile(player,1);
                player.sendSystemMessage(Component.literal("阿狸：魂玉认得你了。你已学会欺诈宝珠、魅惑妖术和摄魂夺魄。击败敌人或完成巡林委托后，按 ")
                        .append(Component.keybind("key.runeterra.career")).append(" 打开职业面板。").withStyle(ChatFormatting.GOLD));
                player.serverLevel().playSound(null,mentor.blockPosition(),SoundEvents.PLAYER_LEVELUP,SoundSource.PLAYERS,.8f,1.2f);
            }
            case LEARNED -> {
                WaystoneRewards.claimGraduation(player);
                Network.profile(player,2);
            }
            default -> {
                var level = player.serverLevel();
                if (!placeWisp(player,level,tag,TARGET)) {
                    player.sendSystemMessage(Component.literal("阿狸：身边的空间太窄了。在我附近找片空地，然后再和我说话。"));
                    return;
                }
                tag.putInt(STAGE,PRACTICE);
                AhriSkills.sync(player);
                player.sendSystemMessage(Component.literal("阿狸：第一课，瞄准发光的试炼灵。按 ")
                        .append(Component.keybind("key.runeterra.charm")).append(" 魅惑，随后按 ")
                        .append(Component.keybind("key.runeterra.orb")).append(" 掷出宝珠，让去程和回程都穿过它。完成后回来找我。")
                        .withStyle(ChatFormatting.LIGHT_PURPLE));
            }
        }
    }

    static boolean placeWisp(ServerPlayer player, ServerLevel level,CompoundTag tag,String targetKey) {
        TrialWisp wisp = Runeterra.WISP.get().create(level);
        if (wisp == null) return false;
        Vec3 forward = Vec3.directionFromRotation(0,player.getYRot());
        for (float angle : new float[]{.65f,-.65f,1.25f,-1.25f,2.0f,-2.0f,3.14f,0f}) {
            Vec3 pos = player.position().add(forward.yRot(angle).scale(4.5)).add(0,.85,0);
            wisp.moveTo(pos.x,pos.y,pos.z,player.getYRot()+180,0);
            if (!level.getWorldBorder().isWithinBounds(wisp.getBoundingBox()) || !level.noCollision(wisp)
                    || !player.hasLineOfSight(wisp) || level.containsAnyLiquid(wisp.getBoundingBox())) continue;
            wisp.student = player.getUUID();
            wisp.setCustomName(Component.translatable("entity.runeterra.trial_wisp"));
            if (!level.addFreshEntity(wisp)) return false;
            if (tag.hasUUID(targetKey) && level.getEntity(tag.getUUID(targetKey)) instanceof TrialWisp old
                    && player.getUUID().equals(old.student)) old.discard();
            tag.putUUID(targetKey,wisp.getUUID());
            level.sendParticles(ParticleTypes.END_ROD,pos.x,pos.y+.4,pos.z,20,.25,.3,.25,.03);
            return true;
        }
        return false;
    }

    public static void combo(ServerPlayer player, LivingEntity target) {
        if (!isTarget(player,target)) return;
        var tag = data(player);
        tag.putInt(STAGE,REPORT);
        tag.remove(TARGET);
        player.serverLevel().sendParticles(ParticleTypes.HEART,target.getX(),target.getY()+.8,target.getZ(),8,.3,.2,.3,.05);
        target.discard();
        player.sendSystemMessage(Component.literal("试炼达成！右键与阿狸交谈，领取永久传承。").withStyle(ChatFormatting.GOLD));
    }
}
