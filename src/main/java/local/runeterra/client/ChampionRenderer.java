package local.runeterra.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import local.runeterra.Champion;
import local.runeterra.ChampionMentor;
import local.runeterra.Runeterra;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import org.joml.Quaternionf;

@EventBusSubscriber(modid="runeterra",value=Dist.CLIENT)
public final class ChampionRenderer extends MobRenderer<ChampionMentor,ChampionRenderer.Model> {
    private static final ResourceLocation PALETTE=ResourceLocation.fromNamespaceAndPath("runeterra","textures/entity/champion_palette.png");
    private ChampionRenderer(EntityRendererProvider.Context ctx,Champion h) { super(ctx,new Model(h),h==Champion.GAREN?.50f:.40f); }
    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        for (Champion hero : Champion.ALL) if (hero!=Champion.AHRI)
            event.registerEntityRenderer(Runeterra.mentorType(hero),ctx->new ChampionRenderer(ctx,hero));
    }
    @Override public ResourceLocation getTextureLocation(ChampionMentor e){return PALETTE;}
    static final class Model extends EntityModel<ChampionMentor> {
        final AhriMesh close,distant;
        final Champion hero;
        AhriMesh mesh;
        final Quaternionf rotation=new Quaternionf();
        float yaw,pitch,age,stride;
        Model(Champion h){
            hero=h; close=new AhriMesh(h.id+".obj"); distant=new AhriMesh(h.id+"_distant.obj"); mesh=close;
        }
        @Override public void setupAnim(ChampionMentor e,float walk,float speed,float time,float headYaw,float headPitch){
            yaw=Mth.clamp(headYaw,-48,48); pitch=Mth.clamp(headPitch,-24,25); age=time; stride=Mth.cos(walk*.666f)*speed*.45f;
            mesh=net.minecraft.client.Minecraft.getInstance().getEntityRenderDispatcher().distanceToSqr(e)>24*24 ? distant : close;
        }
        private void pivot(PoseStack stack,float x,float y,float z,float rx,float ry,float rz){
            rotation.rotationYXZ(ry,rx,rz); stack.rotateAround(rotation,x/16,y/16,z/16);
        }
        @Override public void renderToBuffer(PoseStack pose,VertexConsumer out,int light,int overlay,int color){
            for(var part:mesh.parts){
                pose.pushPose();
                switch(part.name()){
                    case "head" -> pivot(pose,0,.1f,0,pitch*Mth.DEG_TO_RAD,yaw*Mth.DEG_TO_RAD,0);
                    case "cape" -> pivot(pose,0,1,1.5f,-.024f+.022f*Mth.sin(age*.049f),0,.012f*Mth.sin(age*.053f));
                    case "instrument" -> pose.translate(0,.018f*Mth.sin(age*.065f),0);
                    case "tailfin" -> pivot(pose,.6f,22.4f,5.1f,0,.10f*Mth.sin(age*.085f+stride),0);
                    case "left","weapon","gem" -> pivot(pose,-4,.9f,0,(hero==Champion.ASHE ? -.28f : -.12f)+.017f*Mth.sin(age*.055f)+stride*.33f,0,hero==Champion.GAREN ? .13f : .055f);
                    case "right" -> pivot(pose,4,.9f,0,-.014f*Mth.sin(age*.055f)-stride*.33f,0,.012f);
                    case "bootL" -> pivot(pose,-1.55f,10.5f,0,-stride,0,0);
                    case "bootR" -> pivot(pose,1.55f,10.5f,0,stride,0,0);
                }
                mesh.draw(part,pose.last(),out,part.name().equals("gem")?LightTexture.FULL_BRIGHT:light,overlay,color,null);
                pose.popPose();
            }
        }
    }
}
