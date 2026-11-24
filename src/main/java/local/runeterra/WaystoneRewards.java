package local.runeterra;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.items.ItemHandlerHelper;

final class WaystoneRewards {
    static final int PATROLS_PER_STONE = 3;
    static final String PATROL_PROGRESS = "WaystonePatrolProgress";
    private static final String GRADUATION_REWARDED = "RuneterraAhriGraduationWaystone";
    private static final ResourceLocation WAYSTONE = ResourceLocation.fromNamespaceAndPath("waystones", "waystone");

    static boolean available() {
        return BuiltInRegistries.ITEM.containsKey(WAYSTONE);
    }

    static void claimGraduation(ServerPlayer player) {
        var persisted = Trial.data(player);
        if (persisted.getBoolean(GRADUATION_REWARDED) || !available()) return;

        giveStone(player);
        persisted.putBoolean(GRADUATION_REWARDED, true);
        player.sendSystemMessage(Component.translatable("message.runeterra.graduation_waystone").withStyle(ChatFormatting.GOLD));
    }

    static String completePatrol(ServerPlayer player, CompoundTag career) {
        if (!available()) return "";
        int completed = Math.clamp(career.getInt(PATROL_PROGRESS), 0, PATROLS_PER_STONE - 1) + 1;
        if (completed == PATROLS_PER_STONE) {
            giveStone(player);
            career.remove(PATROL_PROGRESS);
            return "另获得传送石碑 ×1。";
        }
        career.putInt(PATROL_PROGRESS, completed);
        return "传送石碑奖励进度：" + completed + "/" + PATROLS_PER_STONE + "。";
    }

    private static void giveStone(ServerPlayer player) {
        ItemHandlerHelper.giveItemToPlayer(player, new ItemStack(BuiltInRegistries.ITEM.get(WAYSTONE)));
    }
}
