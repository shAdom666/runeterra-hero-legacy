package local.runeterra;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.TextureSheetParticle;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterParticleProvidersEvent;

/** Each two-tick segment follows the server's collision-tested flight. */
@EventBusSubscriber(modid="runeterra",value=Dist.CLIENT,bus=EventBusSubscriber.Bus.MOD)
final class PaperKite extends TextureSheetParticle {
    private PaperKite(ClientLevel level,double x,double y,double z,double vx,double vy,double vz){
        super(level,x,y,z);
        xd=vx;yd=vy;zd=vz;friction=1;hasPhysics=false;quadSize=.4f;lifetime=2;
    }
    @SubscribeEvent static void register(RegisterParticleProvidersEvent e){
        e.registerSpriteSet(Runeterra.PAPER_KITE.get(),sprites->(type,level,x,y,z,vx,vy,vz)->{
            var kite=new PaperKite(level,x,y,z,vx,vy,vz);kite.pickSprite(sprites);return kite;
        });
    }
    @Override public ParticleRenderType getRenderType(){return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;}
}
