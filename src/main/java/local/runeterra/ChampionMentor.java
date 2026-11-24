package local.runeterra;

import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

public final class ChampionMentor extends PathfinderMob {
    public final Champion champion;

    public ChampionMentor(EntityType<? extends ChampionMentor> type,Level level,Champion champion) {
        super(type,level);
        this.champion=champion;
        setPersistenceRequired();
        setInvulnerable(true);
    }
    @Override protected void registerGoals() {
        goalSelector.addGoal(0,new FloatGoal(this));
        goalSelector.addGoal(1,new LookAtPlayerGoal(this,Player.class,9));
        goalSelector.addGoal(2,new RandomLookAroundGoal(this));
    }
    @Override public InteractionResult mobInteract(Player player,InteractionHand hand) {
        if (player instanceof ServerPlayer p) ChampionRoster.interact(p,this);
        return InteractionResult.sidedSuccess(level().isClientSide());
    }
}
