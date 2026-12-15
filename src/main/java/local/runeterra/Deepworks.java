package local.runeterra;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

final class Deepworks {
    static final List<GalleryWalk.Mark> PUMP = List.of(new GalleryWalk.Mark(-6,22,-47),
            new GalleryWalk.Mark(-6,29,-26), new GalleryWalk.Mark(8,42,-9));
    static final List<GalleryWalk.Mark> BELL = List.of(new GalleryWalk.Mark(20,17,-17),
            new GalleryWalk.Mark(-16,46,-12), new GalleryWalk.Mark(10,56,-12));

    private record Desk(BlockPos pos, int token) {}
    private static final Map<ServerPlayer,Desk> DESKS = new WeakHashMap<>();
    private static final Map<ServerPlayer,Line> LINES = new WeakHashMap<>();

    private static final class Line {
        final Vec3 origin, end, direction;
        final int depth;
        final double span;
        Vec3 previous;
        Line(List<BlockPos> marks, ServerPlayer p) {
            origin = Vec3.atBottomCenterOf(marks.get(1));
            end = Vec3.atBottomCenterOf(marks.getLast());
            Vec3 delta = end.subtract(origin).multiply(1,0,1);
            span = delta.length();
            direction = delta.normalize();
            depth = marks.get(1).getY() - marks.getFirst().getY();
            previous = p.position();
        }
        double travel(Vec3 pos) { return pos.subtract(origin).dot(direction); }
        int payout(Vec3 pos) { return (int)Math.round(Math.max(0,travel(pos))*2); }
        boolean onBridge(Vec3 pos) {
            double t = travel(pos);
            Vec3 axis = origin.lerp(end,Math.clamp(t/span,0,1));
            return t >= -3 && t <= span+3 && pos.subtract(axis).horizontalDistanceSqr() <= 9
                    && Math.abs(pos.y-axis.y) <= 5;
        }
    }

    static String destination(ServerPlayer p) {
        var d = Sidepaths.data(p);
        if (d.getBoolean("vi")==d.getBoolean("thresh")) return null;
        return d.getBoolean("vi") ? "thresh_belfry" : "vi_workshop";
    }
    private static void say(ServerPlayer p,String key,Object...args) { p.sendSystemMessage(Sidepaths.msg(key,args)); }
    private static boolean near(ServerPlayer p,BlockPos b) { return p.position().distanceToSqr(Vec3.atBottomCenterOf(b))<=7; }
    private static boolean ready(ServerPlayer p) {
        return p.isAlive() && !p.isSpectator() && p.level().dimension()==Level.OVERWORLD && Sidepaths.equipped(p);
    }
    private static void hint(ServerPlayer p,String key,BlockPos target) {
        say(p,key);
        if (p.isShiftKeyDown()) Sidepaths.bearing(p,target);
    }
    private static void sign(ServerPlayer p,String hero) {
        Sidepaths.award(p,hero);
        say(p,destination(p)==null?"deep.folio":"deep.link."+hero);
        say(p,"eclipse.return");
    }
    static void pump(ServerPlayer p,List<BlockPos> marks) {
        var d = Sidepaths.data(p);
        if (!d.getBoolean("PumpPrimed")) {
            if (!near(p,marks.getFirst()) || p.isShiftKeyDown()) { hint(p,"vi.entry",marks.getFirst()); return; }
            d.putBoolean("PumpPrimed",true);
            say(p,"vi.die");
        }
        if (d.getBoolean("PumpStamped")) {
            if (near(p,marks.getLast()) && !p.isShiftKeyDown()) sign(p,"vi");
            else hint(p,"vi.crane",marks.getLast());
        } else if (near(p,marks.get(1)) && !p.isShiftKeyDown()) {
            var desk = new Desk(marks.get(1),p.getRandom().nextInt());
            DESKS.put(p,desk); gauge(p,desk,0);
        } else hint(p,"vi.desk",marks.get(1));
    }
    private static void gauge(ServerPlayer p,Desk desk,int mode) {
        CompoundTag tag = new CompoundTag();
        tag.putInt("Token",desk.token); tag.putInt("Mode",mode);
        tag.putInt("A",Sidepaths.data(p).getInt("PumpLarge")); tag.putInt("B",Sidepaths.data(p).getInt("PumpSmall"));
        PacketDistributor.sendToPlayer(p,new SideNetwork.View(4,tag));
    }
    static void valve(ServerPlayer p,int token,int action) {
        var desk = DESKS.get(p);
        if (desk==null || token!=desk.token || !ready(p) || !near(p,desk.pos)) return;
        if (action==7) { DESKS.remove(p); return; }
        if (action<0 || action>6 || p.getCooldowns().isOnCooldown(Runeterra.MENTOR_COMPASS.get())) return;
        p.getCooldowns().addCooldown(Runeterra.MENTOR_COMPASS.get(),2);
        var d = Sidepaths.data(p);
        int a = Math.clamp(d.getInt("PumpLarge"),0,5), b = Math.clamp(d.getInt("PumpSmall"),0,3);
        switch(action) {
            case 0 -> a=5;
            case 1 -> b=3;
            case 2 -> { int n=Math.min(a,3-b); a-=n; b+=n; }
            case 3 -> { int n=Math.min(b,5-a); b-=n; a+=n; }
            case 4 -> a=0;
            case 5 -> b=0;
            case 6 -> {
                if (a!=4) { gauge(p,desk,2); return; }
                d.putBoolean("PumpStamped",true);
                gauge(p,desk,-1); DESKS.remove(p); say(p,"vi.crane"); return;
            }
        }
        d.putInt("PumpLarge",a); d.putInt("PumpSmall",b);
        gauge(p,desk,1);
    }

