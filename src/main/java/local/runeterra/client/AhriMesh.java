package local.runeterra.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import it.unimi.dsi.fastutil.floats.FloatArrayList;
import it.unimi.dsi.fastutil.ints.IntArrayList;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.regex.Pattern;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** Shared OBJ corners are transformed once per part and reused by adjacent quads. */
final class AhriMesh {
    private static final int STRIDE=9;
    private static final Pattern FIELDS=Pattern.compile("\\s+");
    private static final float ROOT_Y=8.8f/16, ROOT_Z=1.52f/16;

    record Part(String name,float[] vertices,int[] corners,int tail) {}
    final List<Part> parts=new ArrayList<>();
    private final float[] transformed;
    private final Vector3f pos=new Vector3f(), normal=new Vector3f();

    AhriMesh(String filename) {
        var location=ResourceLocation.fromNamespaceAndPath("runeterra","models/entity/"+filename);
        var positions=new ArrayList<float[]>();
        var uvs=new ArrayList<float[]>();
        var normals=new ArrayList<float[]>();
        int largest=0;
        try (var reader=Minecraft.getInstance().getResourceManager().openAsReader(location)) {
            Builder part=null;
            String line;
            while ((line=reader.readLine())!=null) {
                if (line.isBlank() || line.charAt(0)=='#') continue;
                String[] f=FIELDS.split(line.trim());
                switch (f[0]) {
                    case "o" -> {
                        if (part!=null) parts.add(part.finish());
                        part=new Builder(f[1]);
                    }
                    case "v" -> positions.add(triple(f,1f/16));
                    case "vn" -> normals.add(triple(f,1));
                    case "vt" -> uvs.add(new float[]{Float.parseFloat(f[1]),1-Float.parseFloat(f[2]),
                            f.length>3 ? Float.parseFloat(f[3]) : 0});
                    case "f" -> {
                        if (part==null || f.length!=5) throw new IOException("Expected a named OBJ quad");
                        for (int i=1;i<=4;i++) part.corner(f[i],positions,uvs,normals);
                    }
                }
            }
            if (part!=null) parts.add(part.finish());
        } catch (IOException e) {
            throw new UncheckedIOException("Unable to read "+location,e);
        }
        for (Part part:parts) largest=Math.max(largest,part.vertices.length/STRIDE);
        transformed=new float[largest*6];
    }
    private static float[] triple(String[] f,float scale) {
        return new float[]{Float.parseFloat(f[1])*scale,Float.parseFloat(f[2])*scale,Float.parseFloat(f[3])*scale};
    }
    private static final class Builder {
        final String name;
        final FloatArrayList vertices=new FloatArrayList();
        final IntArrayList indices=new IntArrayList();
        final HashMap<String,Integer> corners=new HashMap<>();
        Builder(String name) { this.name=name; }
        void corner(String token,List<float[]> positions,List<float[]> uvs,List<float[]> normals) {
            Integer index=corners.get(token);
            if (index==null) {
                int slash=token.indexOf('/'),last=token.lastIndexOf('/');
                float[] xyz=positions.get(Integer.parseInt(token,0,slash,10)-1);
                float[] uv=uvs.get(Integer.parseInt(token,slash+1,last,10)-1);
                float[] n=normals.get(Integer.parseInt(token,last+1,token.length(),10)-1);
                index=vertices.size()/STRIDE;
                corners.put(token,index);
                vertices.addElements(vertices.size(),xyz);
                vertices.add(uv[0]); vertices.add(uv[1]);
                vertices.addElements(vertices.size(),n);
                vertices.add(uv[2]);
            }
            indices.add(index.intValue());
        }
        Part finish() {
            int tail=name.length()==5 && name.startsWith("tail") ? Character.digit(name.charAt(4),10) : -1;
            return new Part(name,vertices.toFloatArray(),indices.toIntArray(),tail);
        }
    }

    void draw(Part part,PoseStack.Pose pose,VertexConsumer out,int light,int overlay,int color,Quaternionf bend) {
        float[] src=part.vertices;
        for (int i=0,j=0;i<src.length;i+=STRIDE,j+=6) {
            float x=src[i], y=src[i+1], z=src[i+2];
            float nx=src[i+5], ny=src[i+6], nz=src[i+7];
            if (bend!=null) {
                float w=src[i+8];
                bend.transform(x,y-ROOT_Y,z-ROOT_Z,pos);
                x+=(pos.x-x)*w; y+=(pos.y+ROOT_Y-y)*w; z+=(pos.z+ROOT_Z-z)*w;
                bend.transform(nx,ny,nz,normal);
                nx+=(normal.x-nx)*w; ny+=(normal.y-ny)*w; nz+=(normal.z-nz)*w;
            }
            pose.pose().transformPosition(x,y,z,pos);
            pose.transformNormal(nx,ny,nz,normal);
            transformed[j]=pos.x; transformed[j+1]=pos.y; transformed[j+2]=pos.z;
            transformed[j+3]=normal.x; transformed[j+4]=normal.y; transformed[j+5]=normal.z;
        }
        for (int corner:part.corners) {
            int j=corner*6, uv=corner*STRIDE+3;
            out.addVertex(transformed[j],transformed[j+1],transformed[j+2],color,src[uv],src[uv+1],overlay,light,
                    transformed[j+3],transformed[j+4],transformed[j+5]);
        }
    }
}
