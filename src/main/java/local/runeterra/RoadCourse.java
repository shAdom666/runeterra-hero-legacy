package local.runeterra;

import java.util.List;

/** Local path selection; independent of the game and save data. Point indices are localization keys. */
final class RoadCourse {
    record Point(int x, int y, int z) {
        double distance(double a, double b, double c) {
            return square(a-x)+square(b-y)+square(c-z);
        }
    }
    record Step(Point point, int mainIndex, boolean shortcut, double distance) {}
    private record Leg(int end, double distance) {}
    private static final double ARRIVAL_SQUARED=1.5625;
    private static final double SHORTCUT_BIAS=2.25;

    private static double square(double n) { return n*n; }

    private static Leg nearest(List<Point> path, double x, double y, double z) {
        Leg best=null;
        for(int i=1;i<path.size();i++) {
            var a=path.get(i-1);
            var b=path.get(i);
            double dx=b.x-a.x, dy=b.y-a.y, dz=b.z-a.z;
            double length=square(dx)+square(dy)+square(dz);
            if(length==0)continue;
            double t=Math.clamp(((x-a.x)*dx+(y-a.y)*dy+(z-a.z)*dz)/length,0,1);
            double d=square(x-a.x-t*dx)+square(y-a.y-t*dy)+square(z-a.z-t*dz);
            if(best==null || d<best.distance)best=new Leg(i,d);
        }
        return best;
    }

    private static int nextIndex(List<Point> path, int end, double x, double y, double z) {
        if(path.get(end).distance(x,y,z)>ARRIVAL_SQUARED)return end;
        while(end+1<path.size() && path.get(end+1).equals(path.get(end)))end++;
        return end+1<path.size()?end+1:end;
    }

    static Step guide(List<Point> main, List<Point> shortcut, double x, double y, double z) {
        var avenue=nearest(main,x,y,z);
        if(avenue==null)return null;
        var cut=nearest(shortcut,x,y,z);
        if(cut!=null && cut.distance+SHORTCUT_BIAS<avenue.distance) {
            var end=shortcut.getLast();
            int merge=main.lastIndexOf(end);
            if(merge>=1) {
                int stop=nextIndex(shortcut,cut.end,x,y,z);
                if(stop==shortcut.size()-1 && end.distance(x,y,z)<=ARRIVAL_SQUARED) {
                    int onward=nextIndex(main,merge,x,y,z);
                    return new Step(main.get(onward),onward,false,cut.distance);
                }
                return new Step(shortcut.get(stop),-1,true,cut.distance);
            }
        }
        int forward=nextIndex(main,avenue.end,x,y,z);
        return new Step(main.get(forward),forward,false,avenue.distance);
    }

    private RoadCourse() {}
}
