package local.runeterra;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** A quarter turn of the player's pennant passes the watch around a real rampart corner. */
final class WatchRelay {
    static final List<GalleryWalk.Mark> POSTS = List.of(
            new GalleryWalk.Mark(-17,30,16), new GalleryWalk.Mark(-17,30,-8),
            new GalleryWalk.Mark(11,39,-8), new GalleryWalk.Mark(11,42,5),
            new GalleryWalk.Mark(45,49,5), new GalleryWalk.Mark(45,49,36),
            new GalleryWalk.Mark(-3,19,77));
    private static final String WATCH = "GarenWatch";
    private record Sweep(BlockPos post, Direction back, Direction forward, int stage, boolean crossed, long started) {}
    private static final Map<ServerPlayer,Sweep> SIGNALS = new WeakHashMap<>();

    private static Direction bearing(BlockPos from, BlockPos to) {
        return Direction.getNearest(to.getX()-from.getX(),0,to.getZ()-from.getZ());
    }
    private static boolean at(ServerPlayer p, BlockPos post) {
        return p.position().distanceToSqr(Vec3.atBottomCenterOf(post)) <= 10;
    }
    private static void say(ServerPlayer p,String key,Object... args) {
        p.sendSystemMessage(Sidepaths.msg("garen."+key,args));
    }
    private static net.minecraft.network.chat.Component name(Direction d) {
        return Sidepaths.msg("dir."+d.getName());
    }
    private static final net.minecraft.core.particles.DustParticleOptions BLUE =
            new net.minecraft.core.particles.DustParticleOptions(new org.joml.Vector3f(.28f,.65f,1f),.75f);
    private static final net.minecraft.core.particles.DustParticleOptions GOLD =
            new net.minecraft.core.particles.DustParticleOptions(new org.joml.Vector3f(1f,.77f,.28f),.75f);

    private static void pennant(ServerPlayer p,BlockPos post,Direction dir,boolean outgoing) {
        var n=Vec3.atLowerCornerOf(dir.getNormal());
        var side=Vec3.atLowerCornerOf(dir.getClockWise().getNormal());
        var pole=Vec3.atBottomCenterOf(post).add(n.scale(2.25)).add(0,1.7,0);
        for(int i=0;i<7;i++){
            var point=i<3 ? pole.add(0,i*.22,0) : pole.add(side.scale((i-2)*.15)).add(0,.44-(i-3)*.09,0);
            p.serverLevel().sendParticles(p,outgoing?GOLD:BLUE,false,point.x,point.y,point.z,1,0,0,0,0);
        }
    }
    static void use(ServerPlayer p,List<BlockPos> points) {
        var data=Sidepaths.data(p);
        int stage=Mth.clamp(data.getInt(WATCH),0,2);
        if (!p.isShiftKeyDown() && at(p,points.getLast())) {
            data.putLong("GarenGate",points.getLast().asLong());
        }
        if (data.getBoolean("garen") && !p.isShiftKeyDown()) {
            if (at(p,points.get(1))) stage=0;
            else if (at(p,points.get(4))) stage=1;
        }
        int i=stage==0?1:stage==1?4:5;
        var post=points.get(i);
        if(p.isShiftKeyDown() || !at(p,post)) {
            say(p,switch(stage){case 0->"lower";case 1->"upper";default->"bench";});
            if(p.isShiftKeyDown()) Sidepaths.bearing(p,post);
            return;
        }
        if(stage==2) { Sidepaths.award(p,"garen"); return; }
        var back=bearing(post,points.get(i-1));
        var forward=bearing(post,points.get(i+1));
        pennant(p,post,back,false);
        pennant(p,post,forward,true);
        if(Math.abs(Mth.wrapDegrees(p.getYRot()-back.toYRot()))>21 || Math.abs(p.getXRot())>45) {
            say(p,"receive",name(back),name(forward)); return;
        }
        SIGNALS.put(p,new Sweep(post,back,forward,stage,false,p.level().getGameTime()));
        say(p,"begin",Sidepaths.msg(forward==back.getClockWise()?"garen.right":"garen.left"),name(forward));
    }
    static void tick(ServerPlayer p) {
        var s=SIGNALS.get(p);
        if(s==null)return;
        if(p.level().getGameTime()-s.started>=600 || !p.isAlive() || p.isSpectator() || !Sidepaths.equipped(p) || p.level().dimension()!=Level.OVERWORLD || !at(p,s.post)) {
            SIGNALS.remove(p); say(p,"lowered"); return;
        }
        if(p.tickCount%12==0) pennant(p,s.post,s.forward,true);
        float turn=Mth.wrapDegrees(s.forward.toYRot()-s.back.toYRot());
        float arc=Mth.wrapDegrees(p.getYRot()-s.back.toYRot())*Math.signum(turn);
        if(arc < -25 || arc>120 || Math.abs(p.getXRot())>55) {
            SIGNALS.remove(p); say(p,"retry",name(s.back)); return;
        }
        if(arc>=28 && arc<=67 && !s.crossed) {
            SIGNALS.put(p,new Sweep(s.post,s.back,s.forward,s.stage,true,s.started));
            p.displayClientMessage(Sidepaths.msg("garen.half",name(s.forward)),true);
        } else if(arc>=73 && arc<=107) {
            SIGNALS.remove(p);
            if(!s.crossed){say(p,"retry",name(s.back));return;}
            var data=Sidepaths.data(p);
            data.putInt(WATCH,Math.max(data.getInt(WATCH),s.stage+1));
            p.playNotifySound(SoundEvents.NOTE_BLOCK_BELL.value(),SoundSource.PLAYERS,.65f,s.stage==0?.85f:1.15f);
            say(p,s.stage==0?"first":"second");
        }
    }
}
