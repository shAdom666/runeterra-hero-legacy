package local.runeterra;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

final class SurveyAtlas {
    static final List<GalleryWalk.Mark> RIDGE = List.of(new GalleryWalk.Mark(-22,24,-34),
            new GalleryWalk.Mark(-22,31,-58),new GalleryWalk.Mark(0,38,-58));
    static final List<GalleryWalk.Mark> DIG = List.of(new GalleryWalk.Mark(62,23,-1),
            new GalleryWalk.Mark(76,17,-1),new GalleryWalk.Mark(96,27,22),
            new GalleryWalk.Mark(96,32,7),new GalleryWalk.Mark(112,40,7));
    private static final int[] GAPS={6,13,20};
    private static final double LANE=1.5;
    private static final Map<ServerPlayer,Trail> TRAILS=new WeakHashMap<>();
    private static final Map<ServerPlayer,Desk> TABLES=new WeakHashMap<>();
    private record Desk(BlockPos place,int token,int[] levels) {}
    private static final class Trail {
        final Vec3 start,forward,right,end;
        boolean warned;
        Trail(List<BlockPos> marks){
            start=feet(marks.getFirst());end=feet(marks.get(1));
            forward=end.subtract(start).multiply(1,0,1).normalize();
            right=new Vec3(-forward.z,0,forward.x);
        }
        Vec3 center(int i){return start.lerp(end,GAPS[i]/end.subtract(start).horizontalDistance());}
    }
    private static Vec3 feet(BlockPos p){return Vec3.atBottomCenterOf(p);}
    private static boolean near(ServerPlayer p,BlockPos b){return p.position().distanceToSqr(feet(b))<=8;}
    private static boolean ready(ServerPlayer p){return p.isAlive()&&!p.isSpectator()&&Sidepaths.equipped(p)&&p.level().dimension()==Level.OVERWORLD;}
    private static void say(ServerPlayer p,String key,Object...args){p.sendSystemMessage(Sidepaths.msg(key,args));}
    private static void guide(ServerPlayer p,String key,BlockPos at){say(p,key);if(p.isShiftKeyDown())Sidepaths.bearing(p,at);}
    static String destination(ServerPlayer p){
        var d=Sidepaths.data(p);
        if(d.getBoolean("ashe")==d.getBoolean("ezreal"))return null;
        return d.getBoolean("ashe")?"ezreal_camp":"ashe_lodge";
    }
    private static void finish(ServerPlayer p,String hero){
        boolean first=!Sidepaths.data(p).getBoolean(hero);
        Sidepaths.award(p,hero);
        if(first)say(p,destination(p)==null?"atlas.bound":"atlas.after."+hero);
        say(p,"eclipse.return");
    }
    static void lodge(ServerPlayer p,List<BlockPos> marks){
        var d=Sidepaths.data(p);
        int read=Math.clamp(d.getInt("RidgePrints"),0,3);
        if(read==3){
            if(near(p,marks.getLast())&&!p.isShiftKeyDown())finish(p,"ashe");
            else guide(p,"ashe.end",marks.getLast());
            return;
        }
        Trail trail=new Trail(marks);
        if(!d.contains("RidgeTrail")){
            if(!near(p,marks.getFirst())||p.isShiftKeyDown()){guide(p,"ashe.entry",marks.getFirst());return;}
            d.putInt("RidgeTrail",p.getRandom().nextInt(6));
            say(p,"ashe.begin");
        }
        // Reconnect at the learned print without sending the player back down the hill.
        var center=trail.center(read);
        if(p.position().distanceToSqr(trail.start)<36 || p.position().distanceToSqr(center)<100){
            var current=TRAILS.get(p);
            if(current==null||!current.start.equals(trail.start))TRAILS.put(p,trail);
        }
        guide(p,"ashe.trail",BlockPos.containing(center));
    }
    private static int lane(int pattern,int i){
        int base=Math.floorMod(pattern,3),step=pattern<3?1:-1;
        return Math.floorMod(base+i*step,3)-1;
    }
    private static void snow(ServerPlayer p,Vec3 spot){
        var level=p.serverLevel();int y=(int)Math.floor(spot.y)+3;
        var column=BlockPos.containing(spot.x,y,spot.z);
        if(!level.hasChunkAt(column))return;
        for(int n=0;n<7;n++){
            var block=column.below(n);
            var shape=level.getBlockState(block).getCollisionShape(level,block);
            if(shape.isEmpty())continue;
            double top=block.getY()+shape.max(net.minecraft.core.Direction.Axis.Y)+.08;
            level.sendParticles(p,ParticleTypes.END_ROD,false,spot.x,top,spot.z,1,0,0,0,0);return;
        }
    }
    private static void tracks(ServerPlayer p,Trail trail){
        var d=Sidepaths.data(p);int i=Math.clamp(d.getInt("RidgePrints"),0,3);
        if(!ready(p)||i==3||trail.start.distanceToSqr(p.position())>1156){TRAILS.remove(p);return;}
        Vec3 center=trail.center(i),delta=p.position().subtract(center);
        double along=delta.dot(trail.forward),across=delta.dot(trail.right);
        if(Math.abs(along)>7||Math.abs(across)>5||Math.abs(delta.y)>3.5)return;
        int pattern=d.getInt("RidgeTrail"),correct=lane(pattern,i);
        if(p.tickCount%12==0){
            for(int l=-1;l<=1;l++){
                Vec3 v=center.add(trail.right.scale(l*LANE));
                snow(p,v.add(trail.right.scale(.20)));snow(p,v.add(trail.right.scale(-.20)));
                if(l==correct)for(int n=1;n<=3;n++)snow(p,v.subtract(trail.forward.scale(n*.28)));
            }
            p.displayClientMessage(Sidepaths.msg("ashe.read",i+1,Sidepaths.msg("ashe.lane"+(correct+1))),true);
        }
        if(Math.abs(along)>1.05 || Math.abs(delta.y)>2.2 || !p.isShiftKeyDown() || !p.onGround())return;
        if(Math.abs(across-correct*LANE)>.58){
            if(!trail.warned){say(p,"ashe.wrong");trail.warned=true;}
            return;
        }
        d.putInt("RidgePrints",i+1);trail.warned=false;
        if(i==2){TRAILS.remove(p);say(p,"ashe.clear");}else say(p,"ashe.kept",i+1);
    }

