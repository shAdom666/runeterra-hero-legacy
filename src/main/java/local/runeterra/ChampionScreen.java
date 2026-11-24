package local.runeterra;

import java.util.Arrays;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;

final class ChampionScreen extends Screen {
    private static final int HEIGHT=229,WHITE=0xfff5f0e8,MUTED=0xffc0c9cc,MINT=0xffa5e4d7;
    private CompoundTag view;
    private Champion selected;
    private int x,y,w,slot,ticks,feedbackAt;
    private boolean spec;
    private String feedback="";
    ChampionScreen(CompoundTag view,Champion selected) {
        super(Component.literal("符文之地 · 英雄名册")); this.view=view; this.selected=selected;
    }
    private Champion active(){return Champion.byId(view.getString("Hero"));}
    private int stage(){var stages=view.getIntArray("RosterStages");return stages.length>selected.ordinal()?stages[selected.ordinal()]:0;}
    private boolean own(){return selected==active() && selected!=Champion.AHRI && stage()==ChampionRoster.LEARNED;}
    private boolean locked(){return minecraft.level.getGameTime()<view.getLong("SwitchUntil");}
    private void send(int op,int arg,int choice){AhriControls.action(op,arg,choice);}
    void update(CompoundTag latest,int open) {
        boolean changed=!latest.equals(view);
        if (open==1 || (!latest.getString("Hero").equals(view.getString("Hero")) && open!=3)) {
            selected=Champion.byId(latest.getString("Hero")); slot=0; spec=false; changed=true;
        }
        view=latest;
        if(view.contains("Message")){ feedback=view.getString("Message"); feedbackAt=ticks; }
        if(changed && minecraft!=null) rebuildWidgets();
    }
    @Override public boolean isPauseScreen(){return false;}
    @Override public boolean keyPressed(int key,int scan,int mods){
        if(AhriControls.PANEL.matches(key,scan)){onClose();return true;} return super.keyPressed(key,scan,mods);
    }
    @Override public void tick(){
        if(++ticks%20==0) send(Career.REFRESH,0,0);
        if(minecraft.level.getGameTime()==view.getLong("SwitchUntil")) rebuildWidgets();
    }
    private void button(int dx,int dy,int width,String text,boolean enabled,Runnable click){
        var b=Button.builder(Component.literal(text),ignored->click.run()).bounds(x+dx,y+dy,width,17).build();
        b.active=enabled;addRenderableWidget(b);
    }
    @Override protected void init(){
        w=Math.min(406,width-8); x=(width-w)/2; y=Math.max(0,(height-HEIGHT)/2);
        button(w-28,5,20,"×",true,this::onClose);
        if(own()) button(w-108,5,74,spec?"查看技能":"查看专精",true,()->{spec=!spec;slot=Math.min(3,slot);rebuildWidgets();});
        int span=w-20;
        int page=selected.ordinal()/4, pages=(Champion.ALL.length+3)/4;
        button(10,28,18,"‹",page>0,()->select(Champion.ALL[(page-1)*4]));
        button(w-28,28,18,"›",page+1<pages,()->select(Champion.ALL[(page+1)*4]));
        int tabs=span-40;
        for(int i=0;i<4 && page*4+i<Champion.ALL.length;i++){
            Champion h=Champion.ALL[page*4+i];
            int left=30+tabs*i/4;
            button(left,28,30+tabs*(i+1)/4-left-2,(selected==h?"§e":"")+h.title,true,()->select(h));
        }
        if(selected!=Champion.AHRI){
            int count=spec?4:5;
            for(int i=0;i<count;i++){
                int index=i,left=10+span*i/count;
                button(left,92,10+span*(i+1)/count-left-2,(slot==i?"§b":"")+(i==4?"被动":Champion.SLOTS[i]),true,()->{slot=index;rebuildWidgets();});
            }
        }
        if(own()){
            if(spec){
                String[] labels={"一阶 · 冷却","二阶 · 强效","二阶 · 迅捷"};
                var picks=view.getIntArray("Picks"); int pick=picks[slot],available=view.getInt("Stars")-Arrays.stream(picks).map(Art::cost).sum();
                for(int i=0;i<3;i++){
                    int k=i+1,cost=Art.cost(k)-Art.cost(pick),left=10+span*i/3;
                    button(left,112,10+span*k/3-left-2,(k==pick?"§a":"")+labels[i],
                            view.getIntArray("Ranks")[slot]>0 && k!=pick && (k==1 || pick>0) && cost<=available && (cost>0 || !locked()),
                            ()->send(ChampionRoster.EVOLVE,slot,k));
                }
                int tier=view.getInt("Stars");
                button(10,166,Math.min(147,w/2),tier>=3?"已完成全部挑战":view.getBoolean("Challenge")?"挑战进行中":
                        view.getBoolean("Near")?"接取专精挑战":"请到导师身边",tier<3 && !view.getBoolean("Challenge") && view.getBoolean("Near")
                        && view.getInt("Level")>=ChampionRoster.LEVELS[tier],()->send(ChampionRoster.CHALLENGE,0,0));
            } else if(slot<4) {
                int next=view.getIntArray("Ranks")[slot]+1;
                var a=Art.ALL[slot];
                String label=next>a.maxRank()?"技能已满级":view.getInt("Level")<a.gate(next)?"需要职业 "+a.gate(next)+" 级":next==1?"学习 · 1 技能点":"升级 · 1 技能点";
                button(10,166,135,label,next<=a.maxRank() && view.getInt("Level")>=a.gate(next) && Career.normalFree(view)>0,
                        ()->send(ChampionRoster.RANK,slot,0));
            }
        }
        int half=(w-24)/2;
        button(10,188,half,selected==Champion.AHRI?"唤灵符配方":"召来"+selected.title,true,()->send(ChampionRoster.SUMMON,selected.ordinal(),0));
        if(own()) button(14+half,188,half,"重置配点",!locked(),()->send(ChampionRoster.RESET,0,0));
        else button(14+half,188,half,selected==Champion.AHRI?"进入阿狸传承":stage()==0?"先与导师交谈":
                selected==active()?"已装备":"切换到"+selected.title,(selected==Champion.AHRI || stage()>0 && selected!=active()) && (!locked() || selected==active()),
                ()->send(ChampionRoster.EQUIP,selected.ordinal(),0));
    }
    private void select(Champion h){selected=h;slot=0;spec=false;feedback="";rebuildWidgets();}
    private void line(GuiGraphics g,int dx,int dy,String s,int color){g.drawString(font,s,x+dx,y+dy,color,false);}
    private void wrap(GuiGraphics g,int dy,String s,int color){
        for(var part:font.split(Component.literal(s),w-24)){g.drawString(font,part,x+12,y+dy,color,false);dy+=10;}
    }
    @Override public void renderBackground(GuiGraphics g,int mx,int my,float delta){
        int accent=0xff000000|selected.color;
        g.fill(0,0,width,height,0x900a1019);g.fillGradient(x,y,x+w,y+HEIGHT,0xff273547,0xff121b29);g.fill(x,y,x+w,y+2,accent);
        line(g,12,10,"英雄名册  "+(selected.ordinal()/4+1)+" / "+((Champion.ALL.length+3)/4),WHITE);
        String state=switch(stage()){case 1->"试炼中";case 2->"等待复命";case 3->"已学成";default->"未入门";};
        line(g,12,53,selected.epithet+" · "+selected.title+"   /   "+state,accent);
        if(own()) {
            int level=view.getInt("Level");
            wrap(g,72,"Lv."+level+"   "+(level==Career.MAX_LEVEL?"满级":view.getInt("XP")+" / "+Career.needXp(level)+" 经验")
                    +"    技能点 "+Career.normalFree(view)+"    进化点 "+(view.getInt("Stars")-Arrays.stream(view.getIntArray("Picks")).map(Art::cost).sum())+"/"+view.getInt("Stars"),MINT);
        } else wrap(g,70,stage()==2?"试炼已完成。右键导师学习永久传承。":selected.trial,MUTED);
        if(selected==Champion.AHRI) {
            wrap(g,111,"手持唤灵符对地面使用，召来九尾导师。进入阿狸传承可查看宝珠、狐火、魅惑、突袭与摄魂夺魄。",WHITE);
        } else if(spec && own()){
            int tier=view.getInt("Stars");
            wrap(g,134,"一阶冷却缩短 15%。二阶可选数值提高 25%，或将冷却缩短至原来的 65%。",MUTED);
            if(tier<3) wrap(g,155,"Lv."+ChampionRoster.LEVELS[tier]+"   "+selected.challenge(tier)+"   "+view.getInt("Progress")+"/"+ChampionRoster.GOALS[tier],accent);
        } else if(slot==4){
            line(g,12,116,selected.passive,accent);wrap(g,133,selected.passiveText,WHITE);
        } else {
            var skill=selected.skills[slot];int rank=own()?view.getIntArray("Ranks")[slot]:1,pick=own()?view.getIntArray("Picks")[slot]:0;
            line(g,12,116,skill.name()+(own()?"   "+rank+" / "+Art.ALL[slot].maxRank()+" 级":""),accent);
            wrap(g,131,skill.description(),WHITE);wrap(g,154,(own()&&rank>0?"当前   ":"一级   ")+skill.stats(Math.max(1,rank),pick),MINT);
        }
        g.fill(x+10,y+209,x+w-10,y+210,0xff4b5769);
        if(!feedback.isEmpty() && ticks-feedbackAt<180) wrap(g,215,feedback,accent);
        else if(locked()) line(g,12,215,"战斗中 · 脱战后可切换传承和重配",MUTED);
        else line(g,12,215,Component.translatable("landmark.runeterra."+selected.id).getString(),MUTED);
    }
}
