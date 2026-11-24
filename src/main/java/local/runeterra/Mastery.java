package local.runeterra;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/** Field assignments travel with the player. Arena wisps belong to one live encounter. */
final class Mastery {
    private static final Map<UUID,Attempt> ACTIVE=new HashMap<>();
    private static final String FIELD="FieldChallenge";
    private record Mark(TrialWisp entity,Vec3 start) {}
    private static final class Attempt {
        final Art art;
        final int node;
        final long start;
        long end;
        final Vec3 lamp, side;
        final List<Mark> marks=new ArrayList<>();
        final Set<String> species=new HashSet<>();
        final int goal;
        int progress;
        Attempt(ServerPlayer p,Art art,int node) {
            this.art=art; this.node=node; goal=art.goals[node];
            start=Career.now(p);
            int seconds=node==3 ? (art==Art.Q ? 45 : art==Art.R || art==Art.P ? 100 : 90) :
                    (art==Art.Q ? 75 : 0);
            end=seconds==0 ? 0 : start+20L*seconds;
            lamp=p.position().add(0,1,0);
            side=Vec3.directionFromRotation(0,p.getYRot()+90);
        }
    }

    static String start(ServerPlayer p,Art art,int node) {
        if (art==null || node<0 || node>3) return "";
        if (ACTIVE.containsKey(p.getUUID())) return "已有进行中的挑战，可先完成或放弃。";
        var d=Career.data(p);
        if (d.getInt("Level")<Art.TIER_LEVEL[node]) return "需要职业 "+Art.TIER_LEVEL[node]+" 级。";
        int bp=d.getInt("Blueprints");
        if (Career.known(bp,art,node)) return "你已经通过这项挑战。";
        if (node>0 && !Career.known(bp,art,0)) return "先完成该技能的一阶挑战。";
        if (node==3 && !Career.known(bp,art,1) && !Career.known(bp,art,2)) return "先完成该技能任意二阶挑战。";
        if (Career.rank(p,art)==0) return "先在职业面板学习该技能。";
        Attempt a=new Attempt(p,art,node);
        if (art==Art.Q && !place(p,a)) return "前方需要约 10 格空地，面向开阔处再接取。";
        ACTIVE.put(p.getUUID(),a);
        save(p,a);
        String goal=art.tasks[node];
        Career.tell(p,"阿狸 · "+Art.NODES[node]+"挑战\n"+goal);
        return "已接取"+art.key+" · "+Art.NODES[node]+"挑战。";
    }
    private static boolean place(ServerPlayer p,Attempt a) {
        Vec3 ahead=Vec3.directionFromRotation(0,p.getYRot());
        int count=a.node==0 || a.node==2 ? 2 : 1;
        var level=p.serverLevel();
        for (int i=0;i<count;i++) {
            TrialWisp w=Runeterra.WISP.get().create(level);
            if (w==null) { clearMarks(a); return false; }
            double dist=(a.node==0 ? (i==0 ? 7 : 3.5) : a.node==2 ? 6+i*3 : 7);
            Vec3 pos=a.lamp.add(ahead.scale(dist)).add(a.side.scale(a.node==0 && i==1 ? 1.5 : 0));
            w.moveTo(pos.x,pos.y,pos.z,p.getYRot()+180,0);
            if (!level.hasChunkAt(BlockPos.containing(pos)) || !level.noCollision(w) ||
                    !level.getWorldBorder().isWithinBounds(w.getBoundingBox()) || !p.hasLineOfSight(w)) {
                clearMarks(a); return false;
            }
            w.student=p.getUUID();
            w.setInvulnerable(true);
            w.setCustomName(Component.literal(count==1 ? "精英试炼灵" : i==0 ? "星火" : "月火"));
            if (!level.addFreshEntity(w)) { clearMarks(a); return false; }
            a.marks.add(new Mark(w,pos));
        }
        return true;
    }
    private static void clearMarks(Attempt a) { for (Mark m:a.marks) m.entity.discard(); }
    static void detach(ServerPlayer p) {
        Attempt a=ACTIVE.remove(p.getUUID());
        if (a!=null) clearMarks(a);
    }
    private static void stop(ServerPlayer p) {
        detach(p);
        Career.data(p).remove(FIELD);
    }
    private static void save(ServerPlayer p,Attempt a) {
        if (a.art==Art.Q) return;
        CompoundTag record=new CompoundTag();
        record.putInt("Art",a.art.ordinal()); record.putInt("Node",a.node);
        record.putInt("Progress",a.progress); record.putLong("End",a.end);
        ListTag species=new ListTag();
        for (String id:a.species) species.add(StringTag.valueOf(id));
        record.put("Species",species);
        Career.data(p).put(FIELD,record);
    }
    static void restore(ServerPlayer p) {
        if (ChampionRoster.active(p)!=Champion.AHRI || !Trial.learned(p) || ACTIVE.containsKey(p.getUUID())) return;
        var d=Career.data(p);
        if (!d.contains(FIELD,10)) return;
        var record=d.getCompound(FIELD);
        int slot=record.getInt("Art"), node=record.getInt("Node");
        if (slot<=0 || slot>=Art.ALL.length || node<0 || node>3 || Career.known(d.getInt("Blueprints"),Art.ALL[slot],node)) {
            d.remove(FIELD); return;
        }
        Attempt a=new Attempt(p,Art.ALL[slot],node);
        a.progress=Math.clamp(record.getInt("Progress"),0,a.goal-1);
        a.end=record.getLong("End");
        if (a.end>0 && a.end<=Career.now(p)) {
            d.remove(FIELD); Career.tell(p,"上次的限时挑战已结束，可向阿狸再次接取。"); return;
        }
        for (var id:record.getList("Species",8)) a.species.add(id.getAsString());
        ACTIVE.put(p.getUUID(),a);
    }
    static String abandon(ServerPlayer p) { stop(p); return "挑战已结束，可向导师重新接取。"; }
    static boolean owns(ServerPlayer p,LivingEntity target) {
        if (!(target instanceof TrialWisp w) || !p.getUUID().equals(w.student)) return false;
        Attempt a=ACTIVE.get(p.getUUID());
        return a!=null && a.marks.stream().anyMatch(m->m.entity==w);
    }
    static void tick(ServerPlayer p) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a==null) return;
        long now=Career.now(p);
        if ((a.end!=0 && now>=a.end) || (!a.marks.isEmpty() && p.position().distanceToSqr(a.lamp)>40*40)) {
            fail(p,"挑战已结束，可回导师处重试。"); return;
        }
        if (a.art!=Art.Q) return;
        long age=now-a.start;
        if (a.node==2 && age%6==0)
            p.serverLevel().sendParticles(ParticleTypes.SOUL_FIRE_FLAME,a.lamp.x,a.lamp.y,a.lamp.z,4,.12,.22,.12,.01);
        for (Mark m:a.marks) {
            if (!m.entity.isAlive()) { fail(p,"试炼灵消散了，可回导师处重试。"); return; }
            Vec3 pos=switch(a.node) {
                case 1,3 -> m.start.add(a.side.scale(1.25*Math.sin(age*(a.node==3 ? .065 : .045))));
                case 2 -> m.start.add(a.lamp.subtract(m.start).normalize().scale(age*.024));
                default -> m.start;
            };
            if (a.node==2 && pos.distanceToSqr(a.lamp)<.65) { fail(p,"试炼灵触及魂灯，请回导师处重试。"); return; }
            if (!p.serverLevel().noCollision(m.entity,m.entity.getBoundingBox().move(pos.subtract(m.entity.position()))))
                continue;
            m.entity.setDeltaMovement(Vec3.ZERO);
            m.entity.setPos(pos);
        }
    }
    private static void fail(ServerPlayer p,String message) { stop(p); Career.tell(p,message); Network.profile(p,0); }
    static void snapshot(ServerPlayer p,CompoundTag view) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a==null) return;
        view.putBoolean("Active",true); view.putInt("Art",a.art.ordinal()); view.putInt("Node",a.node);
        view.putInt("Progress",a.progress); view.putLong("End",a.end);
    }
    private static void score(ServerPlayer p,Attempt a) {
        if (ACTIVE.get(p.getUUID())!=a) return;
        if (++a.progress>=a.goal) {
            stop(p);
            var d=Career.data(p);
            int old=d.getInt("Blueprints");
            if (Career.known(old,a.art,a.node)) return;
            int learned=old|a.art.bit(a.node);
            d.putInt("Blueprints",learned);
            int xp=a.node==0 ? 80 : a.node==3 ? 240 : 160;
            Career.xp(p,xp);
            String unlock=a.node<3 ? "解锁「"+a.art.names[a.node]+"」" : "完成宗师挑战";
            Career.tell(p,"阿狸："+unlock+"，职业经验 +"+xp+
                    (Career.earned(learned)>Career.earned(old) ? "，进化点 +1。" : "。"));
        } else {
            save(p,a);
            p.displayClientMessage(Component.literal(a.art.title+" · "+a.progress+" / "+a.goal),true);
        }
        Network.profile(p,0);
    }
    /** Each criterion is credited at most once per orb. */
    static boolean orb(ServerPlayer p,LivingEntity e,boolean back,Set<UUID> out,Set<UUID> returned,
                       boolean linked,boolean charmed,boolean nearby) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a==null) return false;
        boolean okay=false;
        if (a.art==Art.Q && owns(p,e) && back) {
            okay=switch(a.node) {
                case 0 -> out.stream().anyMatch(id->!id.equals(e.getUUID()) && a.marks.stream().anyMatch(m->m.entity.getUUID().equals(id)));
                case 1,3 -> out.contains(e.getUUID());
                default -> a.marks.stream().allMatch(m->returned.contains(m.entity.getUUID()));
            };
        } else if (a.art==Art.E && charmed && Career.hostile(p,e)) {
            okay=switch(a.node) { case 0 -> true; case 2 -> nearby; default -> back && linked; };
        }
        if (okay) score(p,a);
        return okay;
    }
    static void volley(ServerPlayer p,Art art,int hits,int distinct,boolean newTarget) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a==null || a.art!=art) return;
        boolean okay=a.node==2 ? newTarget && distinct==2 : art==Art.R && a.node==0 ? true :
                hits==3 && (art!=Art.W || a.node!=1 || distinct==1);
        if (okay) score(p,a);
    }
    static void kill(ServerPlayer p,LivingEntity e) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a!=null && a.art==Art.P && (a.node!=1 || a.species.add(BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString()))) score(p,a);
    }
    static void hurt(ServerPlayer p) {
        Attempt a=ACTIVE.get(p.getUUID());
        if (a!=null && a.art==Art.P && a.node==2 && a.progress>0) { a.progress=0; save(p,a); }
    }
}
