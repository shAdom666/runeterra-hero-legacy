package local.runeterra;

import com.google.gson.Gson;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.ItemTags;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.StructureStart;
import net.neoforged.neoforge.items.ItemHandlerHelper;

/** A station is identified by its saved piece and rotated local position. Reading it never loads the destination. */
final class Expedition {
    interface Point {
        String tile();
        int x();
        int y();
        int z();
        String name();
    }
    record Field(String tile,int x,int y,int z,String name,String clue) implements Point {}
    record Stop(String tile,int x,int y,int z,String name,String action,String story, Field field) implements Point {}
    record Route(String hero, String structure, String title, String pair, String ending, Stop[] stops) {}
    private static final String KEY = "RuneterraExpedition";
    private static final Map<String,Route> ROUTES = new LinkedHashMap<>();
    static {
        try (var input = new InputStreamReader(Objects.requireNonNull(Expedition.class.getResourceAsStream(
                "/assets/runeterra/adventures.json")), StandardCharsets.UTF_8)) {
            for (Route route : new Gson().fromJson(input, Route[].class)) ROUTES.put(route.hero,route);
        } catch (java.io.IOException e) { throw new ExceptionInInitializerError(e); }
    }

    private static CompoundTag progress(ServerPlayer player) {
        var persisted = Trial.data(player);
        if (!persisted.contains(KEY,10)) persisted.put(KEY,new CompoundTag());
        return persisted.getCompound(KEY);
    }

    private static StructureStart localStart(ServerPlayer player, BlockPos pos) {
        return player.serverLevel().structureManager().getStructureWithPieceAt(pos,MentorCompass.HOMES);
    }

    private static BlockPos position(StructureStart start, Point stop) {
        for (var part : start.getPieces()) {
            if (part instanceof PoolElementStructurePiece piece && piece.getElement() instanceof EstateSection section
                    && section.templatePath().equals(stop.tile())) {
                return piece.getPosition().offset(new BlockPos(stop.x(),stop.y(),stop.z()).rotate(piece.getRotation()));
            }
        }
        return null;
    }

    private static Route route(ServerPlayer player, StructureStart start) {
        if (!start.isValid()) return null;
        var id=player.serverLevel().registryAccess().registryOrThrow(net.minecraft.core.registries.Registries.STRUCTURE)
                .getKey(start.getStructure());
        if (id==null || !id.getNamespace().equals("runeterra")) return null;
        return ROUTES.get(id.getPath().split("_",2)[0]);
    }

    static Route destination(ServerPlayer player) {
        var data=progress(player);
        Route first=null;
        for (Route route : ROUTES.values()) {
            if (data.getInt(route.hero)==4) continue;
            if (first==null) first=route;
            if (ROUTES.values().stream().anyMatch(other -> other.pair.equals(route.pair) && data.getInt(other.hero)==4))
                return route;
        }
        return first;
    }

    static void journal(ServerPlayer player) {
        var data=progress(player);
        var completed=ROUTES.values().stream().filter(r -> data.getInt(r.hero)==4).count();
        tell(player,"传承行记 · "+completed+"/14　每两位盟友合成一枚盟印；集齐七印，合写终章。");
        for (var r : ROUTES.values()) {
            int n=data.getInt(r.hero);
            tell(player,r.pair+" · "+r.title+"　"+(n==4 ? "已归档" : n+"/4 → "+r.stops[n].name));
        }
        var start=localStart(player,player.blockPosition());
        var r=route(player,start);
        if (r!=null) hint(player,start,r,data.getInt(r.hero));
    }

