package local.runeterra;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.neoforged.neoforge.network.PacketDistributor;

final class PumpScreen extends Screen {
    final int token;
    private int a,b;
    private boolean rejected;
    PumpScreen(int token,int a,int b) { super(Sidepaths.msg("vi.title"));this.token=token;update(a,b,0); }
    void update(int a,int b,int mode) {this.a=a;this.b=b;rejected=mode==2;}
    private void valve(int id) { PacketDistributor.sendToServer(new SideNetwork.Valve(token,id)); }
    @Override protected void init() {
        for(int i=0;i<8;i++) {
            int id=i;
            addRenderableWidget(Button.builder(Sidepaths.msg("vi.valve"+i),btn->{if(id==7)onClose();else valve(id);})
                    .bounds(width/2-106+(i%2)*109,height/2+5+(i/2)*19,103,18).build());
        }
    }
    private void cylinder(GuiGraphics g,int x,int bottom,int level,int cap) {
        g.fill(x-20,bottom-cap*8-2,x+21,bottom+1,0xffb89063);
        for(int i=0;i<cap;i++) g.fill(x-18,bottom-(i+1)*8,x+19,bottom-i*8-1,i<level?0xff58c5be:0xff293744);
        g.drawString(font,level+"/"+cap,x+25,bottom-9,0xffead7ad);
    }
    @Override public void render(GuiGraphics g,int mx,int my,float dt) {
        renderBackground(g,mx,my,dt);int x=width/2,y=height/2;
        g.fill(x-114,y-88,x+114,y+86,0xff8f6e50);g.fill(x-112,y-86,x+112,y+84,0xff1f2a31);
        g.drawCenteredString(font,title,x,y-80,0xffffd29c);
        g.drawCenteredString(font,Sidepaths.msg(rejected?"vi.reject":"vi.goal"),x,y-65,0xffffdfa2);
        cylinder(g,x-65,y-6,a,5);cylinder(g,x+37,y-6,b,3);
        for(var w:renderables)w.render(g,mx,my,dt);
    }
    @Override public boolean isPauseScreen(){return false;}
    @Override public void onClose(){valve(7);super.onClose();}
}
