package local.runeterra;

import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

@EventBusSubscriber(modid="runeterra")
final class Sidepaths {
    record Site(String hero,String tile,int x,int y,int z) {}
    // Positions are standing spaces in saved gallery pieces, before their world rotation.
    static final Site FOX=new Site("ahri","precincts/ahri_shrine/galleries/40_-8",1,25,14);
    static final Site WATER=new Site("nami","precincts/nami_sanctuary/galleries/-8_8",3,9,2);
    static final Site FORGE=new Site("ornn","precincts/ornn_forge/galleries/56_8",13,31,5);
    private static final Map<String,Site> SITES=Map.of("ahri",FOX,"nami",WATER,"ornn",FORGE);
    private static final String KEY="RuneterraRebuiltSidepaths";
    record Place(Site site,BlockPos feet,Direction facing) {
        boolean near(ServerPlayer p) {
            var a=p.position();var b=Vec3.atBottomCenterOf(feet);
            return Math.abs(a.y-b.y)<=2 && (a.x-b.x)*(a.x-b.x)+(a.z-b.z)*(a.z-b.z)<=12.25;
        }
        Vec3 seat() {
            var right=facing.getClockWise().getNormal();
            return Vec3.atBottomCenterOf(feet).add(right.getX()*1.15,1.62,right.getZ()*1.15);
        }
    }
    record Session(Place place,long start,int token) {}
    private static final Map<ServerPlayer,Session> ACTIVE=new WeakHashMap<>();

    static Component msg(String key,Object... args){return Component.translatable("sidepath.runeterra."+key,args);}
    static void bearing(ServerPlayer p,BlockPos target) {
        bearing(p,target,"bearing","coordinates");
    }
    static void bearing(ServerPlayer p,BlockPos target,String directionKey,String coordinatesKey) {
        int dx=target.getX()-p.getBlockX(), dz=target.getZ()-p.getBlockZ();
        int rise=target.getY()-p.getBlockY();
        if (dx!=0 || dz!=0) {
            var dir=Direction.getNearest(dx,0,dz);
            p.sendSystemMessage(msg(directionKey,msg("dir."+dir.getName()),rise));
        }
        p.sendSystemMessage(msg(coordinatesKey,target.getX(),target.getY(),target.getZ()));
    }
    static boolean equipped(ServerPlayer p){
        return p.getMainHandItem().is(Runeterra.MENTOR_COMPASS.get()) && p.getOffhandItem().is(Items.FEATHER);
    }
    static CompoundTag data(ServerPlayer p){
        var root=Trial.data(p);
        if (!root.contains(KEY,10)) root.put(KEY,new CompoundTag());
        return root.getCompound(KEY);
    }
    private static final String[] HEROES=new String[]{"ahri","nami","ornn","lux","zyra","garen","yasuo","sona","leona","diana","vi","thresh","ashe","ezreal"};
    private static int owned(CompoundTag d){
        int count=0;for(String hero:HEROES)if(d.getBoolean(hero))count++;
        return count;
    }
    static void award(ServerPlayer p,String hero){
        var d=data(p);
        if (d.getBoolean(hero)) {p.sendSystemMessage(msg("already",msg(hero+".page")));return;}
        d.putBoolean(hero,true);
        p.sendSystemMessage(msg("new",msg(hero+".page")));
        p.sendSystemMessage(msg(hero+".story"));
        if(owned(d)==HEROES.length)p.sendSystemMessage(msg("atlas.complete"));
    }

    static void use(ServerPlayer p){
        if (p.isSpectator())return;
        if (p.isShiftKeyDown()){
            var d=data(p);p.sendSystemMessage(msg("index"));
            p.sendSystemMessage(msg("atlas.count",owned(d),HEROES.length));
            var missing=Component.empty();
            for(String id:HEROES)if(!d.getBoolean(id)){
                if(!missing.getSiblings().isEmpty())missing.append(" · ");
                missing.append(Component.translatable("entity.runeterra."+id));
            }
            if(!missing.getSiblings().isEmpty())p.sendSystemMessage(msg("atlas.unread",missing));
            for(String hero: HEROES) if(d.getBoolean(hero))
                p.sendSystemMessage(msg("entry",msg(hero+".page"),msg(hero+".story")));
        }
        if(p.level().dimension()!=Level.OVERWORLD){p.sendSystemMessage(msg("world"));return;}
        var start=Expedition.localStart(p,p.blockPosition());
        var route=Expedition.route(p,start);
        if (Wayroads.guide(p,route,start)) return;
        if (GalleryWalk.use(p,route,start)) return;
        var site=route==null?null:SITES.get(route.hero());
        if(site==null){p.sendSystemMessage(msg("where"));Wayroads.recall(p);return;}
        for(var part:start.getPieces()){
            if(part instanceof PoolElementStructurePiece piece && piece.getElement() instanceof EstateSection section
                    && section.templatePath().equals(site.tile)){
                var feet=piece.getPosition().offset(new BlockPos(site.x,site.y,site.z).rotate(piece.getRotation()));
                var place=new Place(site,feet,piece.getRotation().rotate(Direction.NORTH));
                if(p.isShiftKeyDown() || !place.near(p)){
                    p.sendSystemMessage(msg(site.hero+".route"));if(p.isShiftKeyDown()) bearing(p,feet);
                    return;
                }
                act(p,place);return;
            }
        }
        p.sendSystemMessage(msg("old"));
    }

