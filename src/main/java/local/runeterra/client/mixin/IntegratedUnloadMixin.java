package local.runeterra.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import java.util.concurrent.Executor;
import net.minecraft.server.level.ChunkHolder;
import net.minecraft.server.level.ChunkMap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.thread.BlockableEventLoop;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyArg;

@Mixin(ChunkMap.class)
abstract class IntegratedUnloadMixin {
    @Shadow @Final private ServerLevel level;
    @Shadow @Final private BlockableEventLoop<Runnable> mainThreadExecutor;

    @ModifyArg(method = "scheduleUnload", index = 1, require = 1,
            at = @At(value = "INVOKE", target = "Ljava/util/concurrent/CompletableFuture;thenRunAsync(Ljava/lang/Runnable;Ljava/util/concurrent/Executor;)Ljava/util/concurrent/CompletableFuture;"))
    private Executor runeterra$dispatchShutdownUnload(Executor unloadQueue, @Local(argsOnly = true) ChunkHolder holder) {
        if (!level.getServer().isStopped()) return unloadQueue;
        return callback -> unloadQueue.execute(() -> {
            // stopServer drains unloads with unlimited time. Retrying in the same drain
            // can starve the chunk executor that must release outstanding generation refs.
            if (holder.getGenerationRefCount() > 0 && holder.getSaveSyncFuture().isDone()) {
                mainThreadExecutor.tell(() -> unloadQueue.execute(callback));
            } else {
                callback.run();
            }
        });
    }
}
