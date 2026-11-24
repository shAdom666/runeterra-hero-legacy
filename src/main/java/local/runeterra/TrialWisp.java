package local.runeterra;

import java.util.UUID;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Vex;
import net.minecraft.world.level.Level;

public final class TrialWisp extends Vex {
    UUID student;
    public TrialWisp(EntityType<? extends TrialWisp> type, Level level) {
        super(type,level);
        setNoGravity(true);
        setPersistenceRequired();
        setCustomNameVisible(true);
        setGlowingTag(true);
        xpReward = 0;
    }
    @Override protected void registerGoals() {}
    @Override protected boolean shouldDespawnInPeaceful() { return false; }

    @Override public void tick() {
        super.tick();
        if (level() instanceof ServerLevel level && tickCount % 20 == 0) {
            var player = student == null ? null : level.getPlayerByUUID(student);
            if (!(player instanceof net.minecraft.server.level.ServerPlayer owner)
                    || distanceToSqr(owner)>48*48 || !(Trial.isTarget(owner,this) || Mastery.owns(owner,this)
                    || ChampionRoster.isTarget(owner,this))) discard();
        }
    }
}