    private static void act(ServerPlayer p,Place place){
        var session=ACTIVE.get(p);long now=p.level().getGameTime();
        boolean running=session!=null && session.place.equals(place);
        if(place.site==WATER){
            var s=new Session(place,now,p.getRandom().nextInt());
            ACTIVE.put(p,s);tableView(p,s,0);return;
        }
        if(!running){
            ACTIVE.put(p,new Session(place,now,0));
            if(place.site==FOX){
                var view=new CompoundTag();view.putLong("Anchor",place.feet.asLong());view.putInt("Facing",place.facing.get2DDataValue());
                PacketDistributor.sendToPlayer(p,new SideNetwork.View(0,view));
                p.sendSystemMessage(msg("ahri.begin",Component.translatable("sidepath.runeterra.dir."+place.facing.getName())));
            }else {p.sendSystemMessage(msg("ornn.begin"));beat(p,0);}
            return;
        }
        if(place.site==FOX){
            var seat=place.seat();var forward=Vec3.atLowerCornerOf(place.facing.getNormal());
            var target=seat.add(forward.scale(5));
            Vec3 eye=p.getEyePosition(),offset=eye.subtract(seat);
            double lateral=offset.dot(Vec3.atLowerCornerOf(place.facing.getClockWise().getNormal()));
            if(Math.abs(offset.dot(forward))>.85){p.displayClientMessage(msg("ahri.depth"),true);return;}
            if(Math.abs(lateral)>.42 || Math.abs(offset.y)>.40){
                p.displayClientMessage(msg(lateral<-.42?"ahri.right":lateral>.42?"ahri.left":"ahri.stand"),true);return;
            }
            if(p.getLookAngle().dot(target.subtract(eye).normalize())<.982){p.displayClientMessage(msg("ahri.look"),true);return;}
            if(p.level().clip(new ClipContext(eye,target,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p)).getType()!=HitResult.Type.MISS){
                p.displayClientMessage(msg("ahri.blocked"),true);return;
            }
            award(p,FOX.hero); ACTIVE.remove(p);
        }else{
            long tick=(now-session.start)%80;
            if(tick>=40 && tick<60) award(p,FORGE.hero);
            else p.sendSystemMessage(msg(tick<40?"ornn.early":"ornn.late"));
            ACTIVE.remove(p);
        }
    }

    private static void beat(ServerPlayer p,int phase){
        p.displayClientMessage(msg("ornn.beat"+phase),true);
        if(phase<2)p.playNotifySound(phase==0?SoundEvents.ANVIL_LAND:SoundEvents.ANVIL_HIT,SoundSource.BLOCKS,.55f,phase==0?.65f:1.35f);
    }
    @SubscribeEvent static void tick(PlayerTickEvent.Post e){
        if(!(e.getEntity() instanceof ServerPlayer p))return;
        GalleryWalk.tick(p);
        WatchRelay.tick(p);
        WindStrings.tick(p);
        Eclipse.tick(p);
        Deepworks.tick(p);
        SurveyAtlas.tick(p);
        var s=ACTIVE.get(p);if(s==null)return;
        long age=p.level().getGameTime()-s.start;
        if(!equipped(p)||!p.isAlive()||p.isSpectator()||p.level().dimension()!=Level.OVERWORLD||!s.place.near(p)
                ||age<0||age>=(s.place.site==FORGE?240:s.place.site==FOX?480:2400)){
            ACTIVE.remove(p);if(s.place.site==FORGE && age>=240)p.displayClientMessage(msg("ornn.rest"),true);
            if(s.place.site==WATER)tableView(p,s,-1);
        }else if(s.place.site==FORGE && age>0 && age%20==0)beat(p,(int)(age/20%4));
    }

    static void wheel(ServerPlayer p,int token,int action){
        var s=ACTIVE.get(p);
        if(s==null||s.place.site!=WATER||s.token!=token||p.isSpectator()||p.level().dimension()!=Level.OVERWORLD||!equipped(p)||!s.place.near(p))return;
        if(action==3){ACTIVE.remove(p);return;}
        if(action<0||action>2||p.getCooldowns().isOnCooldown(Runeterra.MENTOR_COMPASS.get()))return;
        p.getCooldowns().addCooldown(Runeterra.MENTOR_COMPASS.get(),2);
        var d=data(p);int a=inner(d),b=d.getInt("Outer")&3;
        if(action==0)d.putInt("Inner",(a+1)&3);
        if(action==1)d.putInt("Outer",(b+1)&3);
        if(action==2 && TideTable.release(a,b).end().equals("pearl"))award(p,WATER.hero);
        tableView(p,s,action==2?2:1);
    }
    private static int inner(CompoundTag d){return d.contains("Inner")?d.getInt("Inner")&3:2;}
    private static void tableView(ServerPlayer p,Session s,int mode){
        var d=data(p);var v=new CompoundTag();v.putInt("Mode",mode);v.putInt("Token",s.token);
        v.putInt("A",inner(d));v.putInt("B",d.getInt("Outer")&3);
        PacketDistributor.sendToPlayer(p,new SideNetwork.View(1,v));
    }
}