    static void read(ServerPlayer player, BlockPos pos) {
        var start=localStart(player,pos);
        var r=route(player,start);
        if (r==null) return;
        var data=progress(player);
        int n=data.getInt(r.hero);
        if (n==4) { tell(player,"《"+r.title+"》已归档。潜行使用导师罗盘可查看其余盟约。"); return; }
        var stop=r.stops[n];
        if (stop.field!=null && data.getInt(r.hero+"_survey")!=n+1) {
            if (pos.equals(position(start,stop.field))) {
                data.putInt(r.hero+"_survey",n+1);
                tell(player,stop.field.name+" · "+stop.field.clue);
            }
            hint(player,start,r,n);
            return;
        }
        if (!pos.equals(position(start,stop)) || !ready(player,stop.action)) {
            hint(player,start,r,n);
            return;
        }
        data.putInt(r.hero,n+1);
        tell(player,"《"+r.title+"》 "+(n+1)+"/4 · "+stop.story);
        if (n+1<4) { hint(player,start,r,n+1); return; }
        boolean paired=ROUTES.values().stream().filter(other -> other.pair.equals(r.pair))
                .allMatch(other -> data.getInt(other.hero)==4);
        if (paired) tell(player,"盟印点亮 · "+r.pair+"　"+r.ending);
        else ROUTES.values().stream().filter(other -> !other.hero.equals(r.hero) && other.pair.equals(r.pair))
                .forEach(other -> tell(player,"下一段盟约：《"+other.title+"》；从"+other.stops[0].name+"开始。"));
        if (ROUTES.size()==14 && !data.getBoolean("Epilogue") &&
                ROUTES.values().stream().allMatch(other -> data.getInt(other.hero)==4)) {
            data.putBoolean("Epilogue",true);
            var relic=new ItemStack(Items.BOOK);
            relic.set(DataComponents.CUSTOM_NAME,Component.literal("七印行记 · 十四人的归途"));
            ItemHandlerHelper.giveItemToPlayer(player,relic);
            tell(player,"终章 · 十四人的归途：七枚盟印连成归路。船队重返潮港，双堡重燃烽火；你写下最后一页，将十四位导师的盟约交给了下一位旅人。");
        }
    }

    private static boolean ready(ServerPlayer p,String action) {
        var held=p.getMainHandItem();
        return switch(action) {
            case "up" -> p.serverLevel().isDay();
            case "down" -> p.getXRot() > 20;
            case "empty" -> held.isEmpty();
            case "flower" -> held.is(ItemTags.FLOWERS);
            case "compass" -> held.is(Runeterra.MENTOR_COMPASS.get());
            default -> held.is(BuiltInRegistries.ITEM.get(ResourceLocation.withDefaultNamespace(action)));
        };
    }

    private static void hint(ServerPlayer p,StructureStart start,Route r,int n) {
        if (n>=4) return;
        var stop=r.stops[n];
        boolean needsSurvey=stop.field!=null && progress(p).getInt(r.hero+"_survey")!=n+1;
        Point next=needsSurvey ? stop.field : stop;
        var pos=position(start,next);
        if (pos==null) { tell(p,"此地沿用旧领地布局。请到新区块寻找带传承印台的领地。"); return; }
        if (needsSurvey) {
            tell(p,"外场勘察 → "+next.name()+" ["+pos.getX()+", "+pos.getY()+", "+pos.getZ()+"]　进入场地，右键印台读取线索。");
            return;
        }
        var action=switch(stop.action) {
            case "up" -> Component.literal("在白昼观测天际");
            case "down" -> Component.literal("俯视印台");
            case "empty" -> Component.literal("主手留空");
            case "flower" -> Component.literal("主手持花");
            case "compass" -> Runeterra.MENTOR_COMPASS.get().getDescription();
            default -> BuiltInRegistries.ITEM.get(ResourceLocation.withDefaultNamespace(stop.action)).getDescription();
        };
        p.sendSystemMessage(Component.literal(stop.story+" → "+stop.name+" ["+pos.getX()+", "+pos.getY()+", "+pos.getZ()+"]　")
                .append(action).append("，右键印台（物品保留）。"));
    }
    private static void tell(ServerPlayer p,String text) { p.sendSystemMessage(Component.literal(text)); }
}
