package local.runeterra;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/** Two independent crafts share only their optional final piece. All interaction is personal. */
final class WindStrings {
    static final List<GalleryWalk.Mark> DOJO = List.of(new GalleryWalk.Mark(51,28,-5),
            new GalleryWalk.Mark(85,45,3), new GalleryWalk.Mark(68,45,3));
    static final List<GalleryWalk.Mark> HALL = List.of(new GalleryWalk.Mark(37,22,7),
            new GalleryWalk.Mark(76,35,4), new GalleryWalk.Mark(70,35,4), new GalleryWalk.Mark(59,35,4),
            new GalleryWalk.Mark(47,35,4),new GalleryWalk.Mark(41,35,33));
    private static final int[][] SCORES={{1,2,3,2},{3,1,2,1}};
    private static final int FLIGHT_TICKS=44;
    private static final Map<ServerPlayer,Kite> KITES=new WeakHashMap<>();
    private static final Map<ServerPlayer,Keyboard> KEYS=new WeakHashMap<>();
    private static final Map<ServerPlayer,Performance> MUSIC=new WeakHashMap<>();
    private static final class Performance {
        final long start;
        final Vec3 seat;
        final boolean duet;
        int beat;
        Performance(ServerPlayer p,boolean duet){start=p.level().getGameTime();seat=p.position();this.duet=duet;}
    }

