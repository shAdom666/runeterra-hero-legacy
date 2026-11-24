import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Packs the painted source textures and trim swatches into the mentor's single diffuse atlas. */
class MentorAtlas {
    private static final int PAD=3;
    private final BufferedImage sheet=new BufferedImage(1024,1024,BufferedImage.TYPE_INT_RGB);

    public static void main(String[] args) throws Exception {
        Path art=Path.of(args[0]);
        var pack=new MentorAtlas();
        var face=ImageIO.read(art.resolve("face-classic.png").toFile());
        var mats=ImageIO.read(art.resolve("materials.png").toFile());
        int w=mats.getWidth()/2,h=mats.getHeight()/2;
        pack.tile(face,0,0,512,512,RenderingHints.VALUE_INTERPOLATION_NEAREST_NEIGHBOR);
        pack.tile(mats.getSubimage(2,2,w-4,h-4),512,0,256,512);
        pack.tile(mats.getSubimage(w+2,2,w-4,h-4),768,0,256,512);
        pack.tile(mats.getSubimage(2,h+2,w-4,h-4),0,512,384,384);
        pack.tile(mats.getSubimage(w+2,h+2,w-4,h-4),384,512,384,384);
        pack.swatch(768,512,0xc6adb4,0xfff3df,"silk");
        pack.swatch(896,512,0x842536,0xdc4b4b,"silk");
        pack.swatch(768,640,0x44192e,0x8a2c42,"silk");
        pack.swatch(896,640,0x91603d,0xffdfa0,"gold");
        pack.swatch(768,768,0xe8b399,0xffdbc1,"skin");
        pack.swatch(896,768,0x85445b,0xe8a1a7,"ear");
        pack.swatch(768,896,0x30243a,0x603549,"silk");
        pack.swatch(896,896,0x157c8e,0xa1f4e1,"gold");
        ImageIO.write(pack.sheet,"png",Path.of(args[1]).toFile());
    }

    private void swatch(int x,int y,int dark,int light,String material) {
        var swatch=new BufferedImage(128,128,BufferedImage.TYPE_INT_RGB);
        for (int j=0;j<128;j++) for(int i=0;i<128;i++) {
            double u=i/127.0,v=j/127.0;
            double s=switch(material) {
                case "gold" -> .45+.22*Math.sin(u*13+v*4)+.21*Math.pow(Math.abs(Math.cos(u*5+v*2)),8);
                case "skin" -> .63+.12*Math.cos((u-.5)*5)-.08*v;
                case "ear" -> .32+.44*v+.1*Math.cos((u-.5)*6)+.06*Math.sin(u*100-v*9);
                default -> .54+.18*Math.cos(u*11+v*3)+.08*Math.cos(u*24-v*3);
            };
            int rgb=0;
            for(int shift:new int[]{16,8,0}) {
                int a=dark>>shift&255,b=light>>shift&255;
                rgb|=(int)Math.round(a+(b-a)*Math.clamp(s,0,1))<<shift;
            }
            swatch.setRGB(i,j,rgb);
        }
        tile(swatch,x,y,128,128);
    }

    private void tile(BufferedImage image,int x,int y,int w,int h) {
        tile(image,x,y,w,h,RenderingHints.VALUE_INTERPOLATION_BICUBIC);
    }

    private void tile(BufferedImage image,int x,int y,int w,int h,Object interpolation) {
        Graphics2D g=sheet.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_INTERPOLATION,interpolation);
        g.drawImage(image,x+PAD,y+PAD,w-2*PAD,h-2*PAD,null);
        g.dispose();
        for(int j=0;j<h;j++) for(int i=0;i<w;i++) {
            if (i>=PAD && i<w-PAD && j>=PAD && j<h-PAD) continue;
            sheet.setRGB(x+i,y+j,sheet.getRGB(x+Math.clamp(i,PAD,w-PAD-1),y+Math.clamp(j,PAD,h-PAD-1)));
        }
    }
}