    static void bell(ServerPlayer p,List<BlockPos> marks) {
        var d = Sidepaths.data(p);
        if (!d.getBoolean("BellLedger")) {
            if (!near(p,marks.getFirst()) || p.isShiftKeyDown()) {hint(p,"thresh.entry",marks.getFirst());return;}
            d.putBoolean("BellLedger",true); say(p,"thresh.ledger");
        }
        if (d.getBoolean("BellSounded")) {
            if (near(p,marks.getLast()) && !p.isShiftKeyDown()) sign(p,"thresh");
            else hint(p,"thresh.end",marks.getLast());
            return;
        }
        var line = LINES.get(p);
        if (line!=null && !line.origin.equals(Vec3.atBottomCenterOf(marks.get(1)))) { LINES.remove(p); line=null; }
        if (line==null) {
            if (!near(p,marks.get(1)) || p.isShiftKeyDown()) {hint(p,"thresh.winch",marks.get(1));return;}
            line=new Line(marks,p); LINES.put(p,line); say(p,"thresh.hook",line.depth); return;
        }
        if (!line.onBridge(p.position()) || p.position().distanceToSqr(line.previous)>16) {
            LINES.remove(p); say(p,"thresh.lost"); return;
        }
        int n=line.payout(p.position());
        if (p.isShiftKeyDown()) {say(p,"thresh.scale",n,line.depth);return;}
        if (Math.abs(n-line.depth)>1) {say(p,n<line.depth?"thresh.short":"thresh.long",n,line.depth);return;}
        LINES.remove(p); d.putBoolean("BellSounded",true);
        p.playNotifySound(SoundEvents.BELL_BLOCK,SoundSource.BLOCKS,.6f,.6f); say(p,"thresh.hit");
    }
    static void tick(ServerPlayer p) {
        var desk=DESKS.get(p);
        if (desk!=null && (!ready(p)||!near(p,desk.pos))) {DESKS.remove(p);gauge(p,desk,-1);}
        var line=LINES.get(p);
        if (line==null) return;
        Vec3 pos=p.position();
        if (!ready(p) || !line.onBridge(pos) || pos.distanceToSqr(line.previous)>16) {
            LINES.remove(p);say(p,"thresh.lost");return;
        }
        line.previous=pos;
        if (p.tickCount%5==0) p.displayClientMessage(Sidepaths.msg("thresh.scale",line.payout(pos),line.depth),true);
    }
}
