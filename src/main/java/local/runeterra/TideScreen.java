package local.runeterra;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.neoforged.neoforge.network.PacketDistributor;

final class TideScreen extends Screen {
    final int token;
    private int a,b;
    private TideTable.Flow flow;
    TideScreen(int token,int a,int b){super(Sidepaths.msg("nami.title"));this.token=token;update(a,b,false);}
    void update(int a,int b,boolean wet){this.a=a;this.b=b;flow=wet?TideTable.release(a,b):null;}
    @Override public boolean isPauseScreen(){return false;}
    @Override protected void init(){
        String[] labels={"nami.a","nami.b","nami.release"};
        for(int i=0;i<3;i++){
            int op=i;
            addRenderableWidget(Button.builder(Sidepaths.msg(labels[i]),v->PacketDistributor.sendToServer(new SideNetwork.Wheel(token,op)))
                    .bounds(width/2-112+i*76,height/2+61,72,18).build());
        }
    }
    @Override public void onClose(){PacketDistributor.sendToServer(new SideNetwork.Wheel(token,3));super.onClose();}
    @Override public void render(GuiGraphics g,int mx,int my,float dt){
        renderBackground(g,mx,my,dt);
        int x=width/2,y=height/2;
        g.fill(x-121,y-88,x+121,y+85,0xff213e42);
        g.fill(x-118,y-85,x+118,y+82,0xff11292d);
        g.drawCenteredString(font,title,x,y-79,0xffcfa4);
        g.drawCenteredString(font,Sidepaths.msg("nami.caption"),x,y-65,0xd0e6df);
        for(int i=0;i<20;i++){
            int cx=x-48+i%5*24,cy=y-39+i/5*24;
            int ports=TideTable.groove(i,a,b);
            if(ports==0)continue;
            boolean handle=i==TideTable.A||i==TideTable.B;
            g.fill(cx-11,cy-11,cx+12,cy+12,handle?0xff70522f:0xff28474c);
            int color=flow!=null&&flow.cells().contains(i)?0xff80f3ea:0xffe0ca91;
            g.fill(cx-2,cy-2,cx+3,cy+3,color);
            if((ports&TideTable.N)!=0)g.fill(cx-2,cy-12,cx+3,cy,color);
            if((ports&TideTable.E)!=0)g.fill(cx,cy-2,cx+12,cy+3,color);
            if((ports&TideTable.S)!=0)g.fill(cx-2,cy,cx+3,cy+12,color);
            if((ports&TideTable.W)!=0)g.fill(cx-12,cy-2,cx,cy+3,color);
            if(handle)g.drawString(font,i==TideTable.A?"A":"B",cx-10,cy-10,0xffffff);
            if(i==17||i==3)g.drawString(font,"≈",cx+3,cy-9,0x93c7dc);
        }
        g.drawString(font,Sidepaths.msg("nami.spring"),x-112,y+6,0xa6efe4);
        g.drawString(font,Sidepaths.msg("nami.pool"),x+63,y+29,0xffd4ac);
        g.drawCenteredString(font,Sidepaths.msg(flow==null?"nami.dry":"nami."+flow.end()),x,y+48,0xc3e3d9);
        for (var widget:renderables) widget.render(g,mx,my,dt);
    }
}
