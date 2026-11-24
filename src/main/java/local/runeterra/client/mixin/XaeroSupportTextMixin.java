package local.runeterra.client.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.locale.Language;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;

@Pseudo
@Mixin(targets = "xaero.lib.client.gui.widget.online.TextWidget", remap = false)
abstract class XaeroSupportTextMixin {
    @Unique private static final String runeterra$supportPrefix = "Give $1/month to keep this mod alive: ";

    // Xaero measures and renders the downloaded label as plain text. Keep its link and style intact.
    @ModifyExpressionValue(method = {"getText", "getW", "getScaledOffsetX"},
            at = @At(value = "FIELD", target = "Lxaero/lib/client/gui/widget/online/TextWidget;text:Ljava/lang/String;"), require = 0)
    private String runeterra$localizeSupportText(String text) {
        if (text == null || !text.contains(runeterra$supportPrefix)) return text;
        String prefix = Language.getInstance().getOrDefault("runeterra.xaero.support_prefix", runeterra$supportPrefix);
        return text.replace(runeterra$supportPrefix, prefix);
    }
}
