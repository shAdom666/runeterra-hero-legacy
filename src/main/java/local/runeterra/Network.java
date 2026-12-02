package local.runeterra;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

@EventBusSubscriber(modid = "runeterra", bus = EventBusSubscriber.Bus.MOD)
public final class Network {
    record Cast(int slot, int forward, int left) implements CustomPacketPayload {
        static final Type<Cast> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath("runeterra", "cast"));
        static final StreamCodec<FriendlyByteBuf, Cast> CODEC = StreamCodec.of(
                (buf, cast) -> buf.writeByte(cast.slot).writeByte(cast.forward).writeByte(cast.left),
                buf -> new Cast(buf.readUnsignedByte(), buf.readByte(), buf.readByte()));

        @Override
        public Type<Cast> type() { return TYPE; }
    }

    record SkillBar(boolean active, long[] readyAt, int rushRemaining) implements CustomPacketPayload {
        static final Type<SkillBar> TYPE = new Type<>(ResourceLocation.fromNamespaceAndPath("runeterra", "skill_bar"));
        static final StreamCodec<FriendlyByteBuf, SkillBar> CODEC = StreamCodec.of((buf, state) -> {
            buf.writeBoolean(state.active);
            for (long tick : state.readyAt) buf.writeVarLong(tick);
            buf.writeByte(state.rushRemaining);
        }, buf -> {
            boolean active = buf.readBoolean();
            long[] ticks = new long[4];
            for (int i = 0; i < ticks.length; i++) ticks[i] = buf.readVarLong();
            return new SkillBar(active, ticks, buf.readUnsignedByte());
        });

        @Override
        public Type<SkillBar> type() { return TYPE; }
    }

    record CareerAction(int op,int slot,int choice) implements CustomPacketPayload {
        static final Type<CareerAction> TYPE=new Type<>(ResourceLocation.fromNamespaceAndPath("runeterra","career_action"));
        static final StreamCodec<FriendlyByteBuf,CareerAction> CODEC=StreamCodec.of(
                (b,m)->b.writeByte(m.op).writeByte(m.slot).writeByte(m.choice),
                b->new CareerAction(b.readUnsignedByte(),b.readUnsignedByte(),b.readUnsignedByte()));
        @Override public Type<CareerAction> type() { return TYPE; }
    }
    record Profile(int open,CompoundTag view) implements CustomPacketPayload {
        static final Type<Profile> TYPE=new Type<>(ResourceLocation.fromNamespaceAndPath("runeterra","career_profile"));
        static final StreamCodec<FriendlyByteBuf,Profile> CODEC=StreamCodec.of(
                (b,m)->{ b.writeByte(m.open); b.writeNbt(m.view); }, b->new Profile(b.readUnsignedByte(),b.readNbt()));
        @Override public Type<Profile> type() { return TYPE; }
    }

    @SubscribeEvent
    public static void register(RegisterPayloadHandlersEvent event) {
        var registrar = event.registrar("4");
        SideNetwork.register(registrar);
        registrar.playToServer(Cast.TYPE, Cast.CODEC, (cast, context) -> {
            if (cast.slot < 4 && Math.abs(cast.forward) <= 1 && Math.abs(cast.left) <= 1) {
                AhriSkills.cast((ServerPlayer) context.player(), cast.slot, cast.forward, cast.left);
            }
        });
        registrar.playToClient(SkillBar.TYPE, SkillBar.CODEC, (bar, context) -> AhriControls.setState(bar));
        registrar.playToServer(CareerAction.TYPE,CareerAction.CODEC,(msg,context)->
                Career.action((ServerPlayer)context.player(),msg.op,msg.slot,msg.choice));
        registrar.playToClient(Profile.TYPE,Profile.CODEC,(msg,context)->AhriControls.profile(msg));
    }

    static void profile(ServerPlayer p,int open) { profile(p,open,""); }
    static void profile(ServerPlayer p,int open,String message) {
        Champion hero=ChampionRoster.active(p);
        boolean learned=ChampionRoster.stage(p,hero)==ChampionRoster.LEARNED;
        // Migrate the old permanent unlock on first access, including for offline test players.
        CompoundTag d=hero!=Champion.AHRI ? ChampionRoster.data(p,hero) : learned ? Career.data(p) : new CompoundTag();
        if (p.connection==null || !p.connection.hasChannel(Profile.TYPE)) return;
        CompoundTag view=d.copy();
        view.remove("FieldChallenge");
        view.remove("Ready"); view.remove("PracticeWisp");
        view.putBoolean("Learned",learned);
        view.putBoolean("Training",!learned && ChampionRoster.stage(p,hero)>0);
        view.putBoolean("WaystoneRewards",WaystoneRewards.available());
        ChampionRoster.snapshot(p,view,hero);
        if (learned && hero==Champion.AHRI) {
            view.putBoolean("Near",Career.nearMentor(p));
            Mastery.snapshot(p,view);
        }
        if (!message.isEmpty()) view.putString("Message",message);
        PacketDistributor.sendToPlayer(p,new Profile(open,view));
    }

    public static void sync(ServerPlayer player, boolean active, long[] cooldownEndTicks, int rushRemaining) {
        if (cooldownEndTicks.length != 4) throw new IllegalArgumentException("Four spell cooldowns required");
        // Synthetic server players can participate in combat without a negotiated client HUD.
        if (player.connection == null || !player.connection.hasChannel(SkillBar.TYPE)) return;
        PacketDistributor.sendToPlayer(player, new SkillBar(active, cooldownEndTicks.clone(), rushRemaining));
    }
}
