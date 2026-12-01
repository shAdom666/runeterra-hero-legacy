package local.runeterra;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

final class TrailStation extends Block {
    TrailStation() {
        super(Properties.of().strength(-1, 3600000).noLootTable().lightLevel(state -> 9));
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (player instanceof ServerPlayer traveler && !traveler.isSpectator()) Expedition.read(traveler, pos);
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
}
