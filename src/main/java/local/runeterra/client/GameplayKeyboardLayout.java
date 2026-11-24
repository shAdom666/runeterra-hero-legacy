package local.runeterra.client;

import com.mojang.logging.LogUtils;
import com.sun.jna.Native;
import com.sun.jna.Platform;
import com.sun.jna.Pointer;
import com.sun.jna.platform.win32.COM.Unknown;
import com.sun.jna.platform.win32.Guid.GUID;
import com.sun.jna.platform.win32.Ole32;
import com.sun.jna.platform.win32.User32;
import com.sun.jna.platform.win32.WinDef.HKL;
import com.sun.jna.ptr.PointerByReference;
import com.sun.jna.win32.StdCallLibrary;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.ScreenEvent;

@EventBusSubscriber(modid = "runeterra", value = Dist.CLIENT)
public final class GameplayKeyboardLayout {
    private static boolean playing;
    private static boolean unavailable;
    private static HKL previous, controls;

    private GameplayKeyboardLayout() {}

    @SubscribeEvent
    public static void tick(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        update(mc.player != null && mc.screen == null);
    }

    @SubscribeEvent
    public static void openingScreen(ScreenEvent.Opening event) {
        update(false);
    }

    private static void update(boolean active) {
        if (!Platform.isWindows() || unavailable || playing == active) return;
        playing = active;
        try {
            if (active) enterGameplay();
            else restore();
        } catch (RuntimeException | LinkageError error) {
            unavailable = true;
            LogUtils.getLogger().warn("Could not switch the game window's keyboard layout", error);
        }
    }

    // Sogou can block the GLFW event loop waiting for its cross-process dictionary
    // mutex on a movement keystroke. Select an already-loaded non-IME layout on the
    // calling window thread only. Flags 0 avoid reordering layouts or changing defaults.
    private static void enterGameplay() {
        User32 user = User32.INSTANCE;
        HKL current = user.GetKeyboardLayout(0);
        if (current == null || current.getLanguageIdentifier() != 0x0804) return;
        int count = user.GetKeyboardLayoutList(0, null);
        if (count <= 0) return;
        HKL[] layouts = new HKL[count];
        int copied = user.GetKeyboardLayoutList(count, layouts);
        for (int i = 0; i < copied; i++) {
            HKL layout = layouts[i];
            if (layout.getLanguageIdentifier() != 0x0409) continue;
            HKL old = Switcher.API.ActivateKeyboardLayout(layout, 0);
            if (old != null) {
                previous = old;
                controls = layout;
                LogUtils.getLogger().debug("Selected the gameplay keyboard layout for the Minecraft window");
            }
            return;
        }
    }

    private static void restore() {
        if (previous == null) return;
        // Respect a layout the player explicitly selected while playing.
        if (controls.equals(User32.INSTANCE.GetKeyboardLayout(0))) {
            if (MicrosoftPinyin.select(previous)) {
                LogUtils.getLogger().debug("Selected Microsoft Pinyin for text input in the Minecraft window");
            } else {
                // Loading the default Chinese profile here can re-enter the blocked
                // Sogou dictionary on the first chat keystroke. Keep paste available.
                Switcher.API.ActivateKeyboardLayout(controls, 0);
                LogUtils.getLogger().debug("Using the direct keyboard layout for Minecraft text input");
            }
        }
        previous = null;
        controls = null;
    }

    private interface Switcher extends StdCallLibrary {
        Switcher API = Native.load("user32", Switcher.class);
        HKL ActivateKeyboardLayout(HKL layout, int flags);
    }

    private static final class MicrosoftPinyin extends Unknown {
        private static final GUID PROFILES = new GUID("{33C53A50-F456-4884-B049-85FD643ECFED}");
        private static final GUID PROFILE_MGR = new GUID("{71C6E74C-0F28-11D8-A82A-00065B84435C}");
        private static final GUID SERVICE = new GUID("{81D4E9C9-1D3B-41BC-9E6C-4B40BF79E35E}");
        private static final GUID PROFILE = new GUID("{FA550B04-5AD7-411F-A5AC-CA038EC515D7}");

        private MicrosoftPinyin(Pointer pointer) { super(pointer); }

        static boolean select(HKL language) {
            Ole32 ole = Ole32.INSTANCE;
            int init = ole.CoInitializeEx(null, Ole32.COINIT_APARTMENTTHREADED).intValue();
            if (init < 0 && init != 0x80010106) return false; // Existing MTA can also use TSF.
            try {
                var out = new PointerByReference();
                if (ole.CoCreateInstance(PROFILES, null, 1, PROFILE_MGR, out).intValue() != 0) return false;
                var manager = new MicrosoftPinyin(out.getValue());
                try {
                    // Stage only an already-enabled TIP for the calling thread, then
                    // activate its language. Never enable a system-wide profile.
                    if (!manager.activate(4)) return false; // TF_IPPMF_DONTCARECURRENTINPUTLANGUAGE
                    if (Switcher.API.ActivateKeyboardLayout(language, 0) == null) return false;
                    return manager.activate(0);
                } finally {
                    manager.Release();
                }
            } finally {
                if (init >= 0) ole.CoUninitialize();
            }
        }

        private boolean activate(int flags) {
            // ITfInputProcessorProfileMgr::ActivateProfile follows IUnknown's three methods.
            return _invokeNativeInt(3, new Object[]{getPointer(), 1, (short)0x0804,
                    SERVICE, PROFILE, null, flags}) == 0;
        }
    }
}
