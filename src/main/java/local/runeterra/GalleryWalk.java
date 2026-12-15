package local.runeterra;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/** A traveler uses the saved gallery pieces even in an already explored world. */
final class GalleryWalk {
    record Mark(int x, int y, int z) {
        BlockPos resolve(StructureStart start, String estate) {
            int tx = Math.floorDiv(x + 8, 16) * 16 - 8;
            int tz = Math.floorDiv(z + 8, 16) * 16 - 8;
            String name = "precincts/" + estate + "/galleries/" + tx + "_" + tz;
            for (var part : start.getPieces()) {
                if (part instanceof PoolElementStructurePiece p && p.getElement() instanceof EstateSection section
                        && section.templatePath().equals(name)) {
                    return p.getPosition().offset(new BlockPos(x-tx, y, z-tz).rotate(p.getRotation()));
                }
            }
            return null;
        }
    }

    private static final List<Mark> OBSERVATORY = List.of(new Mark(56,26,-22), new Mark(53,59,-18));
    private static final List<Mark> GARDEN = List.of(new Mark(34,25,21), new Mark(34,25,-2),
            new Mark(56,34,-2), new Mark(56,41,19));
    private record Exposure(BlockPos desk, int token, int pole, int phase) {}
    private static final Map<ServerPlayer, Exposure> CHARTS = new WeakHashMap<>();
    private static final Map<ServerPlayer, Flight> FLIGHTS = new WeakHashMap<>();

    static boolean use(ServerPlayer player, Expedition.Route route, StructureStart start) {
        if (route == null) return false;
        boolean lux = route.hero().equals("lux");
        boolean keep = route.hero().equals("garen");
        var marks=switch(route.hero()){
            case "ashe" -> SurveyAtlas.RIDGE;
            case "ezreal" -> SurveyAtlas.DIG;
            case "vi" -> Deepworks.PUMP;
            case "thresh" -> Deepworks.BELL;
            case "lux" -> OBSERVATORY;
            case "zyra" -> GARDEN;
            case "garen" -> WatchRelay.POSTS;
            case "leona" -> Eclipse.SUN;
            case "diana" -> Eclipse.MOON;
            case "yasuo" -> WindStrings.DOJO;
            case "sona" -> WindStrings.HALL;
            default -> List.<Mark>of();
        };
        if(marks.isEmpty())return false;
        var positions = new ArrayList<BlockPos>();
        for (var mark : marks) {
            var pos = mark.resolve(start, route.structure());
            if (pos == null) { say(player, "old"); return true; }
            positions.add(pos);
        }
        if(marks==SurveyAtlas.RIDGE)SurveyAtlas.lodge(player,positions);
        else if(marks==SurveyAtlas.DIG)SurveyAtlas.dig(player,positions);
        else if(marks==Deepworks.PUMP)Deepworks.pump(player,positions);
        else if(marks==Deepworks.BELL)Deepworks.bell(player,positions);
        else if(route.hero().equals("leona"))Eclipse.sun(player,positions);
        else if(route.hero().equals("diana"))Eclipse.moon(player,positions);
        else if(marks==WindStrings.DOJO||marks==WindStrings.HALL)WindStrings.use(player,positions,marks==WindStrings.DOJO);
        else if (keep) WatchRelay.use(player, positions);
        else if (lux) observatory(player, positions);
        else garden(player, positions);
        return true;
    }
    private static void say(ServerPlayer p, String key, Object... args) {
        p.sendSystemMessage(Sidepaths.msg(key,args));
    }
    private static boolean near(ServerPlayer p, BlockPos pos) {
        return p.position().distanceToSqr(Vec3.atBottomCenterOf(pos)) <= 10;
    }
    private static void hint(ServerPlayer p, String key, BlockPos dest) {
        say(p,key);
        if (p.isShiftKeyDown()) Sidepaths.bearing(p,dest);
    }
    private static void observatory(ServerPlayer p, List<BlockPos> points) {
        boolean plate = Sidepaths.data(p).getBoolean("LuxPlate");
        var low = points.getFirst(); var desk = points.getLast();
        if (p.isShiftKeyDown()) { hint(p,plate?"lux.up":"lux.low",plate?desk:low); return; }
        if (near(p,low)) {
            Sidepaths.data(p).putBoolean("LuxPlate",true);
            say(p,"lux.expose"); return;
        }
        if (plate && near(p,desk)) {
            var chart = new Exposure(desk,p.getRandom().nextInt(),p.getRandom().nextInt(5),0);
            CHARTS.put(p,chart);
            show(p,chart,0);
        } else hint(p,plate?"lux.up":"lux.low",plate?desk:low);
    }
    private static void show(ServerPlayer p, Exposure c, int mode) {
        var tag = new CompoundTag();
        tag.putInt("Token",c.token); tag.putInt("Pole",c.pole); tag.putInt("Phase",c.phase); tag.putInt("Mode",mode);
        PacketDistributor.sendToPlayer(p,new SideNetwork.View(2,tag));
    }
    static void chart(ServerPlayer p, int token, int action) {
        var c = CHARTS.get(p);
        if (c == null || c.token != token || !ready(p) || !near(p,c.desk)) return;
        if (action == 6) { CHARTS.remove(p); return; }
        if (action < 0 || action > 5 || p.getCooldowns().isOnCooldown(Runeterra.MENTOR_COMPASS.get())) return;
        p.getCooldowns().addCooldown(Runeterra.MENTOR_COMPASS.get(),2);
        if (action == 5) {
            var next = new Exposure(c.desk,c.token,c.pole,c.phase==1?2:1);
            CHARTS.put(p,next); show(p,next,1); return;
        }
        if (c.phase == 0) { show(p,c,2); return; }
        if (c.pole != action) { show(p,c,3); return; }
        Sidepaths.award(p,"lux");
        if (!Sidepaths.data(p).getBoolean("garen")) say(p,"garen.letter");
        show(p,c,4);
        CHARTS.remove(p);
    }
    private static boolean ready(ServerPlayer p) {
        return p.isAlive() && !p.isSpectator() && p.level().dimension()==Level.OVERWORLD && Sidepaths.equipped(p);
    }

