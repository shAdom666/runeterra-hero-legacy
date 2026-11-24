package local.runeterra;

import com.mojang.serialization.MapCodec;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;

final class EstateClearance extends StructureProcessor {
    static final EstateClearance INSTANCE = new EstateClearance();
    static final MapCodec<EstateClearance> CODEC = MapCodec.unit(() -> INSTANCE);

    @Override @Nullable
    public StructureBlockInfo process(LevelReader level, BlockPos origin, BlockPos pivot, StructureBlockInfo original,
                                      StructureBlockInfo placed, StructurePlaceSettings settings, @Nullable StructureTemplate template) {
        var bounds = settings.getBoundingBox();
        if (bounds != null && !bounds.isInside(placed.pos())) return null;
        // Level roads through soil and foliage without setting thousands of existing air blocks again.
        if (placed.state().isAir() && level.getBlockState(placed.pos()).isAir()) return null;
        return placed;
    }

    @Override
    protected StructureProcessorType<?> getType() { return Runeterra.CLEARANCE.get(); }
}
