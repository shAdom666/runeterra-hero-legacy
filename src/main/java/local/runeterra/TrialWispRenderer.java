package local.runeterra;

import net.minecraft.client.renderer.entity.VexRenderer;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@EventBusSubscriber(modid="runeterra", value=Dist.CLIENT)
public final class TrialWispRenderer {
    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Runeterra.WISP.get(), VexRenderer::new);
    }
}
