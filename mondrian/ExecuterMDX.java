import mondrian.olap.*;
import java.nio.file.*;
import java.util.*;
public class ExecuterMDX {
  public static void main(String[] args) throws Exception {
    Util.PropertyList props = new Util.PropertyList();
    props.put("Provider", "mondrian");
    props.put("Jdbc", "jdbc:sqlserver://127.0.0.1:1433;databaseName=FlightsDW;encrypt=true;trustServerCertificate=true");
    props.put("JdbcDrivers", "com.microsoft.sqlserver.jdbc.SQLServerDriver");
    props.put("JdbcUser", "flights_metabase_reader");
    props.put("JdbcPassword", System.getenv("FLIGHTS_READER_PASSWORD"));
    props.put("Catalog", Paths.get(args[0]).toUri().toString());
    Connection conn = mondrian.olap.DriverManager.getConnection(props, null);
    try {
      for (int k=1;k<args.length;k++) {
        String q = Files.readString(Paths.get(args[k]));
        long t=System.nanoTime();
        Result r = conn.execute(conn.parseQuery(q));
        try {
          System.out.println("MDX_QUERY\t"+Paths.get(args[k]).getFileName()+"\t"+((System.nanoTime()-t)/1e6));
          Axis[] axes=r.getAxes();
          int nr=axes.length>1?axes[1].getPositions().size():1;
          for(int y=0;y<nr;y++) for(int x=0;x<axes[0].getPositions().size();x++) {
            String row=axes.length>1?axes[1].getPositions().get(y).toString():"TOTAL";
            String col=axes[0].getPositions().get(x).get(0).getName();
            Object v=r.getCell(axes.length>1?new int[]{x,y}:new int[]{x}).getValue();
            System.out.println("MDX_CELL\t"+row+"\t"+col+"\t"+v);
          }
        } finally {r.close();}
      }
    } finally {conn.close();}
  }
}
