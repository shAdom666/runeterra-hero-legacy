package local.runeterra;

import java.util.List;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.levelgen.structure.Structure;

public final class MentorCompass extends Item {
    static final TagKey<Structure> HOMES = TagKey.create(Registries.STRUCTURE,
            ResourceLocation.fromNamespaceAndPath("runeterra", "mentor_homes"));
    // Vanilla counts placement-region rings here, not chunks.
    private static final int SEARCH_RINGS = 3;
    private static final int COOLDOWN_TICKS = 20 * 20;
    private static final String TEXT = "item.runeterra.mentor_compass.";

    public MentorCompass(Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext context, List<Component> lines, TooltipFlag flag) {
        lines.add(Component.translatable(TEXT + "hint"));
        lines.add(Component.translatable(TEXT + "chronicle"));
        lines.add(Sidepaths.msg("tooltip"));
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (level instanceof ServerLevel server && !player.getCooldowns().isOnCooldown(this)) {
            if (hand == InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.FEATHER)
                    && player instanceof net.minecraft.server.level.ServerPlayer traveler) {
                Sidepaths.use(traveler);
                player.getCooldowns().addCooldown(this, 4);
            } else if (hand == InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.TORCH)
                    && player instanceof net.minecraft.server.level.ServerPlayer traveler) {
                EstateChronicle.use(traveler, player.isShiftKeyDown());
                player.getCooldowns().addCooldown(this, 8);
            } else if (player.isShiftKeyDown()) {
                player.sendSystemMessage(Component.translatable(TEXT + "guide"));
                for (Champion hero : Champion.ALL) {
                    player.sendSystemMessage(Component.translatable(TEXT + "entry",
                            Component.translatable("entity.runeterra." + hero.id),
                            Component.translatable("landmark.runeterra." + hero.id)));
                }
                if (player instanceof net.minecraft.server.level.ServerPlayer traveler) Expedition.journal(traveler);
                player.getCooldowns().addCooldown(this, 20);
            } else if (server.dimension() != Level.OVERWORLD) {
                player.displayClientMessage(Component.translatable(TEXT + "dimension"), true);
            } else {
                player.getCooldowns().addCooldown(this, COOLDOWN_TICKS);
                if (player instanceof net.minecraft.server.level.ServerPlayer traveler && hand == InteractionHand.MAIN_HAND
                        && player.getOffhandItem().is(net.minecraft.world.item.Items.PAPER)) {
                    player.sendSystemMessage(locateChapter(server, traveler));
                } else if (hand == InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.SPYGLASS)
                        && player instanceof net.minecraft.server.level.ServerPlayer traveler && Sidepaths.data(traveler).getBoolean("lux")) {
                    var notes = Sidepaths.data(traveler);
                    if (notes.contains("GarenGate",net.minecraft.nbt.Tag.TAG_LONG)) {
                        var gate = net.minecraft.core.BlockPos.of(notes.getLong("GarenGate"));
                        player.sendSystemMessage(Sidepaths.msg("garen.known",gate.getX(),gate.getZ()));
                    } else {
                        var result = locateEstate(server, player, "garen_keep");
                        player.sendSystemMessage(result == null ? Sidepaths.msg("garen.missing") : result);
                    }
                 } else if (hand==InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.MAP)
                        && player instanceof net.minecraft.server.level.ServerPlayer traveler) {
                    String target=SurveyAtlas.destination(traveler);
                    if(target==null) player.sendSystemMessage(Sidepaths.msg("atlas.bearing"));
                    else {
                        var result=locateEstate(server,player,target);
                        player.sendSystemMessage(result==null?Sidepaths.msg("eclipse.missing",Component.translatable("structure.runeterra."+target)):result);
                    }
                } else if (hand==InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.CHAIN)
                        && player instanceof net.minecraft.server.level.ServerPlayer traveler) {
                    String target=Deepworks.destination(traveler);
                    if(target==null) player.sendSystemMessage(Sidepaths.msg("deep.bearing"));
                    else {
                        var result=locateEstate(server,player,target);
                        player.sendSystemMessage(result==null?Sidepaths.msg("eclipse.missing",Component.translatable("structure.runeterra."+target)):result);
                    }
                } else if (hand==InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.COPPER_INGOT)
                        && player instanceof net.minecraft.server.level.ServerPlayer traveler) {
                    String target=Eclipse.destination(traveler);
                    if(target==null) player.sendSystemMessage(Sidepaths.msg("eclipse.bearing"));
                    else {
                        var result=locateEstate(server,player,target);
                        player.sendSystemMessage(result==null?Sidepaths.msg("eclipse.missing",Component.translatable("structure.runeterra."+target)):result);
                    }
                } else if (hand==InteractionHand.MAIN_HAND && player.getOffhandItem().is(net.minecraft.world.item.Items.AMETHYST_SHARD)
                        && player instanceof net.minecraft.server.level.ServerPlayer traveler && WindStrings.destination(traveler)!=null) {
                    var target=WindStrings.destination(traveler);
                    var result=locateEstate(server,player,target);
                    player.sendSystemMessage(result==null?Sidepaths.msg("duet.missing",Component.translatable("structure.runeterra."+target)):result);
                } else player.sendSystemMessage(locate(server, player));
            }
        }
        return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
    }

    private static Component locateChapter(ServerLevel level, net.minecraft.server.level.ServerPlayer player) {
        var goal=Expedition.destination(player);
        if (goal==null) return Component.literal("十四卷行记均已归档。收起副手的纸即可寻找最近的导师。");
        var result=locateEstate(level,player,goal.structure());
        if (result!=null) return result;
        return Component.literal("盟约寻路 · "+goal.title()+"：此处未探测到目标领地。移动到其他区域再试。");
    }

    private static Component locateEstate(ServerLevel level,Player player,String structure) {
        var id=ResourceLocation.fromNamespaceAndPath("runeterra",structure);
        var registry=level.registryAccess().registryOrThrow(Registries.STRUCTURE);
        var holder=registry.getHolder(net.minecraft.resources.ResourceKey.create(Registries.STRUCTURE,id));
        if (holder.isPresent() && level.structureManager().shouldGenerateStructures()) {
            var found=level.getChunkSource().getGenerator().findNearestMapStructure(level,
                    net.minecraft.core.HolderSet.direct(holder.get()),player.blockPosition(),SEARCH_RINGS,false);
            if (found!=null) return Component.translatable(TEXT+"found",Component.translatable(id.toLanguageKey("structure")),
                    found.getFirst().getX(),found.getFirst().getZ());
        }
        return null;
    }

    private static Component locate(ServerLevel level, Player player) {
        var homes = level.registryAccess().registryOrThrow(Registries.STRUCTURE).getTag(HOMES);
        if (homes.isPresent() && level.structureManager().shouldGenerateStructures()) {
            var match = level.getChunkSource().getGenerator().findNearestMapStructure(
                    level, homes.get(), player.blockPosition(), SEARCH_RINGS, false);
            if (match != null) {
                var id = match.getSecond().unwrapKey().orElseThrow().location();
                var pos = match.getFirst();
                return Component.translatable(TEXT + "found", Component.translatable(id.toLanguageKey("structure")),
                        pos.getX(), pos.getZ());
            }
        }
        return Component.translatable(TEXT + "missing");
    }
}