    private record Kite(Vec3 start, Vec3 forward, Vec3 right, double aim, double breeze, double lift,
                        BlockPos spool, long launchTime) {
        Vec3 at(double t) {
            return start.add(forward.scale(17*t)).add(right.scale(aim*t+breeze*t*t))
                    .add(0,lift*4*t*(1-t)-.8*t,0);
        }
    }
    private static final class Keyboard {
        final List<BlockPos> positions;
        final long opened;
        boolean grounded;
        int practice=-1;
        int lastString;
        long lastPluck;
        Keyboard(List<BlockPos> positions,ServerPlayer p){
            this.positions=List.copyOf(positions);opened=p.level().getGameTime();grounded=p.onGround();
        }
    }
    private static void say(ServerPlayer p,String key,Object... args){p.sendSystemMessage(Sidepaths.msg(key,args));}
    private static boolean near(ServerPlayer p,BlockPos pos){
        return Vec3.atBottomCenterOf(pos).distanceToSqr(p.position())<=8;
    }
    private static void hint(ServerPlayer p,String key,BlockPos pos){
        say(p,key);
        if(p.isShiftKeyDown())Sidepaths.bearing(p,pos);
    }
    private static boolean ready(ServerPlayer p){
        return p.level().dimension()==Level.OVERWORLD && p.isAlive() && !p.isSpectator() && Sidepaths.equipped(p);
    }
    private static int score(ServerPlayer p){return Sidepaths.data(p).getInt("SonaScore")==2?1:0;}
    private static String notes(int[] a){return a[0]+" · "+a[1]+" · "+a[2]+" · "+a[3];}
    private static void perform(ServerPlayer p,int note,boolean flute){
        float pitch=switch(note){case 1->.75f;case 2->1f;default->1.335f;};
        p.playNotifySound(flute?SoundEvents.NOTE_BLOCK_FLUTE.value():SoundEvents.NOTE_BLOCK_HARP.value(),SoundSource.PLAYERS,.75f,pitch);
    }
    private static void jointHint(ServerPlayer p,String hero){
        String partner=hero.equals("sona")?"yasuo":"sona";
        say(p,Sidepaths.data(p).getBoolean(partner)?"duet.invite":"duet.after."+hero);
    }
    static String destination(ServerPlayer p){
        var d=Sidepaths.data(p);
        if(d.getBoolean("sona")&&!d.getBoolean("yasuo"))return "yasuo_dojo";
        if(d.getBoolean("yasuo")&&!d.getBoolean("sona"))return "sona_pavilion";
        return null;
    }
    static void use(ServerPlayer p,List<BlockPos> marks,boolean dojo){
        var d=Sidepaths.data(p);
        if(p.isShiftKeyDown() && near(p,marks.getLast()) && d.getBoolean("sona") && d.getBoolean("yasuo")){
            if(!MUSIC.containsKey(p)){
                MUSIC.put(p,new Performance(p,true));say(p,"duet.coda");
            }
            return;
        }
        if(dojo)dojo(p,marks);else hall(p,marks);
    }
    private static void dojo(ServerPlayer p,List<BlockPos> m){
        var d=Sidepaths.data(p);var loom=m.getFirst();var ledge=m.get(1);var spool=m.getLast();
        boolean folded=d.getBoolean("YasuoFold");
        boolean arrived=d.contains("YasuoSpool",Tag.TAG_LONG) && d.getLong("YasuoSpool")==spool.asLong();
        if(!p.isShiftKeyDown() && near(p,loom)){
            d.putBoolean("YasuoFold",true);say(p,"yasuo.folded");return;
        }
        if(arrived && !p.isShiftKeyDown() && near(p,spool)){
            Sidepaths.award(p,"yasuo");jointHint(p,"yasuo");return;
        }
        if(!folded){hint(p,"yasuo.fold",loom);return;}
        if(!near(p,ledge)){hint(p,arrived?"yasuo.spool":"yasuo.ledge",arrived?spool:ledge);return;}
        var f=Vec3.atLowerCornerOf(spool.subtract(ledge)).normalize();
        var right=new Vec3(-f.z,0,f.x);
        int sign=(Long.bitCount(spool.asLong())%2==0)?1:-1;
        var rim=Vec3.atBottomCenterOf(spool).add(0,.8,0);
        p.serverLevel().sendParticles(p,ParticleTypes.END_ROD,false,rim.x,rim.y,rim.z,4,.16,.15,.16,.008);
        p.serverLevel().sendParticles(p,ParticleTypes.CLOUD,false,rim.x,rim.y+.55,rim.z,0,right.x*sign,.08,right.z*sign,.16);
        var aim=p.getLookAngle();double along=aim.dot(f);
        var side=Sidepaths.msg(sign>0?"garen.left":"garen.right");
        if(p.isShiftKeyDown() || along<.9 || Math.abs(p.getXRot())>18){
            say(p,"yasuo.sight",side);return;
        }
        if(KITES.containsKey(p)){say(p,"yasuo.flying");return;}
        var k=new Kite(Vec3.atBottomCenterOf(ledge).add(0,1.55,0),f,right,17*aim.dot(right)/along,
                1.65*sign, .55+aim.y,spool,p.level().getGameTime());
        KITES.put(p,k);say(p,"yasuo.launch",side);
    }
    private static void kiteTick(ServerPlayer p,Kite k,long now){
        int elapsed=(int)(now-k.launchTime);
        if(!ready(p)||elapsed<0||elapsed>FLIGHT_TICKS || p.position().distanceToSqr(k.start)>100){
            KITES.remove(p);return;
        }
        if(elapsed==0 || elapsed%2!=0)return;
        Vec3 a=k.at((elapsed-2)/(double)FLIGHT_TICKS),b=k.at(elapsed/(double)FLIGHT_TICKS);
        var level=p.serverLevel();
        if(!level.hasChunkAt(BlockPos.containing(a)) || !level.hasChunkAt(BlockPos.containing(b)) ||
                level.clip(new ClipContext(a,b,ClipContext.Block.COLLIDER,ClipContext.Fluid.NONE,p)).getType()!=HitResult.Type.MISS){
            KITES.remove(p);say(p,"yasuo.caught");return;
        }
        Vec3 v=b.subtract(a).scale(.5);
        level.sendParticles(p,Runeterra.PAPER_KITE.get(),false,a.x,a.y,a.z,0,v.x,v.y,v.z,1);
        if(elapsed==FLIGHT_TICKS){
            KITES.remove(p);
            double off=k.aim+k.breeze;
            if(Math.abs(off)>.85){say(p,off>0?"yasuo.right":"yasuo.left");return;}
            Sidepaths.data(p).putLong("YasuoSpool",k.spool.asLong());perform(p,3,true);say(p,"yasuo.landed");
        }
    }
    private static int stringAt(ServerPlayer p,List<BlockPos> m){
        for(int i=1;i<=3;i++)if(near(p,m.get(i+1)))return i;
        return 0;
    }
    private static int progress(ServerPlayer p){return Math.clamp(Sidepaths.data(p).getInt("SonaEcho"),0,4);}
    private static void hall(ServerPlayer p,List<BlockPos> m){
        var d=Sidepaths.data(p);
        if(!p.isShiftKeyDown() && near(p,m.getFirst())){
            if(!d.contains("SonaScore",Tag.TAG_INT))d.putInt("SonaScore",1+Long.bitCount(m.getFirst().asLong())%2);
            MUSIC.put(p,new Performance(p,false));say(p,"sona.score",notes(SCORES[score(p)]));return;
        }
        if(!d.contains("SonaScore",Tag.TAG_INT)){hint(p,"sona.lesson",m.getFirst());return;}
        var old=KEYS.get(p);
        boolean practice=old!=null && old.practice>=0 && old.positions.equals(m);
        int n=practice?old.practice:progress(p);
        if(n==4 && d.getBoolean("sona") && !p.isShiftKeyDown() && near(p,m.get(1))){
            var session=new Keyboard(m,p);session.practice=0;KEYS.put(p,session);
            say(p,"sona.practice",notes(SCORES[score(p)]));return;
        }
        if(n==4){
            if(!p.isShiftKeyDown()&&near(p,m.getLast())){Sidepaths.award(p,"sona");jointHint(p,"sona");}
            else hint(p,"sona.end",m.getLast());
            return;
        }
        if(p.isShiftKeyDown()){say(p,"sona.echo",notes(SCORES[score(p)]),n);hint(p,"sona.keys",m.get(SCORES[score(p)][3-n]+1));return;}
        int key=stringAt(p,m);
        if(!near(p,m.get(1))&&key==0){hint(p,"sona.balcony",m.get(1));return;}
        if(old==null||!old.positions.equals(m)){
            KEYS.put(p,new Keyboard(m,p));say(p,"sona.ready",notes(SCORES[score(p)]),n);return;
        }
        if(key!=0 && p.onGround())pluck(p,key);else say(p,"sona.echo",notes(SCORES[score(p)]),n);
    }
    private static void pluck(ServerPlayer p,int note){
        var keyboard=KEYS.get(p);
        if(keyboard==null)return;
        int n=keyboard.practice>=0?keyboard.practice:progress(p);
        if(n>=4)return;
        // Landing near a step and the following small hop can both report the same string.
        long now=p.level().getGameTime();
        if(keyboard.lastString==note && now-keyboard.lastPluck<20)return;
        keyboard.lastString=note;keyboard.lastPluck=now;
        perform(p,note,false);
        if(SCORES[score(p)][3-n]!=note){say(p,"sona.discord",note,n);return;}
        n++;
        if(keyboard.practice>=0)keyboard.practice=n;
        else Sidepaths.data(p).putInt("SonaEcho",n);
        if(n==4){KEYS.remove(p);say(p,"sona.resolved");}
        else say(p,"sona.note",note,n);
    }
    private static void keysTick(ServerPlayer p,Keyboard k,long now){
        if(!ready(p)||now-k.opened>3600 || p.position().distanceToSqr(Vec3.atBottomCenterOf(k.positions.get(3)))>625){
            KEYS.remove(p);return;
        }
        int note=stringAt(p,k.positions);
        if(note!=0 && !k.grounded && p.onGround())pluck(p,note);
        k.grounded=p.onGround();
        if(p.tickCount%24!=0)return;
        for(int i=1;i<=3;i++){
            var b=Vec3.atBottomCenterOf(k.positions.get(i+1));
            for(int j=0;j<i;j++)p.serverLevel().sendParticles(p,ParticleTypes.NOTE,false,b.x,b.y+.3+j*.28,b.z,0,i/6.,0,0,1);
        }
        if(note!=0)p.displayClientMessage(Sidepaths.msg("sona.string",note),true);
    }
    static void tick(ServerPlayer p){
        long now=p.level().getGameTime();
        var k=KITES.get(p);if(k!=null)kiteTick(p,k,now);
        var keys=KEYS.get(p);if(keys!=null)keysTick(p,keys,now);
        var music=MUSIC.get(p);if(music==null)return;
        if(!ready(p)||p.position().distanceToSqr(music.seat)>64||now<music.start){MUSIC.remove(p);return;}
        if(now-music.start<music.beat*10L)return;
        var a=SCORES[score(p)];int i=music.beat++;
        perform(p,a[i],music.duet);
        if(music.duet){
            perform(p,a[3-i],false);
            p.displayClientMessage(Sidepaths.msg("duet.bar",a[i],a[3-i]),true);
        }else p.displayClientMessage(Sidepaths.msg("sona.beat",i+1,a[i]),true);
        if(music.beat==4)MUSIC.remove(p);
    }
}
