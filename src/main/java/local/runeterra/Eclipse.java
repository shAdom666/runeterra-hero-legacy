package local.runeterra;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

final class Eclipse {
    // Sunlight enters at the brazier, turns at two separate terraces and ends at the crown.
    static final List<GalleryWalk.Mark> SUN=List.of(new GalleryWalk.Mark(40,33,-10),
            new GalleryWalk.Mark(40,39,11),new GalleryWalk.Mark(66,49,11),new GalleryWalk.Mark(66,58,-15));
    // The well and the first shelter are checkpoints. The second stretch bends around the stair.
    static final List<GalleryWalk.Mark> MOON=List.of(new GalleryWalk.Mark(-4,23,38),
            new GalleryWalk.Mark(-4,29,57),new GalleryWalk.Mark(11,34,57),new GalleryWalk.Mark(11,37,71));
    private static final Map<ServerPlayer,Plate> PLATES=new WeakHashMap<>();
    private static final class Plate {
        final List<BlockPos> marks;
        final int leg;
        final long start;
        Vec3 previous;
        double developed;
        int exposure;
        Plate(List<BlockPos> marks,int leg,ServerPlayer p){
            this.marks=marks;this.leg=leg;start=p.level().getGameTime();previous=p.position();
        }
    }
    static String destination(ServerPlayer p){
        var d=Sidepaths.data(p);
        if(d.getBoolean("leona")!=d.getBoolean("diana"))return d.getBoolean("leona")?"diana_cloister":"leona_bastion";
        return null;
    }
    private static void say(ServerPlayer p,String key,Object... args){p.sendSystemMessage(Sidepaths.msg(key,args));}
    private static Vec3 feet(BlockPos pos){return Vec3.atBottomCenterOf(pos);}
    private static boolean near(ServerPlayer p,BlockPos pos){return p.position().distanceToSqr(feet(pos))<=7;}
    private static void guide(ServerPlayer p,String key,BlockPos pos){
        say(p,key);
        if(p.isShiftKeyDown())Sidepaths.bearing(p,pos);
    }
    private static void finish(ServerPlayer p,String hero){
        Sidepaths.award(p,hero);
        say(p,destination(p)==null?"eclipse.folio":"eclipse.after."+hero);
        say(p,"eclipse.return");
    }
    private static Vec3 horizontal(BlockPos a,BlockPos b){
        return new Vec3(b.getX()-a.getX(),0,b.getZ()-a.getZ()).normalize();
    }
    private static Vec3 reflect(Vec3 incoming,int setting){
        return switch(setting){
            case 1 -> new Vec3(incoming.z,0,incoming.x);
            case 2 -> new Vec3(-incoming.z,0,-incoming.x);
            case 3 -> incoming.scale(-1);
            default -> incoming;
        };
    }
    private static void ray(ServerPlayer p,BlockPos origin,Vec3 heading,boolean hit){
        Vec3 a=feet(origin).add(0,1.2,0);
        for(int i=1;i<=12;i++){
            Vec3 spot=a.add(heading.scale(i*.55)).add(0,i*.09,0);
            p.serverLevel().sendParticles(p,hit?ParticleTypes.END_ROD:ParticleTypes.WAX_ON,false,spot.x,spot.y,spot.z,1,0,0,0,0);
        }
    }
    static void sun(ServerPlayer p,List<BlockPos> marks){
        var d=Sidepaths.data(p);
        int count=Math.clamp(d.getInt("SunFolds"),0,2);
        if(!d.getBoolean("SunBlank")){
            if(near(p,marks.getFirst())&&!p.isShiftKeyDown()){d.putBoolean("SunBlank",true);say(p,"sun.blank");}
            else {guide(p,"sun.entry",marks.getFirst());return;}
        }
        if(count==2){
            if(near(p,marks.getLast())&&!p.isShiftKeyDown())finish(p,"leona");
            else guide(p,"sun.crown",marks.getLast());
            return;
        }
        BlockPos mirror=marks.get(count+1);
        if(!near(p,mirror)){guide(p,count==0?"sun.first":"sun.second",mirror);return;}
        Vec3 incoming=horizontal(marks.get(count),mirror),outgoing=horizontal(mirror,marks.get(count+2));
        int setting=Math.floorMod(d.getInt("SunNotch"),4);
        if(!p.isShiftKeyDown()){
            setting=(setting+1)%4;d.putInt("SunNotch",setting);
        }
        Vec3 reflected=reflect(incoming,setting);
        Direction dir=Direction.getNearest(reflected.x,0,reflected.z);
        boolean hit=reflected.dot(outgoing)>.99;
        ray(p,mirror,reflected,hit);
        if(!p.isShiftKeyDown()){
            say(p,"sun.turn",setting+1,Sidepaths.msg("dir."+dir.getName()),Sidepaths.msg(hit?"sun.lit":"sun.unlit"));
        }else if(!hit)say(p,"sun.reject");
        else{
            d.putInt("SunFolds",++count);d.remove("SunNotch");
            guide(p,count==1?"sun.lock":"sun.crown",marks.get(count+1));
        }
    }
    static void moon(ServerPlayer p,List<BlockPos> marks){
        int leg=Math.clamp(Sidepaths.data(p).getInt("MoonShelters"),0,2);
        if(leg==2){
            if(near(p,marks.getLast())&&!p.isShiftKeyDown())finish(p,"diana");
            else guide(p,"moon.end",marks.getLast());
            return;
        }
        var plate=PLATES.get(p);
        if(plate!=null && plate.marks.equals(marks)){
            var dest=marks.get(leg==0?1:3);
            if(near(p,dest)&&!p.isShiftKeyDown()){
                if(plate.developed<5){say(p,"moon.pale");return;}
                PLATES.remove(p);Sidepaths.data(p).putInt("MoonShelters",leg+1);
                say(p,leg==0?"moon.shelter":"moon.dry");return;
            }
            guide(p,leg==0?"moon.to.first":"moon.to.last",dest);return;
        }
        BlockPos shelf=marks.get(leg);
        if(!near(p,shelf)||p.isShiftKeyDown()){guide(p,leg==0?"moon.entry":"moon.resume",shelf);return;}
        PLATES.put(p,new Plate(List.copyOf(marks),leg,p));say(p,"moon.start");
    }
    private static double distance(Vec3 pos,BlockPos a,BlockPos b){
        Vec3 start=feet(a),v=feet(b).subtract(start);
        double t=Math.clamp(pos.subtract(start).dot(v)/v.lengthSqr(),0,1);
        return pos.distanceToSqr(start.add(v.scale(t)));
    }
    static void tick(ServerPlayer p){
        var plate=PLATES.get(p);if(plate==null)return;
        Vec3 pos=p.position();long age=p.level().getGameTime()-plate.start;
        if(!Sidepaths.equipped(p)||p.level().dimension()!=Level.OVERWORLD||!p.isAlive()||p.isSpectator()
                ||age<0||age>3600){PLATES.remove(p);return;}
        int end=plate.leg==0?1:3;
        double dist=distance(pos,plate.marks.get(plate.leg),plate.marks.get(plate.leg+1));
        if(end==3)dist=Math.min(dist,distance(pos,plate.marks.get(2),plate.marks.get(3)));
        double moved=pos.subtract(plate.previous).horizontalDistance();
        plate.previous=pos;
        if(dist>36 || moved>5){PLATES.remove(p);say(p,"moon.lost");return;}
        int phase=(int)(age%120);
        boolean dark=phase<75,hood=p.isShiftKeyDown();
        if(dark&&!hood)plate.developed+=moved;
        if(!dark&&!hood)plate.exposure++;else plate.exposure=0;
        if(plate.exposure>=20){PLATES.remove(p);say(p,"moon.fog");return;}
        if(age%10==0 || phase==75){
            String key=dark?(phase>=55?"moon.warning":"moon.dark"):(hood?"moon.covered":"moon.bright");
            p.displayClientMessage(Sidepaths.msg(key),true);
            Vec3 mote=pos.add(0,1.5,0);
            p.serverLevel().sendParticles(p,dark?ParticleTypes.GLOW:ParticleTypes.END_ROD,false,mote.x,mote.y,mote.z,2,.25,.1,.25,0);
        }
    }
}
