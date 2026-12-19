import java.io.*;
import java.awt.*;
import javax.swing.SwingUtilities;
import javax.imageio.ImageIO;
import ptolemy.vergil.VergilApplication;
import ptolemy.vergil.basic.BasicGraphFrame;
import ptolemy.actor.*;
import ptolemy.actor.lib.gui.PlotterBase;
import ptolemy.data.expr.Parameter;
import ptolemy.kernel.util.NamedObj;
import ptolemy.plot.Plot;
/** Native Ptolemy graph/plot export. No screen capture or window-frame synthesis. */
public class ExportAGV extends VergilApplication {
 TypedCompositeActor active;String dir,out;
 ExportAGV(String d,String o)throws Exception{super(new String[]{"-ptiny",new File(d,"AGV_FSM.xml").getAbsolutePath()});dir=d;out=o;for(NamedObj n:models())if(n.getName().equals("AGV_FSM"))active=(TypedCompositeActor)n;}
 void select(String kind)throws Exception{
  if(kind.equals("PurePursuit")){File f=new File(dir,"AGV_PurePursuit.xml");_configuration.openModel(null,f.toURI().toURL(),f.toURI().toURL().toString());for(NamedObj n:models())if(n.getName().equals("AGV_PurePursuit"))active=(TypedCompositeActor)n;}
 }
 void execute(String kind)throws Exception{
  SwingUtilities.invokeAndWait(()->{try{select(kind);}catch(Exception e){throw new RuntimeException(e);}});
  ((Parameter)active.getAttribute("outputFile")).setExpression("gui_"+kind+".csv");
  Manager manager=active.getManager();if(manager==null){manager=new Manager(active.workspace(),"ExportRun");active.setManager(manager);}manager.execute();
  SwingUtilities.invokeAndWait(()->{try{
   if(kind.equals("FSM")){
    BasicGraphFrame f=BasicGraphFrame.getBasicGraphFrame(active);f.zoomReset();f.zoomFit();
    try(FileOutputStream stream=new FileOutputStream(new File(out,"01_model.png"))){f.writeImage(stream,"png",Color.WHITE);}
   }
   Plot tr=(Plot)((PlotterBase)active.getEntity("Plots.Trajectory")).plot;
   tr.setTitle(kind+" trajectory");tr.setXRange(-11.5,11.5);tr.setYRange(-11.5,11.5);tr.addLegend(0,"Reference");tr.addLegend(1,"AGV");tr.setLabelFont("SansSerif-PLAIN-20");tr.setTitleFont("SansSerif-BOLD-23");
   ImageIO.write(tr.exportImage(new Rectangle(1000,800)),"png",new File(out,kind.equals("FSM")?"04_fsm_trajectory.png":"07_pp_trajectory.png"));
   Plot e=(Plot)((PlotterBase)active.getEntity("Plots.ErrorPlot")).plot;e.setTitle(kind+" signed segment error");e.setLabelFont("SansSerif-PLAIN-20");e.setTitleFont("SansSerif-BOLD-23");e.setXRange(0,400);e.setYRange(-.7,.15);
   ImageIO.write(e.exportImage(new Rectangle(1400,460)),"png",new File(out,kind.equals("FSM")?"05_fsm_error.png":"08_pp_error.png"));
   e.setXRange(50,400);e.setYRange(-.04,.08);
   ImageIO.write(e.exportImage(new Rectangle(1400,460)),"png",new File(out,kind.equals("FSM")?"09_fsm_steady.png":"10_pp_steady.png"));
  }catch(Exception e){throw new RuntimeException(e);}});System.out.println("EXPORTED "+kind);
 }
 public static void main(String[] a){try{final ExportAGV[] app=new ExportAGV[1];SwingUtilities.invokeAndWait(()->{try{app[0]=new ExportAGV(a[0],a[1]);}catch(Exception e){throw new RuntimeException(e);}});app[0].execute("FSM");app[0].execute("PurePursuit");System.exit(0);}catch(Exception e){e.printStackTrace();System.exit(1);}}
}