    // Each signed strip indexes a pair of surveyed elevations; negative means flipped.
    private static int[] strips(CompoundTag data){
        int[] ids=data.getIntArray("DigStrips");
        if(ids.length==3){
            int set=0;
            for(int id:ids)if(Math.abs(id)>=1&&Math.abs(id)<=3)set|=1<<Math.abs(id);
            if(set==14)return ids;
        }
        return new int[]{-2,3,-1};
    }
    static void dig(ServerPlayer p,List<BlockPos> marks){
        var d=Sidepaths.data(p);
        if(!d.getBoolean("DigRim")){
            if(!near(p,marks.getFirst())||p.isShiftKeyDown()){guide(p,"ezreal.entry",marks.getFirst());return;}
            d.putBoolean("DigRim",true);say(p,"ezreal.rim");
        }
        if(!d.getBoolean("DigZero")){
            if(!near(p,marks.get(1))||p.isShiftKeyDown()){guide(p,"ezreal.down",marks.get(1));return;}
            d.putBoolean("DigZero",true);say(p,"ezreal.zero");
        }
        if(d.getBoolean("DigJoined")){
            if(near(p,marks.getLast())&&!p.isShiftKeyDown())finish(p,"ezreal");else guide(p,"ezreal.end",marks.getLast());
            return;
        }
        var desk=marks.get(3);
        if(!near(p,desk)||p.isShiftKeyDown()){guide(p,"ezreal.table",desk);return;}
        int base=marks.get(1).getY();
        int[] heights={marks.getFirst().getY()-base,0,marks.get(2).getY()-base,desk.getY()-base};
        var session=new Desk(desk,p.getRandom().nextInt(),heights);
        TABLES.put(p,session);show(p,session,0);
    }
    private static void show(ServerPlayer p,Desk desk,int mode){
        var tag=new CompoundTag();tag.putInt("Token",desk.token);tag.putInt("Mode",mode);
        tag.putIntArray("Levels",desk.levels);tag.putIntArray("Strips",strips(Sidepaths.data(p)));
        PacketDistributor.sendToPlayer(p,new SideNetwork.View(5,tag));
    }
    static int edge(int[] heights,int strip,boolean right){
        int i=Math.abs(strip)-1;return heights[i+((strip>0)==right?1:0)];
    }
    static void join(ServerPlayer p,int token,int action){
        var desk=TABLES.get(p);
        if(desk==null||desk.token!=token||!ready(p)||!near(p,desk.place))return;
        if(action==6){TABLES.remove(p);return;}
        if(action<0||action>5||p.getCooldowns().isOnCooldown(Runeterra.MENTOR_COMPASS.get()))return;
        p.getCooldowns().addCooldown(Runeterra.MENTOR_COMPASS.get(),2);
        var d=Sidepaths.data(p);int[] s=strips(d);
        if(action==5){
            int[] h=desk.levels;
            if(edge(h,s[0],false)!=h[0]||edge(h,s[2],true)!=h[3]||edge(h,s[0],true)!=edge(h,s[1],false)||edge(h,s[1],true)!=edge(h,s[2],false)){
                show(p,desk,2);return;
            }
            d.putBoolean("DigJoined",true);show(p,desk,-1);TABLES.remove(p);say(p,"ezreal.end");return;
        }
        if(action<3)s[action]=-s[action];
        else{int i=action-3,tmp=s[i];s[i]=s[i+1];s[i+1]=tmp;}
        d.putIntArray("DigStrips",s);show(p,desk,1);
    }
    static void tick(ServerPlayer p){
        var trail=TRAILS.get(p);if(trail!=null)tracks(p,trail);
        var desk=TABLES.get(p);
        if(desk!=null&&(!ready(p)||!near(p,desk.place))){TABLES.remove(p);show(p,desk,-1);}
    }
}
