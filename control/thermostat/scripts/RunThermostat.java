import java.io.File;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import ptolemy.actor.Manager;
import ptolemy.actor.TypedCompositeActor;
import ptolemy.actor.lib.Recorder;
import ptolemy.data.DoubleToken;
import ptolemy.data.expr.Parameter;
import ptolemy.moml.MoMLParser;
import ptolemy.moml.filter.BackwardCompatibility;
import ptolemy.moml.filter.RemoveGraphicalClasses;
import ptolemy.kernel.util.BasicModelErrorHandler;

/** Runs the real Ptolemy engine and exports Recorder's committed observations. */
public final class RunThermostat {
    private static double value(TypedCompositeActor m, String n) throws Exception {
        return ((DoubleToken) ((Parameter)m.getAttribute(n)).getToken()).doubleValue();
    }
    public static void main(String[] args) throws Exception {
        if (args.length < 2) throw new IllegalArgumentException("Usage: RunThermostat model.xml output.csv [parameter=value ...]");
        MoMLParser.setMoMLFilters(BackwardCompatibility.allFilters());
        MoMLParser.addMoMLFilter(new RemoveGraphicalClasses());
        TypedCompositeActor model = (TypedCompositeActor)new MoMLParser().parse(null, new File(args[0]).toURI().toURL());
        for (int i=2; i<args.length; i++) {
            String[] kv=args[i].split("=",2);
            Parameter p=(Parameter)model.getAttribute(kv[0]);
            if (p==null) throw new IllegalArgumentException("Unknown parameter: "+kv[0]);
            p.setExpression(kv[1]);
        }
        if (!(value(model,"heatOnThreshold") < value(model,"heatOffThreshold")))
            throw new IllegalArgumentException("heatOnThreshold must be less than heatOffThreshold");
        if (!(value(model,"heatingRate") > 0 && value(model,"coolingRate") < 0))
            throw new IllegalArgumentException("heatingRate must be positive and coolingRate negative");
        if (!(value(model,"stepSize") > 0 && value(model,"duration") > 0 && value(model,"noiseStandardDeviation") >= 0))
            throw new IllegalArgumentException("stepSize/duration must be positive and noise SD nonnegative");
        model.setModelErrorHandler(new BasicModelErrorHandler());
        Manager manager=new Manager(model.workspace(), "Lab1Batch");
        model.setManager(manager);
        manager.execute();
        Recorder recorder=(Recorder)model.getEntity("Recorder");
        List times=recorder.getTimeHistory(), temperatures=recorder.getHistory(0), rates=recorder.getHistory(1);
        if (times.isEmpty() || temperatures.size()!=times.size() || rates.size()!=times.size())
            throw new IllegalStateException("Incomplete Recorder output");
        try(PrintWriter out=new PrintWriter(new File(args[1]),StandardCharsets.UTF_8)) {
            out.println("sample,time,temperature,heat,mode");
            for (int i=0;i<times.size();i++) {
                double time=((Number)times.get(i)).doubleValue();
                double temperature=((DoubleToken)temperatures.get(i)).doubleValue();
                double heat=((DoubleToken)rates.get(i)).doubleValue();
                if (!Double.isFinite(time) || !Double.isFinite(temperature)) throw new IllegalStateException("Nonfinite output");
                out.printf(Locale.ROOT,"%d,%.12f,%.12f,%.12f,%s%n",i,time,temperature,heat,heat>0?"heating":"cooling");
            }
        }
        System.out.println("Ptolemy II 11.0.1 completed: "+model.getName()+", samples="+times.size()+", output="+args[1]);
    }
}
