package local.runeterra;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import org.joml.Vector3f;

@EventBusSubscriber(modid="runeterra",value=Dist.CLIENT)
final class SideView {
    private static BlockPos seat;
    private static Direction facing;
    private static int remaining;
    // Ordered outlines in the picture plane. The near plane holds the curled tail,
    // the far one the muzzle, ears, and back. Scale by depth to match at the seat.
    private static final double[][] TAIL={{-.18,-.31},{-.54,-.28},{-.78,-.04},{-.80,.19},{-.59,.39},{-.31,.43},{-.49,.22},{-.46,.06},{-.20,-.02},{.15,-.02},{.30,-.14},{.16,-.28},{-.18,-.31}};
    private static final double[][] FOX={{-.58,.30},{-.36,.53},{.03,.54},{.23,.42},{.28,.66},{.45,.49},{.61,.65},{.61,.36},{.77,.19},{.59,.12},{.45,-.05},{.25,-.13}};
    private static final double[][] EYE={{.44,.28},{.50,.25},{.56,.28}};
    private static final DustParticleOptions GOLD=new DustParticleOptions(new Vector3f(1f,.54f,.16f),.48f);
    private static final DustParticleOptions MOON=new DustParticleOptions(new Vector3f(.85f,.74f,1f),.72f);
    static void receive(SideNetwork.View v){
        var mc=Minecraft.getInstance();var d=v.data();
        if(v.kind()==0){
            seat=BlockPos.of(d.getLong("Anchor"));facing=Direction.from2DDataValue(d.getInt("Facing"));remaining=480;
        }else if(v.kind()==5){
            int mode=d.getInt("Mode"),token=d.getInt("Token");
            if(mode==0)mc.setScreen(new SectionScreen(token,d.getIntArray("Levels"),d.getIntArray("Strips")));
            else if(mc.screen instanceof SectionScreen screen && screen.token==token){
                if(mode<0)mc.setScreen(null);else screen.update(d.getIntArray("Strips"),mode);
            }
        }else if(v.kind()==4){
            int token=d.getInt("Token"), mode=d.getInt("Mode");
            if(mode==0)mc.setScreen(new PumpScreen(token,d.getInt("A"),d.getInt("B")));
            else if(mc.screen instanceof PumpScreen screen && screen.token==token){
                if(mode<0)mc.setScreen(null);else screen.update(d.getInt("A"),d.getInt("B"),mode);
            }
        }else if(v.kind()==3){
            ScentMoth.show(d.getInt("Stage"));
        }else if(v.kind()==2){
            int mode=d.getInt("Mode"), token=d.getInt("Token");
            if(mode==0) mc.setScreen(new StarPlateScreen(token,d.getInt("Pole")));
            else if(mc.screen instanceof StarPlateScreen plate && plate.token==token) {
                if(mode<0) mc.setScreen(null);
                else plate.update(d.getInt("Phase"),mode);
            }
        }else if(v.kind()==1){
            int mode=d.getInt("Mode"),token=d.getInt("Token");
            if(mode==0)mc.setScreen(new TideScreen(token,d.getInt("A"),d.getInt("B")));
            else if(mc.screen instanceof TideScreen t && t.token==token){
                if(mode<0)mc.setScreen(null);
                else t.update(d.getInt("A"),d.getInt("B"),mode==2);
            }
        }
    }
    @SubscribeEvent static void tick(ClientTickEvent.Post event){
        var mc=Minecraft.getInstance();
        if(remaining<=0)return;
        if(mc.player==null||mc.level==null||mc.level.dimension()!=Level.OVERWORLD
                ||!mc.player.getOffhandItem().is(Items.FEATHER)||mc.player.distanceToSqr(Vec3.atBottomCenterOf(seat))>30){
            remaining=0;return;
        }
        if(--remaining%5!=0)return;
        Vec3 normal=Vec3.atLowerCornerOf(facing.getNormal()),right=Vec3.atLowerCornerOf(facing.getClockWise().getNormal());
        Vec3 origin=Vec3.atBottomCenterOf(seat).add(right.scale(1.15)).add(0,1.62,0);
        draw(mc,origin.add(normal.scale(2.5)),right,1,TAIL,GOLD);
        draw(mc,origin.add(normal.scale(5)),right,2,FOX,MOON);
        draw(mc,origin.add(normal.scale(5)),right,2,EYE,MOON);
    }
    private static void draw(Minecraft mc,Vec3 center,Vec3 right,double scale,double[][] path,DustParticleOptions color){
        for(int i=1;i<path.length;i++){
            var a=path[i-1];var b=path[i];
            int n=Math.max(1,(int)Math.ceil(Math.hypot(a[0]-b[0],a[1]-b[1])/.09));
            for(int j=0;j<n;j++){
                double t=(double)j/n,u=(a[0]+(b[0]-a[0])*t)*scale;
                mc.level.addParticle(color,center.x+right.x*u,center.y+(a[1]+(b[1]-a[1])*t)*scale,center.z+right.z*u,0,0,0);
            }
        }
    }
}
