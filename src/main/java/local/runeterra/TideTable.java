package local.runeterra;

import java.util.ArrayList;
import java.util.List;

/** Five columns, north at top. Each bit of a groove is an open end (NESW). */
final class TideTable {
    static final int N=1, E=2, S=4, W=8;
    static final int SPRING=10, A=12, B=8, PEARL=19;
    static int groove(int cell, int a, int b) {
        return switch (cell) {
            case A -> elbow(a);
            case B -> elbow(b);
            case SPRING -> E;
            case 11 -> W|E;
            case 7 -> S|E;
            case 13 -> N|S;
            case 18 -> N|E;
            case PEARL -> W;
            case 3 -> S;
            case 17 -> N;
            default -> 0;
        };
    }
    private static int elbow(int angle) {
        return switch (angle & 3) { case 0 -> N|E; case 1 -> E|S; case 2 -> S|W; default -> W|N; };
    }
    record Flow(String end, List<Integer> cells) {}
    static Flow release(int a, int b) {
        List<Integer> cells=new ArrayList<>();
        int cell=SPRING, exit=E;
        cells.add(cell);
        while (true) {
            int x=cell%5+(exit==E?1:exit==W?-1:0);
            int y=cell/5+(exit==S?1:exit==N?-1:0);
            if (x<0 || x>=5 || y<0 || y>=4) return new Flow("blocked",cells);
            cell=x+5*y;
            int inlet=((exit<<2)|(exit>>2))&15;
            int ports=groove(cell,a,b);
            if ((ports&inlet)==0 || cells.contains(cell)) return new Flow("blocked",cells);
            cells.add(cell);
            if (cell==PEARL) return new Flow("pearl",cells);
            if (cell==3 || cell==17) return new Flow("sea",cells);
            exit=ports^inlet;
        }
    }
}