    private static final class Flight {
        final List<BlockPos> points;
        Vec3 previous;
        int scent = 6, still;
        boolean open;
        Flight(List<BlockPos> points, Vec3 previous) { this.points=List.copyOf(points); this.previous=previous; }
        boolean onPath(Vec3 feet) {
            for (int i=1; i<points.size(); i++) {
                Vec3 a=Vec3.atBottomCenterOf(points.get(i-1)), b=Vec3.atBottomCenterOf(points.get(i));
                Vec3 line=b.subtract(a);
                double t=Math.clamp(feet.subtract(a).dot(line)/line.lengthSqr(),0,1);
                if (feet.distanceToSqr(a.add(line.scale(t)))<=30.25) return true;
            }
            return false;
        }
    }
    private static void moth(ServerPlayer p, int stage) {
        var tag=new CompoundTag();
        tag.putInt("Stage",stage);
        PacketDistributor.sendToPlayer(p,new SideNetwork.View(3,tag));
    }
    private static void garden(ServerPlayer p, List<BlockPos> points) {
        var flight = FLIGHTS.get(p);
        if (flight != null && !flight.points.equals(points)) { FLIGHTS.remove(p); moth(p,-1); flight=null; }
        if (flight == null) {
            if (p.isShiftKeyDown() || !near(p,points.getFirst())) { hint(p,"zyra.bed",points.getFirst()); return; }
            FLIGHTS.put(p,new Flight(points,p.position())); moth(p,0); say(p,"zyra.start"); return;
        }
        if (p.isShiftKeyDown() || !flight.open || !near(p,points.getLast())) {
            hint(p,flight.open?"zyra.top":"zyra.vent",flight.open?points.getLast():points.get(1)); return;
        }
        FLIGHTS.remove(p); moth(p,-1); Sidepaths.award(p,"zyra");
    }
    static void tick(ServerPlayer p) {
        if (p.tickCount % 5 != 0) return;
        var chart=CHARTS.get(p);
        if (chart!=null && (!ready(p)||!near(p,chart.desk))) {
            CHARTS.remove(p); show(p,chart,-1);
        }
        var f=FLIGHTS.get(p);
        if (f==null) return;
        double movement=p.position().distanceToSqr(f.previous);
        f.previous=p.position();
        boolean running=p.isSprinting() && movement>.12;
        if (!ready(p) || p.isInWater() || movement>49 || !f.onPath(p.position()) || (running && --f.scent<=0)) {
            FLIGHTS.remove(p); moth(p,-1); say(p,"zyra.return"); return;
        }
        if (running) p.displayClientMessage(Sidepaths.msg("zyra.scent",f.scent),true);
        if (!f.open && near(p,f.points.get(1))) {
            if (p.isShiftKeyDown() && movement<.04) {
                if (++f.still==6) { f.open=true; moth(p,1); say(p,"zyra.open"); }
            } else {
                f.still=0;
                if(p.tickCount%20==0) p.displayClientMessage(Sidepaths.msg("zyra.fold"),true);
            }
        } else f.still=0;
    }
}
