package local.runeterra;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/** Standalone compass regression suite; no Minecraft client or save required. */
public final class RoadCourseCheck {
    static RoadCourse.Point p(int x,int y,int z){return new RoadCourse.Point(x,y,z);}
    static RoadCourse.Point rotate(RoadCourse.Point p,int times) {
        for(int i=0;i<times;i++)p=p(-p.z(),p.y(),p.x());
        return p;
    }
    static void equals(Object expected,Object actual,String label) {
        if(!expected.equals(actual))throw new AssertionError(label+": expected "+expected+" got "+actual);
    }
    public static void main(String[] args) throws Exception {
        var a=p(0,12,0); var corner=p(10,12,0); var door=p(10,12,10);
        var straight=List.of(a,corner,door);
        equals(corner,RoadCourse.guide(straight,List.of(),8,12,0).point(),"do not jump the corner at 2m");
        equals(door,RoadCourse.guide(straight,List.of(),9,12,0).point(),"advance after reaching the corner");
        equals(door,RoadCourse.guide(straight,List.of(),10,12,0).point(),"at the corner");
        equals(door,RoadCourse.guide(List.of(a,corner,corner,door),List.of(),10,12,0).point(),"skip coincident waypoints");
        equals(door,RoadCourse.guide(straight,List.of(a,p(0,12,5)),10,12,2).point(),"ignore disconnected shortcut");
        if(RoadCourse.guide(List.of(a,a),List.of(),0,12,0)!=null)throw new AssertionError("coincident-only route");
        var flat=List.of(a,corner,p(20,12,0));
        var stair=List.of(a,p(0,12,-10),p(10,12,-10),corner);
        var branch=RoadCourse.guide(flat,stair,4,12,-10);
        equals(p(10,12,-10),branch.point(),"continue within the shortcut");
        equals(true,branch.shortcut(),"shortcut hint selected");
        var merge=RoadCourse.guide(flat,stair,10,12,0);
        equals(p(20,12,0),merge.point(),"same compass use continues beyond the merge");
        equals(2,merge.mainIndex(),"correct localized main hint after merge");
        equals(false,merge.shortcut(),"main-route hint after merge");
        equals(corner,RoadCourse.guide(flat,stair,10,12,-2).point(),"don't jump the merge corner");
        var up=List.of(p(0,12,0),p(0,12,10),p(10,20,10));
        var lower=List.of(p(0,12,0),p(5,8,0),p(5,8,10),p(0,12,10));
        equals(true,RoadCourse.guide(up,lower,5,8,5).shortcut(),"prefer the correct elevation");

        int groups=0, points=0;
        for(String line:Files.readAllLines(Path.of(args[0]))) {
            var parts=line.split("\\|");
            var main=read(parts[1]); var cut=read(parts[2]); var crossing=cut.getLast();
            int mergeIndex=main.indexOf(crossing);
            if(mergeIndex<1 || mergeIndex>=main.size()-1)throw new AssertionError("invalid merge: "+parts[0]);
            for(int r=0;r<4;r++) {
                final int rotation=r;
                var m=main.stream().map(v->rotate(v,rotation)).toList();
                var c=cut.stream().map(v->rotate(v,rotation)).toList();
                for(int i=0;i<m.size()-1;i++) {
                    var q=m.get(i);
                    var step=RoadCourse.guide(m,c,q.x(),q.y(),q.z());
                    equals(m.get(i+1),step.point(),parts[0]+" main waypoint "+i+" rotation "+r);
                    equals(i+1,step.mainIndex(),parts[0]+" localized index");
                    points++;
                }
                var q=c.getLast();
                var step=RoadCourse.guide(m,c,q.x(),q.y(),q.z());
                equals(m.get(mergeIndex+1),step.point(),parts[0]+" shortcut merge rotation "+r);
                groups++;
            }
        }
        System.out.printf("Compass checks passed: synthetic scenarios, %d authored-waypoint checks; %d authored merges across four rotations.%n",points,groups);
    }
    static List<RoadCourse.Point> read(String row) {
        var list=new ArrayList<RoadCourse.Point>();
        for(String s:row.split(";")){
            var c=s.split(",");list.add(p(Integer.parseInt(c[0]),Integer.parseInt(c[1]),Integer.parseInt(c[2])));
        }
        return list;
    }
}
