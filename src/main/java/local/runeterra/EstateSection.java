package local.runeterra;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElementType;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;

/** One chunk of an estate. Saved starts can restore its bounds before loading its block palette. */
final class EstateSection extends SinglePoolElement {
    static final MapCodec<EstateSection> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            ResourceLocation.CODEC.fieldOf("location").forGetter(s -> s.location),
            Codec.intRange(1,16).fieldOf("width").forGetter(s -> s.width),
            Codec.intRange(1,128).fieldOf("height").forGetter(s -> s.height),
            Codec.intRange(1,16).fieldOf("depth").forGetter(s -> s.depth)
    ).apply(i,EstateSection::new));

    private final int width, height, depth;
    private final ResourceLocation location;

    EstateSection(ResourceLocation template, int width, int height, int depth) {
        super(Either.left(template),MentorEstate.CLEARANCE,StructureTemplatePool.Projection.RIGID,Optional.empty());
        this.location = template;
        this.width = width;
        this.height = height;
        this.depth = depth;
    }

    String templatePath() { return location.getPath(); }

    @Override
    public Vec3i getSize(StructureTemplateManager templates, Rotation rotation) {
        return rotation == Rotation.CLOCKWISE_90 || rotation == Rotation.COUNTERCLOCKWISE_90
                ? new Vec3i(depth,height,width) : new Vec3i(width,height,depth);
    }

    static BoundingBox bounds(BlockPos corner, Rotation rotation, int width, int height, int depth) {
        var end = new BlockPos(width-1,height-1,depth-1).rotate(rotation);
        return BoundingBox.fromCorners(corner,corner.offset(end));
    }

    @Override
    public BoundingBox getBoundingBox(StructureTemplateManager templates, BlockPos corner, Rotation rotation) {
        return bounds(corner,rotation,width,height,depth);
    }

    @Override
    public boolean place(StructureTemplateManager templates, WorldGenLevel level, StructureManager structures,
                         ChunkGenerator generator, BlockPos offset, BlockPos pivot, Rotation rotation,
                         BoundingBox bounds, RandomSource random, LiquidSettings liquids, boolean keepJigsaws) {
        try {
            return super.place(templates,level,structures,generator,offset,pivot,rotation,bounds,random,liquids,keepJigsaws);
        } finally {
            // These authored tiles each finish in one chunk. Across all eighteen towns
            // their palettes contain millions of block entries; drop them after placement.
            if (location.getNamespace().equals("runeterra") && location.getPath().startsWith("precincts/")) {
                templates.remove(location);
            }
        }
    }

    @Override
    public StructurePoolElementType<?> getType() { return Runeterra.ESTATE_SECTION.get(); }
}
