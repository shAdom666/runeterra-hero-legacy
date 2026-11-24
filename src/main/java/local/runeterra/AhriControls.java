package local.runeterra;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterGuiLayersEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.settings.KeyConflictContext;
import net.neoforged.neoforge.network.PacketDistributor;
import org.lwjgl.glfw.GLFW;

@EventBusSubscriber(modid = "runeterra", value = Dist.CLIENT)
public final class AhriControls {
    private static final KeyMapping[] KEYS = {
            key("orb", GLFW.GLFW_KEY_Z), key("foxfire", GLFW.GLFW_KEY_X),
            key("charm", GLFW.GLFW_KEY_C), key("rush", GLFW.GLFW_KEY_V)
    };
    private static final ResourceLocation ICONS = ResourceLocation.fromNamespaceAndPath("runeterra", "textures/gui/ahri_spells.png");
    private static final ResourceLocation HERO_ICONS=ResourceLocation.fromNamespaceAndPath("runeterra","textures/gui/champion_spells.png");
    static final KeyMapping PANEL=key("career",ModList.get().isLoaded("iris") ? GLFW.GLFW_KEY_J : GLFW.GLFW_KEY_K);
    private static Network.SkillBar state;
    private static CompoundTag career;

    private static KeyMapping key(String name, int key) {
        return new KeyMapping("key.runeterra." + name, KeyConflictContext.IN_GAME,
                InputConstants.Type.KEYSYM, key, "key.categories.runeterra");
    }

    @EventBusSubscriber(modid = "runeterra", value = Dist.CLIENT, bus = EventBusSubscriber.Bus.MOD)
    public static final class Registration {
        @SubscribeEvent
        public static void keys(RegisterKeyMappingsEvent event) {
            for (KeyMapping key : KEYS) event.register(key);
            event.register(PANEL);
        }

        @SubscribeEvent
        public static void layer(RegisterGuiLayersEvent event) {
            event.registerAboveAll(ResourceLocation.fromNamespaceAndPath("runeterra", "ahri_spells"), AhriControls::draw);
        }
    }

    static void setState(Network.SkillBar newState) { state = newState; }
    static void profile(Network.Profile msg) {
        if (msg.view()==null) return;
        career=msg.view();
        Minecraft mc=Minecraft.getInstance();
        if (mc.player==null || mc.level==null) return;
        var hero=Champion.byId(career.getString("Hero"));
        if (mc.screen instanceof ChampionScreen screen && (msg.open()==0 || msg.open()==3 || hero!=Champion.AHRI))
            screen.update(career,msg.open());
        else if (msg.open()==3 || (hero!=Champion.AHRI && msg.open()>0))
            mc.setScreen(new ChampionScreen(career,hero));
        else if (mc.screen instanceof CareerScreen screen && hero==Champion.AHRI) screen.update(career,msg.open());
        else if (msg.open()>0) mc.setScreen(new CareerScreen(career,msg.open()==2));
    }
    static void action(int op,int slot,int choice) {
        PacketDistributor.sendToServer(new Network.CareerAction(op,slot,choice));
    }

    @SubscribeEvent
    public static void disconnect(ClientPlayerNetworkEvent.LoggingOut event) { state = null; career=null; }

    @SubscribeEvent
    public static void tick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        while (PANEL.consumeClick()) if (mc.player!=null && mc.screen==null) action(Career.OPEN,0,0);
        for (int slot = 0; slot < KEYS.length; slot++) {
            while (KEYS[slot].consumeClick()) {
                if (state == null || !state.active() || mc.player == null || mc.screen != null || mc.player.isSpectator()) continue;
                var input = mc.player.input;
                int forward = Boolean.compare(input.up, input.down);
                int left = Boolean.compare(input.left, input.right);
                PacketDistributor.sendToServer(new Network.Cast(slot, forward, left));
            }
        }
    }

    private static void draw(GuiGraphics gui, DeltaTracker ignored) {
        Minecraft mc = Minecraft.getInstance();
        if (state == null || !state.active() || mc.level == null || mc.player == null || mc.player.isSpectator()
                || mc.options.hideGui || mc.getDebugOverlay().showDebugScreen()) return;
        int x = 5;
        Champion hero=career==null ? Champion.AHRI : Champion.byId(career.getString("Hero"));
        int[] ranks=career!=null && (hero!=Champion.AHRI || career.getBoolean("Learned")) ? career.getIntArray("Ranks") : null;
        for (int slot = 0; slot < KEYS.length; slot++) {
            String binding = KEYS[slot].getTranslatedKeyMessage().getString();
            int width = Math.max(20, mc.font.width(binding) + 6);
            int center = x + width / 2;
            long ticks = Math.max(0, state.readyAt()[slot] - mc.level.getGameTime());
            gui.fill(x, 5, x + width, 37, 0xc9242036);
            if(hero==Champion.AHRI) gui.blit(ICONS, center - 8, 7, slot * 16, 0, 16, 16, 64, 16);
            else gui.blit(HERO_ICONS,center-8,7,slot*16,(hero.ordinal()-1)*16,16,16,64,(Champion.ALL.length-1)*16);
            boolean locked=ranks!=null && ranks.length==4 && ranks[slot]==0;
            if (locked) {
                gui.fill(x+1,6,x+width-1,24,0xd31c152d);
                gui.drawCenteredString(mc.font,"×",center,10,0xffaaa0b8);
            } else if (ticks > 0) {
                gui.fill(x + 1, 6, x + width - 1, 24, 0xbb1c152d);
                gui.drawCenteredString(mc.font, Long.toString((ticks + 19) / 20), center, 10, 0xffe7daf3);
            }
            gui.drawCenteredString(mc.font, binding, center, 26, 0xffffffff);
            if (slot == 3 && !locked && hero==Champion.AHRI) {
                for (int charge = 0; charge < Math.min(3, state.rushRemaining()); charge++) {
                    int pip = center - 7 + charge * 5;
                    gui.fill(pip, 22, pip + 4, 24, 0xffffdc98);
                }
            }
            x += width + 1;
        }
    }
}
