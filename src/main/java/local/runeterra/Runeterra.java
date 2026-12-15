package local.runeterra;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pools.StructurePoolElementType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessorType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.EntityAttributeCreationEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod("runeterra")
public final class Runeterra {
    private static final DeferredRegister<EntityType<?>> ENTITIES =
            DeferredRegister.create(BuiltInRegistries.ENTITY_TYPE, "runeterra");
    private static final DeferredRegister<ParticleType<?>> PARTICLES =
            DeferredRegister.create(BuiltInRegistries.PARTICLE_TYPE, "runeterra");
    static final DeferredHolder<ParticleType<?>,SimpleParticleType> PAPER_KITE =
            PARTICLES.register("paper_kite", () -> new SimpleParticleType(false));
    static final DeferredHolder<ParticleType<?>,SimpleParticleType> SCENT_MOTH =
            PARTICLES.register("scent_moth", () -> new SimpleParticleType(false));
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems("runeterra");
    private static final DeferredRegister<StructureType<?>> STRUCTURES =
            DeferredRegister.create(BuiltInRegistries.STRUCTURE_TYPE, "runeterra");
    static final DeferredHolder<StructureType<?>, StructureType<MentorEstate>> ESTATE =
            STRUCTURES.register("mentor_estate", () -> () -> MentorEstate.CODEC);
    private static final DeferredRegister<StructurePoolElementType<?>> POOL_ELEMENTS =
            DeferredRegister.create(BuiltInRegistries.STRUCTURE_POOL_ELEMENT, "runeterra");
    static final DeferredHolder<StructurePoolElementType<?>, StructurePoolElementType<EstateSection>> ESTATE_SECTION =
            POOL_ELEMENTS.register("estate_section", () -> () -> EstateSection.CODEC);
    private static final DeferredRegister<StructureProcessorType<?>> PROCESSORS =
            DeferredRegister.create(BuiltInRegistries.STRUCTURE_PROCESSOR, "runeterra");
    static final DeferredHolder<StructureProcessorType<?>, StructureProcessorType<EstateClearance>> CLEARANCE =
            PROCESSORS.register("estate_clearance", () -> () -> EstateClearance.CODEC);
    public static final DeferredHolder<EntityType<?>, EntityType<AhriMentor>> AHRI = ENTITIES.register("ahri",
            () -> EntityType.Builder.of(AhriMentor::new, MobCategory.CREATURE).sized(.70f,2.2f)
                    .clientTrackingRange(10).build("runeterra:ahri"));
    public static final DeferredHolder<EntityType<?>, EntityType<TrialWisp>> WISP = ENTITIES.register("trial_wisp",
            () -> EntityType.Builder.of(TrialWisp::new, MobCategory.MISC).sized(.85f,1.05f)
                    .noSave().clientTrackingRange(8).build("runeterra:trial_wisp"));
    private static final java.util.EnumMap<Champion,DeferredHolder<EntityType<?>,EntityType<ChampionMentor>>> MENTORS =
            new java.util.EnumMap<>(Champion.class);
    static {
        for (Champion hero : Champion.ALL) if (hero!=Champion.AHRI) MENTORS.put(hero,mentor(hero));
    }
    public static final DeferredHolder<EntityType<?>,EntityType<ChampionMentor>> LUX=MENTORS.get(Champion.LUX);
    public static final DeferredHolder<EntityType<?>,EntityType<ChampionMentor>> ASHE=MENTORS.get(Champion.ASHE);
    public static final DeferredHolder<EntityType<?>,EntityType<ChampionMentor>> GAREN=MENTORS.get(Champion.GAREN);

    private static DeferredHolder<EntityType<?>,EntityType<ChampionMentor>> mentor(Champion hero) {
        return ENTITIES.register(hero.id,()->EntityType.Builder.<ChampionMentor>of(
                (type,level)->new ChampionMentor(type,level,hero),MobCategory.CREATURE)
                .sized(hero==Champion.GAREN ? .85f : .65f,hero==Champion.GAREN ? 2.12f : 1.95f)
                .clientTrackingRange(9).build("runeterra:"+hero.id));
    }
    public static EntityType<ChampionMentor> mentorType(Champion hero) {
        if (hero==Champion.AHRI) throw new IllegalArgumentException("Ahri has her own mentor entity");
        return MENTORS.get(hero).get();
    }
    public static final DeferredItem<SpiritCharm> CHARM = ITEMS.registerItem("spirit_charm",
            SpiritCharm::new, new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON));

    public static final DeferredItem<MentorCompass> MENTOR_COMPASS = ITEMS.registerItem("mentor_compass",
            MentorCompass::new, new Item.Properties().stacksTo(1));

    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks("runeterra");
    static final net.neoforged.neoforge.registries.DeferredBlock<TrailStation> TRAIL_STATION = BLOCKS.register("trail_station", TrailStation::new);

    public Runeterra(IEventBus bus) {
        ENTITIES.register(bus);
        PARTICLES.register(bus);
        ITEMS.register(bus);
        BLOCKS.register(bus);
        STRUCTURES.register(bus);
        POOL_ELEMENTS.register(bus);
        PROCESSORS.register(bus);
        bus.addListener(Runeterra::attributes);
        bus.addListener(Runeterra::creativeTab);
    }

    private static void attributes(EntityAttributeCreationEvent event) {
        event.put(AHRI.get(), AhriMentor.createAttributes().build());
        for (var mentor:MENTORS.values()) event.put(mentor.get(),AhriMentor.createAttributes().build());
        event.put(WISP.get(), TrialWisp.createAttributes().add(Attributes.MAX_HEALTH, 60)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1).build());
    }

    private static void creativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.TOOLS_AND_UTILITIES) {
            event.accept(CHARM);
            event.accept(MENTOR_COMPASS);
        }
    }
}
