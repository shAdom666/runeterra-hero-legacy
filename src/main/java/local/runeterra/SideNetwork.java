package local.runeterra;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

final class SideNetwork {
    record View(int kind,CompoundTag data) implements CustomPacketPayload {
        static final Type<View> TYPE=new Type<>(ResourceLocation.parse("runeterra:side_view"));
        static final StreamCodec<FriendlyByteBuf,View> CODEC=StreamCodec.of(
                (b,v)->{b.writeByte(v.kind);b.writeNbt(v.data);},b->new View(b.readUnsignedByte(),b.readNbt()));
        public Type<View> type(){return TYPE;}
    }
    record Wheel(int token,int action) implements CustomPacketPayload {
        static final Type<Wheel> TYPE=new Type<>(ResourceLocation.parse("runeterra:tide_wheel"));
        static final StreamCodec<FriendlyByteBuf,Wheel> CODEC=StreamCodec.of(
                (b,v)->b.writeInt(v.token).writeByte(v.action),b->new Wheel(b.readInt(),b.readUnsignedByte()));
        public Type<Wheel> type(){return TYPE;}
    }
    record Star(int token,int action) implements CustomPacketPayload {
        static final Type<Star> TYPE=new Type<>(ResourceLocation.parse("runeterra:read_plate"));
        static final StreamCodec<FriendlyByteBuf,Star> CODEC=StreamCodec.of(
                (b,v)->b.writeInt(v.token).writeByte(v.action),b->new Star(b.readInt(),b.readUnsignedByte()));
        public Type<Star> type(){return TYPE;}
    }
    record Valve(int token,int action) implements CustomPacketPayload {
        static final Type<Valve> TYPE=new Type<>(ResourceLocation.parse("runeterra:pump_valve"));
        static final StreamCodec<FriendlyByteBuf,Valve> CODEC=StreamCodec.of(
                (b,v)->b.writeInt(v.token).writeByte(v.action),b->new Valve(b.readInt(),b.readUnsignedByte()));
        public Type<Valve> type(){return TYPE;}
    }
    record Join(int token,int action) implements CustomPacketPayload {
        static final Type<Join> TYPE=new Type<>(ResourceLocation.parse("runeterra:join_section"));
        static final StreamCodec<FriendlyByteBuf,Join> CODEC=StreamCodec.of(
                (b,v)->b.writeInt(v.token).writeByte(v.action),b->new Join(b.readInt(),b.readUnsignedByte()));
        public Type<Join> type(){return TYPE;}
    }
    static void register(PayloadRegistrar r){
        r.playToServer(Join.TYPE,Join.CODEC,(v,c)->SurveyAtlas.join((ServerPlayer)c.player(),v.token,v.action));
        r.playToServer(Valve.TYPE,Valve.CODEC,(v,c)->Deepworks.valve((ServerPlayer)c.player(),v.token,v.action));
        r.playToServer(Star.TYPE,Star.CODEC,(v,c)->GalleryWalk.chart((ServerPlayer)c.player(),v.token,v.action));
        r.playToClient(View.TYPE,View.CODEC,(v,c)->SideView.receive(v));
        r.playToServer(Wheel.TYPE,Wheel.CODEC,(w,c)->Sidepaths.wheel((ServerPlayer)c.player(),w.token,w.action));
    }
}
