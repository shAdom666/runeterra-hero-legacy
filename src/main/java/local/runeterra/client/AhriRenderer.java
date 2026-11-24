package local.runeterra.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import local.runeterra.AhriMentor;
import local.runeterra.Runeterra;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.culling.Frustum;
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
public final class AhriRenderer extends MobRenderer<AhriMentor,AhriRenderer.Model> {
    private static final ResourceLocation TEXTURE=ResourceLocation.fromNamespaceAndPath("runeterra","textures/entity/ahri.png");

    public AhriRenderer(EntityRendererProvider.Context context) { super(context,new Model(),.48f); }

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Runeterra.AHRI.get(),AhriRenderer::new);
    }
    @Override public ResourceLocation getTextureLocation(AhriMentor entity) { return TEXTURE; }
    @Override public boolean shouldRender(AhriMentor entity,Frustum frustum,double x,double y,double z) {
        // At the edge of the screen the tail fan can remain visible after the torso has left the frustum.
        return super.shouldRender(entity,frustum,x,y,z) || (entity.shouldRender(x,y,z)
                && frustum.isVisible(entity.getBoundingBox().inflate(.95,.18,.95)));
    }

    static final class Model extends EntityModel<AhriMentor> {
        private final AhriMesh close=new AhriMesh("ahri.obj"), distant=new AhriMesh("ahri_distant.obj");
        private final Quaternionf rotation=new Quaternionf(), tailBend=new Quaternionf();
        private AhriMesh mesh=close;
        private float yaw,pitch,time,stride;

        @Override public void setupAnim(AhriMentor entity,float walk,float speed,float age,float headYaw,float headPitch) {
            time=age; yaw=Mth.clamp(headYaw,-52,52); pitch=Mth.clamp(headPitch,-28,28);
            stride=Mth.cos(walk*.6662f)*speed*36;
            var camera=Minecraft.getInstance().getEntityRenderDispatcher();
            mesh=camera.distanceToSqr(entity)>18*18 ? distant : close;
        }

        private void pivot(PoseStack stack,float x,float y,float z,float rx,float ry,float rz) {
            rotation.rotationYXZ(ry*Mth.DEG_TO_RAD,rx*Mth.DEG_TO_RAD,rz*Mth.DEG_TO_RAD);
            stack.rotateAround(rotation,x/16,y/16,z/16);
        }
        private void arm(PoseStack stack,boolean raised) {
            float side=raised ? -1 : 1;
            float breath=Mth.sin(time*.052f+.7f*side);
            pivot(stack,3.12f*side,1.42f,.11f,breath*.82f-stride*side*.22f,0,side*breath*1.22f);
        }
        private void pose(PoseStack stack,String name) {
            switch (name) {
                case "head","earL","earR" -> {
                    pivot(stack,0,-.48f,.05f,pitch,yaw,0);
                    if (!name.equals("head")) {
                        int side=name.equals("earL") ? -1 : 1;
                        float pulse=Math.max(0,Mth.cos(time*.041f+side*1.8f));
                        pulse*=pulse; pulse*=pulse; pulse*=pulse;
                        float twitch=pulse*Mth.sin(time*.29f+side)*4.1f;
                        pivot(stack,side*2,-6.22f,.24f,0,side*.45f*twitch,side*twitch);
                    }
                }
                case "mane" -> pivot(stack,0,-3.85f,2.2f,pitch*.31f,yaw*.43f,Mth.sin(time*.046f)*.82f);
                case "armL" -> arm(stack,true);
                case "armR" -> arm(stack,false);
                case "orb" -> {
                    arm(stack,true);
                    stack.translate(0,Mth.sin(time*.091f)*.019f,0);
                    pivot(stack,-7.04f,2.76f,-2.18f,0,(time*.85f)%360,0);
                }
                case "legL","legR" -> {
                    int sign=name.equals("legL") ? -1 : 1;
                    pivot(stack,1.48f*sign,10.42f,.05f,stride*sign,0,0);
                }
                case "sashL","sashR" -> {
                    int sign=name.equals("sashL") ? -1 : 1;
                    pivot(stack,-.34f,7.83f,-1.88f,-1.3f-.8f*Mth.sin(time*.063f+sign),0,
                            .72f*Mth.sin(time*.047f+sign));
                }
            }
        }
        @Override public void renderToBuffer(PoseStack stack,VertexConsumer buffer,int light,int overlay,int color) {
            for (var part:mesh.parts) {
                if (part.tail()>=0) {
                    int i=part.tail();
                    tailBend.rotationXYZ(.047f*Mth.sin(time*.043f+i*.81f),
                            .103f*Mth.sin(time*.053f+i*.73f),.061f*Mth.cos(time*.047f+i*.87f));
                    mesh.draw(part,stack.last(),buffer,light,overlay,color,tailBend);
                } else {
                    stack.pushPose();
                    pose(stack,part.name());
                    int brightness=part.name().equals("orb") ? LightTexture.FULL_BRIGHT : light;
                    mesh.draw(part,stack.last(),buffer,brightness,overlay,color,null);
                    stack.popPose();
                }
            }
        }
    }
}
