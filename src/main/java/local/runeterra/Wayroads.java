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
    private static RoadCourse.Point coursePoint(BlockPos pos) {
        return new RoadCourse.Point(pos.getX(), pos.getY(), pos.getZ());
    }

    private static List<RoadCourse.Point> course(PoolElementStructurePiece piece, BlockPos origin, int[][] points) {
        return java.util.Arrays.stream(points).map(v -> coursePoint(point(piece,origin,v))).toList();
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
        var main=course(piece,origin,road.main);
        var cut=course(piece,origin,road.cut);
        var leg=RoadCourse.guide(main,cut,feet.x-0.5,feet.y,feet.z-0.5);
        if(leg==null || leg.distance()>100)return false;
        if(!built) {
            player.sendSystemMessage(Sidepaths.msg("roads.legacy"));
            bearing(player,door);
            return true;
        }
        var target=new BlockPos(leg.point().x(),leg.point().y(),leg.point().z());
        long meters=Math.round(Math.sqrt(feet.distanceToSqr(Vec3.atBottomCenterOf(target))));
        String key="roads."+route.hero()+"."+(leg.shortcut()?"cut":Integer.toString(leg.mainIndex()));
        player.sendSystemMessage(Sidepaths.msg("roads.next",Sidepaths.msg(key),meters));
        bearing(player,target);
        return true;
    }
}
