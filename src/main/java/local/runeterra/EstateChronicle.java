package local.runeterra;

import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Map;
import java.util.Objects;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.Filterable;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.WrittenBookContent;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.items.ItemHandlerHelper;

/** Observations belong to the traveler. Only the saved structure pieces determine the route. */
final class EstateChronicle {
    private static final String KEY = "RuneterraRebuiltEstateChronicles";
    record Clue(String tile, int x, int y, int z, String gaze, String hint, String text) implements Expedition.Point {
        public String name() { return hint; }

        boolean visible(ServerPlayer player, BlockPos target) {
            BlockPos feet = player.blockPosition();
            int dx = feet.getX() - target.getX(), dz = feet.getZ() - target.getZ();
            return dx * dx + dz * dz <= 16 && Math.abs(feet.getY() - target.getY()) <= 2;
        }
    }
    record Chapter(String title, Clue[] clues) {}
    private static final Map<String, Chapter> CHAPTERS;
    static {
        try (var reader = new InputStreamReader(Objects.requireNonNull(EstateChronicle.class.getResourceAsStream(
                "/assets/runeterra/rebuilt_chronicles.json")), StandardCharsets.UTF_8)) {
            CHAPTERS = new Gson().fromJson(reader, new TypeToken<Map<String, Chapter>>() {}.getType());
        } catch (java.io.IOException e) { throw new ExceptionInInitializerError(e); }
    }

    static void use(ServerPlayer player, boolean directions) {
        if (player.level().dimension() != Level.OVERWORLD) {
            tell(player, "请在主世界的导师领地记录见闻。");
            return;
        }
        var start = Expedition.localStart(player, player.blockPosition());
        var route = Expedition.route(player, start);
        var chapter = route == null ? null : CHAPTERS.get(route.hero());
        if (chapter == null) {
            tell(player, "领地纪事 · 先收起副手火把，用导师罗盘寻找驻地。进入主楼后沿门内横廊探索。");
            return;
        }
        var persisted = Trial.data(player);
        CompoundTag progress = persisted.getCompound(KEY);
        int step = progress.getInt(route.hero());
        if (step == chapter.clues.length) {
            tell(player, "《" + chapter.title + "》已入册。末页记着：" + chapter.clues[step - 1].text);
            return;
        }
        if (step < 0 || step > chapter.clues.length) {
            tell(player, "此篇纪事的记录无法读取，原记录已保留。");
            return;
        }
        Clue clue = chapter.clues[step];
        BlockPos target = Expedition.position(start, clue);
        if (target == null) {
            tell(player, "这座旧领地没有本篇所需的主楼游廊。可到新生成的同类领地继续。");
            return;
        }
        if (directions || !clue.visible(player, target)) {
            tell(player, "《" + chapter.title + "》 " + (step + 1) + "/3 · " + clue.hint);
            if (directions) {
                BlockPos delta = target.subtract(player.blockPosition());
                tell(player, "相对脚下：" + offset(delta.getX(), "东", "西") + "，"
                        + offset(delta.getZ(), "南", "北") + "，" + offset(delta.getY(), "上", "下") + "。");
            }
            return;
        }
        if (clue.gaze.equals("up") && player.getXRot() > -18) {
            tell(player, "已到观景处，抬头再记一笔。");
            return;
        }
        if (clue.gaze.equals("down") && player.getXRot() < 18) {
            tell(player, "已到观景处，低头再记一笔。");
            return;
        }
        progress.putInt(route.hero(), step + 1);
        persisted.put(KEY, progress);
        tell(player, "《" + chapter.title + "》 " + (step + 1) + "/3 · " + clue.text);
        if (step + 1 < chapter.clues.length) {
            tell(player, "下一处 · " + chapter.clues[step + 1].hint);
        } else {
            var pages = Arrays.stream(chapter.clues).map(c -> Filterable.passThrough((Component) Component.literal(c.text))).toList();
            var book = new ItemStack(Items.WRITTEN_BOOK);
            book.set(DataComponents.WRITTEN_BOOK_CONTENT, new WrittenBookContent(Filterable.passThrough(chapter.title),
                    player.getGameProfile().getName(), 0, pages, true));
            ItemHandlerHelper.giveItemToPlayer(player, book);
        }
    }

    private static String offset(int n, String positive, String negative) {
        return n == 0 ? "齐平" : (n > 0 ? positive : negative) + Math.abs(n) + "格";
    }

    private static void tell(ServerPlayer p, String message) {
        p.sendSystemMessage(Component.literal(message));
    }
}
