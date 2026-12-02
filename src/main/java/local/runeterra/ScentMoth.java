package local.runeterra;

import java.lang.ref.WeakReference;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterParticleProvidersEvent;

/** One personal sprite, carried by the traveler. It does not exist as a world entity. */
@EventBusSubscriber(modid="runeterra", value=Dist.CLIENT, bus=EventBusSubscriber.Bus.MOD)
final class ScentMoth extends TextureSheetParticle {
    private static WeakReference<ScentMoth> current = new WeakReference<>(null);
    private final SpriteSet wings;
    private boolean open;

    private ScentMoth(ClientLevel level,double x,double y,double z,SpriteSet wings) {
        super(level,x,y,z);
        this.wings=wings;
        hasPhysics=false;
        quadSize=.16f;
        setSprite(wings.get(0,2));
    }
    @SubscribeEvent static void register(RegisterParticleProvidersEvent e) {
        e.registerSpriteSet(Runeterra.SCENT_MOTH.get(),wings->
            (type,level,x,y,z,vx,vy,vz)->new ScentMoth(level,x,y,z,wings));
    }
    static void show(int stage) {
        var old=current.get();
        if(stage==1 && old!=null && old.isAlive()){old.open=true;return;}
        if(old!=null)old.remove();
        current.clear();
        var mc=Minecraft.getInstance();
        if(stage<0 || mc.player==null || mc.level==null)return;
        var eye=mc.player.getEyePosition();
        var particle=mc.particleEngine.createParticle(Runeterra.SCENT_MOTH.get(),eye.x,eye.y,eye.z,0,0,0);
        if(particle instanceof ScentMoth moth){current=new WeakReference<>(moth);moth.open=stage==1;moth.tick();}
    }
    @Override public ParticleRenderType getRenderType(){return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;}
    @Override public void tick(){
        var p=Minecraft.getInstance().player;
        if(p==null || p.level()!=level || current.get()!=this || !p.getOffhandItem().is(net.minecraft.world.item.Items.FEATHER)){
            remove(); return;
        }
        age++;
        Vec3 eye=p.getEyePosition();
        double angle=Math.toRadians(p.getYRot());
        double ahead=open?1.6:1.15;
        Vec3 perch=eye.add(.46*Math.cos(angle)-ahead*Math.sin(angle),-.25+.11*Math.sin(age*.23),
                .46*Math.sin(angle)+ahead*Math.cos(angle));
        var wall=level.clip(new ClipContext(eye,perch,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p));
        if(wall.getType()!=HitResult.Type.MISS)perch=eye.lerp(wall.getLocation(),.70);
        xo=x;yo=y;zo=z;
        setPos(perch.x,perch.y,perch.z);
        setSprite(wings.get(open?1+(age/4)%2:0,2));
        roll=(float)Math.sin(age*.18)*.14f;
    }
}
