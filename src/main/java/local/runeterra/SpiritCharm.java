package local.runeterra;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.block.Block;

public final class SpiritCharm extends Item {
    public SpiritCharm(Properties properties) { super(properties); }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.literal("右键空地召来阿狸，再与她交谈。"));
    }

    @Override
    public InteractionResult useOn(UseOnContext context) {
        Player player = context.getPlayer();
        if (player == null) return InteractionResult.PASS;
        if (context.getLevel().isClientSide()) return InteractionResult.SUCCESS;
        var level = (ServerLevel)context.getLevel();
        BlockPos at = context.getClickedPos().relative(context.getClickedFace());
        BlockPos floor = at.below();
        var support = level.getBlockState(floor);
        boolean canopy = support.is(BlockTags.LEAVES)
                && Block.isFaceFull(support.getCollisionShape(level, floor), Direction.UP);
        if (!(canopy || support.isFaceSturdy(level, floor, Direction.UP))
                || !player.mayUseItemAt(at, context.getClickedFace(), context.getItemInHand())) {
            player.displayClientMessage(Component.literal("请对着平坦地面的上表面使用唤灵符。"), true);
            return InteractionResult.FAIL;
        }
        if (!level.getEntitiesOfClass(AhriMentor.class, player.getBoundingBox().inflate(16)).isEmpty()) {
            player.displayClientMessage(Component.literal("阿狸就在附近，右键与她交谈即可。"), true);
            return InteractionResult.CONSUME;
        }
        var mentor = Runeterra.AHRI.get().create(level);
        if (mentor == null) return InteractionResult.FAIL;
        mentor.moveTo(at.getX()+.5, at.getY(), at.getZ()+.5, player.getYRot()+180, 0);
        if (!level.getWorldBorder().isWithinBounds(mentor.getBoundingBox()) ||
                !level.noCollision(mentor) || level.containsAnyLiquid(mentor.getBoundingBox())) {
            player.displayClientMessage(Component.literal("这里放不下九尾导师，请换一处有三格净高的空地。"), true);
            return InteractionResult.FAIL;
        }
        if (!level.addFreshEntity(mentor)) return InteractionResult.FAIL;
        context.getItemInHand().consume(1,player);
        level.sendParticles(ParticleTypes.SOUL_FIRE_FLAME, mentor.getX(),mentor.getY()+1,mentor.getZ(),30,.5,.7,.5,.03);
        ((ServerPlayer)player).sendSystemMessage(Component.literal("阿狸：循着灵光而来的旅人，和我谈谈吧。"));
        return InteractionResult.CONSUME;
    }
}
