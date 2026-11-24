package local.runeterra;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;

final class CareerScreen extends Screen {
    private static final String[] TABS={"传承技能","技能进化","导师挑战","配点预设"};
    private static final String[] BUILDS={"首领","守村"};
    private static final int WHITE=0xfff6eefc,LILAC=0xffd8baf7,MINT=0xff9ae4d6,MUTED=0xffb5aac7,GOLD=0xffffd692;
    private static final int HEIGHT=228;
    private CompoundTag view;
    private int tab,slot,node,left,top,w,ticks,feedbackAt;
    private boolean wasLocked;
    private String feedback="";

    CareerScreen(CompoundTag view,boolean mentor) {
        super(Component.literal("阿狸 · 九尾传承"));
        this.view=view;
        tab=mentor ? 2 : 0;
        if (mentor && view.getBoolean("Active")) { slot=view.getInt("Art"); node=view.getInt("Node"); }
    }
    void update(CompoundTag latest,int open) {
        String msg=latest.getString("Message");
        if (!msg.isEmpty()) { feedback=msg; feedbackAt=ticks; }
        boolean changed=!view.equals(latest) || open==2;
        view=latest;
        if (open==2) tab=2;
        if (changed && minecraft!=null) rebuildWidgets();
    }
    private long now() { return minecraft.level.getGameTime(); }
    private int level() { return view.getInt("Level"); }
    private Art art() { return Art.ALL[slot]; }
    private int rank() { return slot==4 ? 1 : view.getIntArray("Ranks")[slot]; }
    private int pick() { return view.getIntArray("Picks")[slot]; }
    private boolean known(int n) { return Career.known(view.getInt("Blueprints"),art(),n); }
    private boolean locked() { return Career.locked(view,now()); }
    private void send(int op,int arg,int choice) { AhriControls.action(op,arg,choice); }
    @Override public boolean isPauseScreen() { return false; }
    @Override public boolean keyPressed(int key,int scan,int mods) {
        if (AhriControls.PANEL.matches(key,scan)) { onClose(); return true; }
        return super.keyPressed(key,scan,mods);
    }
    @Override public void tick() {
        ticks++;
        if (ticks%20==0) send(Career.REFRESH,0,0);
        if (view.getBoolean("Learned") && wasLocked!=locked()) rebuildWidgets();
    }
    private void button(int x,int y,int width,String label,boolean enabled,String tip,Runnable click) {
        var b=Button.builder(Component.literal(label),ignored->click.run())
                .bounds(left+x,top+y,width,18).build();
        b.active=enabled;
        if (!tip.isEmpty()) b.setTooltip(Tooltip.create(Component.literal(tip)));
        addRenderableWidget(b);
    }
    private void row(int y,String[] labels,int selected,java.util.function.IntConsumer select) {
        int available=w-20;
        for (int i=0;i<labels.length;i++) {
            int at=i,x=10+available*i/labels.length,next=10+available*(i+1)/labels.length;
            button(x,y,next-x-2,(i==selected ? "§d" : "")+labels[i],true,"",()->{
                select.accept(at); feedback=""; rebuildWidgets();
            });
        }
    }
    @Override protected void init() {
        w=Math.min(width-8,408); left=(width-w)/2; top=Math.max(0,(height-HEIGHT)/2);
        wasLocked=locked();
        button(w-30,6,20,"×",true,"关闭",this::onClose);
        button(w-108,6,73,"英雄名册",true,"查看英雄、召唤导师或切换传承。",()->send(ChampionRoster.OPEN,0,0));
        if (!view.getBoolean("Learned")) return;
        row(47,TABS,tab,i->{tab=i; if (tab==1) node=Math.min(node,2);});
        if (tab==3) { builds(); return; }
        row(70,new String[]{"Q 宝珠","W 狐火","E 魅惑","R 突袭","被动"},slot,i->slot=i);
        if (tab==0) {
            if (slot==4) return;
            int next=rank()+1;
            String label=next>art().maxRank() ? "技能已满级" : level()<art().gate(next) ?
                    "需要职业 "+art().gate(next)+" 级" : rank()==0 ? "学习 · 1 技能点" : "升级 · 1 技能点";
            button(13,176,Math.min(w-26,151),label,next<=art().maxRank() && level()>=art().gate(next) &&
                    Career.normalFree(view)>0,"",()->send(Career.RANK,slot,0));
        } else if (tab==1) {
            row(94,new String[]{"一阶 · "+art().names[0],"A · "+art().names[1],"B · "+art().names[2]},node,i->node=i);
            int wanted=node+1,cost=Art.cost(wanted)-Art.cost(pick());
            String label=!known(node) ? "查看解锁挑战" : rank()==0 ? "需学习基础技能" :
                    pick()==wanted ? "已装备" : node>0 && pick()==0 ? "请先装备一阶" :
                    cost==0 ? "切换分支" : cost<0 ? "退回二阶 · 返 1 点" : "装备 · "+cost+" 进化点";
            boolean allowed=rank()>0 && wanted!=pick() && (node==0 || pick()>0) &&
                    cost<=Career.evoFree(view) && (cost>0 || !locked());
            button(13,176,Math.min(155,w-26),label,!known(node) || allowed,"",()->{
                if (!known(node)) { tab=2; rebuildWidgets(); }
                else send(Career.EVOLVE,slot,wanted);
            });
        } else {
            row(94,Art.NODES,node,i->node=i);
            boolean active=view.getBoolean("Active"), near=view.getBoolean("Near");
            boolean eligible=level()>=Art.TIER_LEVEL[node] && rank()>0 && !known(node) &&
                    (node==0 || known(0)) && (node!=3 || known(1) || known(2));
            button(13,177,(w-29)/2,active ? "放弃当前挑战" : known(node) ? "已完成" :
                    near ? "接取挑战" : "请到阿狸身边",active || (near && eligible),
                    active ? "结束本次挑战，可再次接取。" : slot==0 ? "宝珠挑战有现场试炼灵。离场后可以重新接取。" :
                            "野外挑战会保存进度。限时挑战以世界运行时间计时。",()->
                            send(active ? Career.LEAVE : Career.CHALLENGE,slot,node));
            int patrol=view.getInt("PatrolKills");
            String patrolHint="亲手击败 6 个敌对生物，回到阿狸身边交付。可重复领取。";
            if (view.getBoolean("WaystoneRewards")) {
                patrolHint += "每交付 " + WaystoneRewards.PATROLS_PER_STONE + " 次另得一座传送石碑。当前进度 "
                        + view.getInt(WaystoneRewards.PATROL_PROGRESS) + "/" + WaystoneRewards.PATROLS_PER_STONE + "。";
            }
            button(16+(w-29)/2,177,(w-29)/2,view.getBoolean("Patrol") ?
                    (patrol>=6 ? "交付巡林 · 60 经验" : "巡林 "+patrol+" / 6") : "接取巡林 · 60 经验",
                    near && (!view.getBoolean("Patrol") || patrol>=6),patrolHint,
                    ()->send(Career.COMMISSION,0,0));
        }
    }
    private void builds() {
        for (int i=0;i<2;i++) {
            int at=i, y=82+i*29;
            button(w-153,y,65,"保存",true,"将当前的基础等级和进化分支存入此栏。",()->send(Career.SAVE,at,0));
            button(w-83,y,70,"应用",view.contains("Build"+i) && !locked(),"",()->send(Career.LOAD,at,0));
        }
        button(13,174,(w-29)/2,"重置基础点",!locked(),"入门的 Q、E 各保留一级。失去基础等级的技能会退回进化点。",
                ()->send(Career.RESET_RANKS,0,0));
        button(16+(w-29)/2,174,(w-29)/2,"重置进化点",!locked(),"退还所有已装备的进化点。",()->send(Career.RESET_EVOS,0,0));
    }
    private void line(GuiGraphics g,int x,int y,String text,int color) {
        g.drawString(font,text,left+x,top+y,color,false);
    }
    private void wrap(GuiGraphics g,int y,String text,int color) {
        for (var part:font.split(Component.literal(text),w-28)) {
            g.drawString(font,part,left+14,top+y,color,false); y+=11;
        }
    }
    @Override public void renderBackground(GuiGraphics g,int mouseX,int mouseY,float partial) {
        g.fill(0,0,width,height,0x990d0a15);
        g.fillGradient(left,top,left+w,top+HEIGHT,0xff32283f,0xff191622);
        g.fill(left,top,left+w,top+2,0xffc9a2e6);
        line(g,13,10,"阿狸  /  九尾传承",WHITE);
        if (!view.getBoolean("Learned")) {
            line(g,14,59,"九尾之约",LILAC);
            wrap(g,81,view.getBoolean("Training") ? "完成阿狸的入门试炼并向她复命，即可开启职业面板。" :
                    "手持唤灵符，对空地上的方块右键召来阿狸，再与她交谈。",WHITE);
            if (view.getBoolean("WaystoneRewards")) wrap(g,120,"首次向阿狸交付入门试炼可领取传送石碑 ×1。",GOLD);
            return;
        }
        int lvl=level(),xp=view.getInt("XP"),need=Career.needXp(lvl);
        String pool="技能点 "+Career.normalFree(view)+"   进化点 "+Career.evoFree(view)+"/"+Career.earned(view.getInt("Blueprints"));
        line(g,13,28,"Lv."+lvl+"   "+(lvl==Career.MAX_LEVEL ? "已满级" : xp+" / "+need+" 经验"),MINT);
        line(g,w-13-font.width(pool),28,pool,GOLD);
        g.fill(left+13,top+40,left+w-13,top+42,0xff4b4058);
        g.fill(left+13,top+40,left+13+(w-26)*(lvl==Career.MAX_LEVEL ? need : xp)/need,top+42,0xff9bdfcf);
        if (tab==0) {
            line(g,14,100,art().title+"   "+(slot==4 ? "被动" : rank()+" / "+art().maxRank()+" 级"),LILAC);
            wrap(g,117,art().description,WHITE);
            line(g,14,139,"当前   "+art().stats(rank(),pick()),MINT);
            if (rank()<art().maxRank()) wrap(g,155,"下一级   "+art().stats(rank()+1,pick()),MUTED);
            if (slot==4 || pick()>0) line(g,tab==0 && slot!=4 ? Math.min(w-121,173) : 14,181,
                    pick()>0 ? "进化 · "+art().names[pick()-1] : "随职业获得",LILAC);
        } else if (tab==1) {
            line(g,14,122,art().names[node]+"    "+(known(node) ? "蓝图已解锁" : "蓝图未解锁"),known(node) ? MINT : GOLD);
            wrap(g,141,art().effects[node],WHITE);
        } else if (tab==2) {
            line(g,14,119,(node==3 ? "宗师" : art().names[node])+"    Lv."+Art.TIER_LEVEL[node]+
                    (known(node) ? "  ·  已完成" : "  ·  "+(node==3 ? 240 : node==0 ? 80 : 160)+" 经验"),LILAC);
            wrap(g,135,art().tasks[node],WHITE);
            if (view.getBoolean("Active")) {
                Art current=Art.ALL[view.getInt("Art")]; int activeNode=view.getInt("Node");
                long end=view.getLong("End");
                line(g,14,163,"进行中  "+current.key+" "+Art.NODES[activeNode]+"   "+view.getInt("Progress")+
                        " / "+current.goals[activeNode]+(end>0 ? "   剩余 "+Math.max(0,(end-now()+19)/20)+" 秒" : ""),MINT);
            } else line(g,14,163,"首通一阶、任一二阶、宗师各得 1 个进化点。",MUTED);
        } else {
            for (int i=0;i<2;i++) line(g,15,87+29*i,BUILDS[i]+"   "+(view.contains("Build"+i) ? "已保存" : "空栏"),LILAC);
            wrap(g,145,"脱战 10 秒后可免费重配。已解锁的蓝图永久保留，技能冷却继续计时。",MUTED);
        }
        boolean feedbackVisible=!feedback.isEmpty() && ticks-feedbackAt<100;
        String status=feedbackVisible ? feedback : locked() ? "战斗中 · "+Math.max(0,(view.getLong("CombatUntil")-now()+19)/20)+" 秒后可重配" :
                tab==1 ? "最多 3 点进化 · 同一技能最多投入 2 点" : "已脱战 · 可自由调整配点";
        g.fill(left+10,top+200,left+w-10,top+201,0xff51435d);
        wrap(g,207,status,feedbackVisible || locked() ? GOLD : MUTED);
    }
}
