package local.runeterra;

import com.google.gson.Gson;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.minecraft.world.phys.Vec3;

/** The same local coordinates feed the template writer and the hand-held compass. */
final class Wayroads {
    private record Road(String estate, String next, int[][] main, int[][] cut, int[] inside) {}
    private record Leg(BlockPos target, int index, double distance) {}
    private static final Map<String,Road> ROADS;
    static {
        try (var reader = new InputStreamReader(Objects.requireNonNull(Wayroads.class.getResourceAsStream(
                "/assets/runeterra/routes/wayroads.json")), StandardCharsets.UTF_8)) {
            var type = new com.google.gson.reflect.TypeToken<Map<String,Road>>() {}.getType();
            ROADS = Map.copyOf(new Gson().<Map<String,Road>>fromJson(reader,type));
        } catch (java.io.IOException e) { throw new ExceptionInInitializerError(e); }
    }
    private static BlockPos point(PoolElementStructurePiece piece, BlockPos origin, int[] v) {
        return origin.offset(new BlockPos(v[0],v[1],v[2]).rotate(piece.getRotation()));
    }
    private static Leg nearest(List<BlockPos> path, Vec3 feet) {
        Leg best=null;
        for (int i=1; i<path.size(); i++) {
            var a=Vec3.atBottomCenterOf(path.get(i-1));
            var b=Vec3.atBottomCenterOf(path.get(i));
            var line=b.subtract(a);
            double t=Math.clamp(feet.subtract(a).dot(line)/line.lengthSqr(),0,1);
            double d=feet.distanceToSqr(a.add(line.scale(t)));
            int target=feet.distanceToSqr(b)<9 && i+1<path.size()?i+1:i;
            if(best==null || d<best.distance) best=new Leg(path.get(target),target,d);
        }
        return best;
    }

    private static final String BOOK = "RuneterraWaybook";
    private static void onward(ServerPlayer player, String hero, Road road, CompoundTag book) {
        player.sendSystemMessage(Sidepaths.msg("roads.link."+hero));
        if(book.contains(road.next,Tag.TAG_LONG)) {
            player.sendSystemMessage(Sidepaths.msg("roads.known"));
            bearing(player,BlockPos.of(book.getLong(road.next)));
        }
    }
    private static void bearing(ServerPlayer player, BlockPos point) {
        Sidepaths.bearing(player,point,"roads.bearing","roads.coordinates");
    }
    static void recall(ServerPlayer player) {
        if(!player.isShiftKeyDown())return;
        var book=Trial.data(player).getCompound(BOOK);
        var hero=book.getString("From");
        var road=ROADS.get(hero);
        if(road!=null)onward(player,hero,road,book);
    }

    static boolean guide(ServerPlayer player, Expedition.Route route, StructureStart start) {
        if(route==null)return false;
        var road=ROADS.get(route.hero());
        if(road==null)return false;
        var last=road.main[road.main.length-1];
        var door=new GalleryWalk.Mark(last[0],last[1],last[2]).resolve(start,road.estate);
        if(door==null)return false;
        boolean built=false;
        PoolElementStructurePiece reference=null;
        for(var part:start.getPieces()) {
            if(part instanceof PoolElementStructurePiece p && p.getElement() instanceof EstateSection section) {
                if(reference==null)reference=p;
                if(section.templatePath().contains("/wayroads/")){ built=true; break; }
            }
        }
        if(reference==null)return false;
        var piece=reference;
        var origin=door.subtract(new BlockPos(last[0],last[1],last[2]).rotate(piece.getRotation()));
        var feet=player.position();
        var direction=Vec3.atBottomCenterOf(point(piece,origin,road.inside)).subtract(Vec3.atBottomCenterOf(door)).normalize();
        var offset=feet.subtract(Vec3.atBottomCenterOf(door));
        double inward=offset.dot(direction);
        if(inward>2.5 && offset.subtract(direction.scale(inward)).lengthSqr()<16)return false;
        if(offset.lengthSqr()<16) {
            if(player.isShiftKeyDown()) {
                var root=Trial.data(player);
                var book=root.getCompound(BOOK);
                book.putLong(route.hero(),door.asLong());
                book.putString("From",route.hero());
                root.put(BOOK,book);
                onward(player,route.hero(),road,book);
                player.sendSystemMessage(Sidepaths.msg("roads.return"));
            }
            return false;
        }
        var main=java.util.Arrays.stream(road.main).map(v->point(piece,origin,v)).toList();
        var cut=java.util.Arrays.stream(road.cut).map(v->point(piece,origin,v)).toList();
        var avenue=nearest(main,feet);
        var passage=nearest(cut,feet);
        if(Math.min(avenue.distance,passage.distance)>100)return false;
        if(!built) {
            player.sendSystemMessage(Sidepaths.msg("roads.legacy"));
            bearing(player,door);
            return true;
        }
        boolean shortcut=passage.distance+2.25<avenue.distance;
        var leg=shortcut?passage:avenue;
        player.sendSystemMessage(Sidepaths.msg("roads.next",Sidepaths.msg("roads."+route.hero()+"."+
                (shortcut?"cut":Integer.toString(leg.index))),Math.round(Math.sqrt(player.blockPosition().distSqr(leg.target)))));
        bearing(player,leg.target);
        return true;
    }
}
