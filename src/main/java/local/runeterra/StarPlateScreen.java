package local.runeterra;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.network.PacketDistributor;

/** Fixed registration lines let the two copper plates be compared without tracking colors. */
final class StarPlateScreen extends Screen {
    private static final int[] X={-46,-18,18,45,-10}, Y={-15,-29,-18,2,21};
    final int token;
    private final int pole;
    private int phase, feedback;
    private final Button[] stars=new Button[X.length];

    StarPlateScreen(int token,int pole) {
        super(Sidepaths.msg("lux.title")); this.token=token; this.pole=pole;
    }
    private int starX(int id) {
        double dx=X[id]-X[pole],dy=Y[id]-Y[pole];
        return width/2+(phase==1?X[pole]+(int)Math.round(.8660254*dx-.5*dy):X[id]);
    }
    private int starY(int id) {
        double dx=X[id]-X[pole],dy=Y[id]-Y[pole];
        return height/2+(phase==1?Y[pole]+(int)Math.round(.5*dx+.8660254*dy):Y[id]);
    }
    private void action(int id) { PacketDistributor.sendToServer(new SideNetwork.Star(token,id)); }
    @Override protected void init() {
        for (int i=0;i<stars.length;i++) {
            int id=i;
            stars[i]=addRenderableWidget(new Button(starX(i)-8,starY(i)-7,16,14,
                    Component.literal(String.valueOf((char)('A'+i))), b->action(id),s -> s.get()) {
                @Override protected void renderWidget(GuiGraphics g,int mx,int my,float dt) {
                    int cx=getX()+8, cy=getY()+7;
                    int rim=isHoveredOrFocused()?0xffffe7bb:0xffb2becb;
                    g.fill(cx-5,cy,cx+6,cy+1,rim);
                    g.fill(cx,cy-5,cx+1,cy+6,rim);
                    g.fill(cx-2,cy-2,cx+3,cy+3,0xffe6b96e);
                    g.fill(cx-1,cy-1,cx+2,cy+2,0xfffff5d5);
                    g.drawString(font,getMessage(),cx+6,cy-8,0xffe9ddb5);
                }
            });
        }
        addRenderableWidget(Button.builder(Sidepaths.msg("lux.flip"),b->action(5)).bounds(width/2-90,height/2+66,112,18).build());
        addRenderableWidget(Button.builder(Sidepaths.msg("lux.close"),b->onClose()).bounds(width/2+26,height/2+66,65,18).build());
        update(phase,feedback);
    }
    void update(int phase,int feedback) {
        this.phase=phase; this.feedback=feedback;
        for(int i=0;i<stars.length;i++) if(stars[i]!=null) {
            stars[i].setPosition(starX(i)-8,starY(i)-7); stars[i].active=feedback!=4;
        }
    }
    @Override public boolean isPauseScreen(){return false;}
    @Override public void onClose(){action(6);super.onClose();}
    @Override public void render(GuiGraphics g,int mx,int my,float dt) {
        renderBackground(g,mx,my,dt);
        int x=width/2,y=height/2;
        g.fill(x-123,y-93,x+123,y+88,0xffa78149);
        g.fill(x-121,y-91,x+121,y+86,0xff152033);
        g.drawCenteredString(font,title,x,y-86,0xffdfae);
        g.drawCenteredString(font,Sidepaths.msg(phase==1?"lux.upper":"lux.lower"),x,y-72,0xe3d9be);
        for (int i=-96;i<=96;i+=16) g.vLine(x+i,y-59,y+43,0xff39465c);
        for (int i=-52;i<=43;i+=16) g.hLine(x-105,x+105,y+i,0xff39465c);
        g.drawCenteredString(font,Sidepaths.msg(switch(feedback) {
            case 2 -> "lux.first"; case 3 -> "lux.moved"; case 4 -> "lux.found"; default -> "lux.compare";
        }),x,y+50,0xffffc0);
        for (var widget:renderables) widget.render(g,mx,my,dt);
    }
}
