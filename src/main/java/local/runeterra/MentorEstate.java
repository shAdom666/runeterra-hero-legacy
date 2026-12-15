package local.runeterra;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Holder;
import net.minecraft.core.QuartPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.NoiseBasedChunkGenerator;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.PiecesContainer;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePiecesBuilder;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElement;
import net.minecraft.world.level.levelgen.structure.pools.StructureTemplatePool;
import net.minecraft.world.level.levelgen.structure.templatesystem.LiquidSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorList;

final class MentorEstate extends Structure {
    private record Section(int x, int z, int width, int depth, boolean adventure, boolean gallery, boolean wayroad) {
        static final Codec<Section> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(-136,135).fieldOf("x").forGetter(Section::x),
                Codec.intRange(-136,135).fieldOf("z").forGetter(Section::z),
                Codec.intRange(1,16).fieldOf("width").forGetter(Section::width),
                Codec.intRange(1,16).fieldOf("depth").forGetter(Section::depth),
                Codec.BOOL.optionalFieldOf("adventure", false).forGetter(Section::adventure),
                Codec.BOOL.optionalFieldOf("gallery", false).forGetter(Section::gallery),
                Codec.BOOL.optionalFieldOf("wayroad", false).forGetter(Section::wayroad)
        ).apply(i, Section::new));
    }

    private record Moorings(int count, int height, BlockPos first, List<BlockPos> piers) {
        static final Codec<Moorings> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1,289).fieldOf("count").forGetter(Moorings::count),
                Codec.intRange(1,128).fieldOf("height").forGetter(Moorings::height),
                BlockPos.CODEC.fieldOf("first").forGetter(Moorings::first),
                BlockPos.CODEC.listOf().fieldOf("piers").forGetter(Moorings::piers)
        ).apply(i, Moorings::new));
    }

    static final MapCodec<MentorEstate> CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
            settingsCodec(i), ResourceLocation.CODEC.fieldOf("layout").forGetter(estate -> estate.layout),
            Codec.BOOL.optionalFieldOf("waterfront", false).forGetter(estate -> estate.waterfront),
            Section.CODEC.listOf().optionalFieldOf("sections",List.of()).forGetter(estate -> estate.sections),
            BlockPos.CODEC.listOf().optionalFieldOf("survey",List.of()).forGetter(estate -> estate.survey),
            BlockPos.CODEC.listOf().optionalFieldOf("piers",List.of()).forGetter(estate -> estate.piers),
            Codec.intRange(48,128).optionalFieldOf("section_height",64).forGetter(estate -> estate.sectionHeight),
            Moorings.CODEC.listOf().optionalFieldOf("previous_moorings",List.of()).forGetter(estate -> estate.previousMoorings),
            Codec.BOOL.optionalFieldOf("project_center",false).forGetter(estate -> estate.projectCenter),
            Section.CODEC.listOf().optionalFieldOf("approach", List.of()).forGetter(estate -> estate.approach),
            Section.CODEC.listOf().optionalFieldOf("main_hall", List.of()).forGetter(estate -> estate.mainHall),
            Codec.BOOL.optionalFieldOf("monumental", false).forGetter(estate -> estate.monumental)
    ).apply(i, MentorEstate::new));

    private static final int LEGACY_TILE = 25, LEGACY_ROWS = 4, LEGACY_HEIGHT = 48;
    private static final int WALKING_LEVEL = 8, FOOTING = 6, COAST_DEPTH = 22;
    static final Holder<StructureProcessorList> CLEARANCE =
            Holder.direct(new StructureProcessorList(List.of(EstateClearance.INSTANCE)));
    private static final ThreadLocal<Elevations> LAST_CANDIDATE = new ThreadLocal<>();
    private final ResourceLocation layout;
    private final boolean waterfront, projectCenter, monumental;
    private final List<Section> sections, approach, mainHall;
    private final List<BlockPos> survey, piers;
    private final int sectionHeight;
    private final List<Moorings> previousMoorings, waterfrontLayouts;
    private final List<StructurePoolElement> tiles;
    private final List<Section> footprints;

    private MentorEstate(StructureSettings settings, ResourceLocation layout, boolean waterfront,
                         List<Section> sections, List<BlockPos> survey, List<BlockPos> piers,
                         int sectionHeight, List<Moorings> previousMoorings, boolean projectCenter, List<Section> approach,
                         List<Section> mainHall, boolean monumental) {
        super(settings);
        this.layout = layout;
        this.waterfront = waterfront;
        this.projectCenter = projectCenter;
        this.sections = List.copyOf(sections);
        this.approach = List.copyOf(approach);
        this.mainHall = List.copyOf(mainHall);
        this.monumental = monumental;
        this.survey = List.copyOf(survey);
        this.piers = List.copyOf(piers);
        this.sectionHeight = sectionHeight;
        this.previousMoorings = List.copyOf(previousMoorings);
        var layouts = new ArrayList<>(previousMoorings);
        if (waterfront && !sections.isEmpty()) {
            var first = sections.getFirst();
            layouts.add(new Moorings(sections.size(),sectionHeight,new BlockPos(first.x,0,first.z),this.piers));
        }
        this.waterfrontLayouts = List.copyOf(layouts);
        var parts = new ArrayList<StructurePoolElement>();
        if (sections.isEmpty()) {
            var legacy = new ArrayList<Section>();
            for (int z = 0; z < LEGACY_ROWS; z++) for (int x = 0; x < LEGACY_ROWS; x++) {
                legacy.add(new Section(x * LEGACY_TILE - 50, z * LEGACY_TILE - 50, LEGACY_TILE, LEGACY_TILE, false, false, false));
                parts.add(element(layout, x, z));
            }
            this.footprints = List.copyOf(legacy);
        } else {
            var combined = new ArrayList<>(sections);
            combined.addAll(approach);
            combined.addAll(mainHall);
            this.footprints = List.copyOf(combined);
            for (var section : sections) {
                var location = layout.withSuffix("/" + section.x + "_" + section.z + (section.adventure ? "_adventure" : ""));
                parts.add(new EstateSection(location, section.width, sectionHeight, section.depth));
            }
            for (var section : approach) {
                var location = layout.withSuffix("/approach/" + section.x + "_" + section.z);
                parts.add(new EstateSection(location, section.width, sectionHeight, section.depth));
            }
            for (var section : mainHall) {
                String directory = section.wayroad ? "/wayroads/" : section.gallery ? "/galleries/" : monumental ? "/megastructures/" : "/halls/";
                var location = layout.withSuffix(directory + section.x + "_" + section.z);
                parts.add(new EstateSection(location, section.width, sectionHeight, section.depth));
            }
        }
        this.tiles = List.copyOf(parts);
    }

    private static StructurePoolElement element(ResourceLocation layout, int x, int z) {
        return StructurePoolElement.single(layout.withSuffix("/" + x + "_" + z).toString(), CLEARANCE)
                .apply(StructureTemplatePool.Projection.RIGID);
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext ctx) {
        int x = ctx.chunkPos().getMiddleBlockX(), z = ctx.chunkPos().getMiddleBlockZ();
        var sample = LAST_CANDIDATE.get();
        if (sample == null || !sample.matches(ctx, x, z)) {
            sample = new Elevations(ctx, x, z);
            LAST_CANDIDATE.set(sample);
        }
        var biome = ctx.biomeSource().getNoiseBiome(QuartPos.fromBlock(x), QuartPos.fromBlock(sample.middle),
                QuartPos.fromBlock(z), ctx.randomState().sampler());
        if (!ctx.validBiome().test(biome)) return Optional.empty();
        var rotation = Rotation.getRandom(ctx.random());
        if (waterfront && !sections.isEmpty() && ctx.chunkGenerator() instanceof NoiseBasedChunkGenerator
                && !sample.hasWaterInBay(ctx)) return Optional.empty();
        var grade = projectCenter ? OptionalInt.of(sample.middle) : sample.grade(ctx, survey, rotation, waterfront ? COAST_DEPTH : 5);
        if (grade.isEmpty()) return Optional.empty();
        int ground = waterfront && !sections.isEmpty() && ctx.chunkGenerator() instanceof NoiseBasedChunkGenerator
                ? Math.max(grade.getAsInt(),ctx.chunkGenerator().getSeaLevel()) : grade.getAsInt();
        int base = ground - WALKING_LEVEL;
        int height = sections.isEmpty() ? LEGACY_HEIGHT : sectionHeight;
        if (ground - 4 < ctx.heightAccessor().getMinBuildHeight()
                || base + height > ctx.heightAccessor().getMaxBuildHeight()) return Optional.empty();
        // Rotate the new sixteen-block lattice around its half-block center. Each section
        // stays in one terrain chunk for every compass orientation, including negative coordinates.
        boolean shiftX = rotation == Rotation.CLOCKWISE_90 || rotation == Rotation.CLOCKWISE_180;
        boolean shiftZ = rotation == Rotation.COUNTERCLOCKWISE_90 || rotation == Rotation.CLOCKWISE_180;
        var anchor = new BlockPos(x - (!sections.isEmpty() && shiftX ? 1 : 0), base,
                z - (!sections.isEmpty() && shiftZ ? 1 : 0));
        return Optional.of(new GenerationStub(new BlockPos(x, ground, z), builder -> addTiles(ctx, anchor, rotation, height, builder)));
    }

    private static int height(GenerationContext ctx, int x, int z, Heightmap.Types map) {
        return ctx.chunkGenerator().getFirstFreeHeight(x, z, map, ctx.heightAccessor(), ctx.randomState());
    }

    // Structure sets retry several mentors at the same candidate. Retain only that candidate's
    // point samples, without holding a level or noise generator alive across world reloads.
    private static final class Elevations {
        static final List<BlockPos> LEGACY_SURVEY = List.of(new BlockPos(-46,0,-46),new BlockPos(0,0,-46),
                new BlockPos(46,0,-46),new BlockPos(-46,0,0),new BlockPos(46,0,0),
                new BlockPos(-46,0,46),new BlockPos(0,0,46),new BlockPos(46,0,46));
        final WeakReference<ChunkGenerator> generator;
        final WeakReference<RandomState> random;
        final int x, z, middle, minY, maxY;
        final Map<Long,Integer> heights = new HashMap<>(), depths = new HashMap<>();

        Elevations(GenerationContext ctx, int x, int z) {
            this.x = x; this.z = z;
            generator = new WeakReference<>(ctx.chunkGenerator());
            random = new WeakReference<>(ctx.randomState());
            minY = ctx.heightAccessor().getMinBuildHeight();
            maxY = ctx.heightAccessor().getMaxBuildHeight();
            middle = height(ctx, x, z, Heightmap.Types.WORLD_SURFACE_WG);
            heights.put(ChunkPos.asLong(0,0),middle);
        }

        boolean matches(GenerationContext ctx, int x, int z) {
            return this.x == x && this.z == z && generator.get() == ctx.chunkGenerator()
                    && random.get() == ctx.randomState() && minY == ctx.heightAccessor().getMinBuildHeight()
                    && maxY == ctx.heightAccessor().getMaxBuildHeight();
        }

        int surface(GenerationContext ctx, int dx, int dz) {
            return heights.computeIfAbsent(ChunkPos.asLong(dx,dz),
                    k -> height(ctx,x+dx,z+dz,Heightmap.Types.WORLD_SURFACE_WG));
        }

        int waterDepth(GenerationContext ctx, int dx, int dz, int y) {
            return y>ctx.chunkGenerator().getSeaLevel()+1 ? 0 : depths.computeIfAbsent(ChunkPos.asLong(dx,dz),
                    k -> y-height(ctx,x+dx,z+dz,Heightmap.Types.OCEAN_FLOOR_WG));
        }

        boolean hasWaterInBay(GenerationContext ctx) {
            // The lagoon is open in all four directions. Keep naturally generated headlands
            // attached to existing water, including rivers that run to one side of the anchor.
            if (waterDepth(ctx,0,0,middle)>0) return true;
            for (var direction : Direction.Plane.HORIZONTAL) {
                int dx=direction.getStepX()*16, dz=direction.getStepZ()*16;
                if (waterDepth(ctx,dx,dz,surface(ctx,dx,dz))>0) return true;
            }
            return false;
        }

        OptionalInt grade(GenerationContext ctx, List<BlockPos> survey, Rotation rotation, int depthLimit) {
            var points = survey.isEmpty() ? LEGACY_SURVEY : survey;
            int maxGrade = survey.isEmpty() ? 7 : 11;
            int[] grades = new int[points.size()+1];
            int[] terrain = new int[grades.length];
            for (int i=0; i<grades.length; i++) {
                var point = i == 0 ? BlockPos.ZERO : points.get(i-1).rotate(rotation);
                int dx=point.getX(), dz=point.getZ();
                int y=surface(ctx,dx,dz);
                if (Math.abs(y-middle)>maxGrade*2+4) return OptionalInt.empty();
                if (waterDepth(ctx,dx,dz,y)>depthLimit) return OptionalInt.empty();
                terrain[i]=y;
                grades[i]=y-Math.clamp(point.getY(),0,5);
            }
            Arrays.sort(terrain);
            if (terrain[0]==terrain[terrain.length-1]) return OptionalInt.of(terrain[0]);
            Arrays.sort(grades);
            int median=grades[grades.length/2];
            if (median-grades[0]>maxGrade || grades[grades.length-1]-median>maxGrade) return OptionalInt.empty();
            // Let the hillside take up part of a designed terrace without burying the low entrance.
            int middleSurface=terrain[terrain.length/2];
            return OptionalInt.of(Math.clamp(median,middleSurface-3,middleSurface));
        }
    }

    private void addTiles(GenerationContext ctx, BlockPos anchor, Rotation rotation, int height, StructurePiecesBuilder builder) {
        for (int i=0; i<footprints.size(); i++) {
            var section=footprints.get(i);
            var corner=anchor.offset(new BlockPos(section.x,0,section.z).rotate(rotation));
            var bounds=EstateSection.bounds(corner,rotation,section.width,height,section.depth);
            builder.addPiece(new PoolElementStructurePiece(ctx.structureTemplateManager(),tiles.get(i),
                    corner,WALKING_LEVEL-1,rotation,bounds,LiquidSettings.IGNORE_WATERLOGGING));
        }
    }

    @Override
    public void afterPlace(WorldGenLevel level, StructureManager structures, ChunkGenerator generator, RandomSource random,
                           BoundingBox chunkBounds, ChunkPos chunk, PiecesContainer pieces) {
        if (!waterfront || pieces.pieces().isEmpty()
                || !(pieces.pieces().getFirst() instanceof PoolElementStructurePiece first)) return;
        var rotation=first.getRotation();
        if (pieces.pieces().size()==LEGACY_ROWS*LEGACY_ROWS) {
            // In-progress 0.5 starts still use the square sanctuary's original pier locations.
            for (int x=1;x<100;x+=12) for (int z=1;z<100;z+=12)
                placePier(level,chunkBounds,first.getPosition().offset(new BlockPos(x,WALKING_LEVEL-3,z).rotate(rotation)));
        } else {
            // Saved pool pieces retain their original template dimensions across mod upgrades.
            int terrainPieces = pieces.pieces().size();
            // Saved starts retain the exact approach pieces from their own version.
            while (terrainPieces > 0 && pieces.pieces().get(terrainPieces - 1) instanceof PoolElementStructurePiece piece
                    && piece.getElement() instanceof EstateSection section && (section.templatePath().contains("/approach/")
                    || section.templatePath().contains("/halls/") || section.templatePath().contains("/megastructures/")
                    || section.templatePath().contains("/wayroads/") || section.templatePath().contains("/galleries/"))) {
                terrainPieces--;
            }
            for (var moorings : waterfrontLayouts) {
                if (moorings.count!=terrainPieces || moorings.height!=first.getBoundingBox().getYSpan()) continue;
                var anchor=first.getPosition().subtract(moorings.first.rotate(rotation));
                for (var pier:moorings.piers) placePier(level,chunkBounds,anchor.offset(pier.above(FOOTING).rotate(rotation)));
                return;
            }
        }
    }

    private static void placePier(WorldGenLevel level, BoundingBox bounds, BlockPos head) {
        if (!bounds.isInside(head)) return;
        var cursor=head.mutable();
        for (int step=0;step<32 && cursor.getY()>=level.getMinBuildHeight();step++,cursor.move(0,-1,0)) {
            var state=level.getBlockState(cursor);
            if (state.is(Blocks.PRISMARINE_BRICKS) || step<WALKING_LEVEL-2 && state.is(Blocks.PRISMARINE)) continue;
            if (!(state.isAir() || state.is(Blocks.WATER) || state.canBeReplaced() && state.getFluidState().is(FluidTags.WATER))) break;
            level.setBlock(cursor,Blocks.PRISMARINE_BRICKS.defaultBlockState(),2);
        }
    }

    @Override
    public StructureType<?> type() { return Runeterra.ESTATE.get(); }
}
