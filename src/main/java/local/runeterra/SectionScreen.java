package local.runeterra;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.neoforged.neoforge.network.PacketDistributor;

final class SectionScreen extends Screen {
    final int token;
    private final int[] heights;
    private int[] strips;
    private boolean rejected;
    SectionScreen(int token,int[] heights,int[] strips){
        super(Sidepaths.msg("ezreal.title"));this.token=token;this.heights=heights;update(strips,0);
    }
    void update(int[] strips,int mode){this.strips=strips;rejected=mode==2;}
    private void send(int n){PacketDistributor.sendToServer(new SideNetwork.Join(token,n));}
    private void button(int id,String key,int x,int y,int w){
        addRenderableWidget(Button.builder(Sidepaths.msg(key),b->{if(id==6)onClose();else send(id);}).bounds(x,y,w,18).build());
    }
    @Override protected void init(){
        int x=width/2,y=height/2;
        for(int i=0;i<3;i++)button(i,"ezreal.flip",x-116+i*79,y+13,74);
        button(3,"ezreal.swap",x-78,y+35,74);button(4,"ezreal.swap",x+3,y+35,74);
        button(5,"ezreal.bind",x-83,y+60,81);button(6,"lux.close",x+3,y+60,79);
    }
    @Override public boolean isPauseScreen(){return false;}
    @Override public void onClose(){send(6);super.onClose();}
    @Override public void render(GuiGraphics g,int mx,int my,float dt){
        renderBackground(g,mx,my,dt);int x=width/2,y=height/2;
        g.fill(x-124,y-90,x+124,y+83,0xff927652);g.fill(x-122,y-88,x+122,y+81,0xff2e2924);
        g.drawCenteredString(font,title,x,y-82,0xffffe2b2);
        g.drawCenteredString(font,Sidepaths.msg("ezreal.goal",heights[0],heights[3]),x,y-65,0xffffdaba);
        for(int i=0;i<3;i++){
            int left=x-116+i*79;int a=SurveyAtlas.edge(heights,strips[i],false),b=SurveyAtlas.edge(heights,strips[i],true);
            g.fill(left,y-49,left+74,y+9,0xffe4cfaa);
            for(int j=0;j<66;j++){
                int h=(int)Math.round(a+(b-a)*j/65.0);
                int level=y-6-Math.clamp(h,0,20)*2;
                g.fill(left+4+j,level,left+5+j,y+7,0xffad7951);
                g.fill(left+4+j,level,left+5+j,level+2,0xff49372d);
            }
            g.drawString(font,""+a,left+3,y-47,0xff492d20,false);g.drawString(font,""+b,left+58,y-47,0xff492d20,false);
        }
        if(rejected)g.drawCenteredString(font,Sidepaths.msg("ezreal.reject"),x,y-102,0xffffd998);
        for(var w:renderables)w.render(g,mx,my,dt);
    }
}
