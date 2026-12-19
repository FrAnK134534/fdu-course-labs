import java.io.File;
import java.util.List;
import ptolemy.actor.Manager;
import ptolemy.actor.TypedCompositeActor;
import ptolemy.actor.lib.Recorder;
import ptolemy.data.expr.Parameter;
import ptolemy.data.DoubleToken;
import ptolemy.kernel.util.BasicModelErrorHandler;
import ptolemy.moml.MoMLParser;
import ptolemy.moml.filter.BackwardCompatibility;
public class RunAGV {
 static double val(TypedCompositeActor m,String k)throws Exception{return ((DoubleToken)((Parameter)m.getAttribute(k)).getToken()).doubleValue();}
 public static void main(String[] a)throws Exception {
  MoMLParser.setMoMLFilters(BackwardCompatibility.allFilters());
  java.net.URL url=new File(a[0]).toURI().toURL();
  javax.xml.parsers.DocumentBuilderFactory df=javax.xml.parsers.DocumentBuilderFactory.newInstance();
  df.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd",false);
  org.w3c.dom.Document doc=df.newDocumentBuilder().parse(new File(a[0]));
  org.w3c.dom.Element root=doc.getDocumentElement();
  java.util.ArrayList<org.w3c.dom.Node> remove=new java.util.ArrayList<>();
  for(org.w3c.dom.Node n=root.getFirstChild();n!=null;n=n.getNextSibling())if(n instanceof org.w3c.dom.Element){
   org.w3c.dom.Element e=(org.w3c.dom.Element)n;
   if((e.getTagName().equals("entity")&&(e.getAttribute("name").equals("Plots"))) || (e.getTagName().equals("link")&&(e.getAttribute("port").startsWith("Plots."))))remove.add(n);
  }
  for(org.w3c.dom.Node n:remove)root.removeChild(n);
  java.io.StringWriter xml=new java.io.StringWriter();
  javax.xml.transform.TransformerFactory.newInstance().newTransformer().transform(new javax.xml.transform.dom.DOMSource(doc),new javax.xml.transform.stream.StreamResult(xml));
  TypedCompositeActor m=(TypedCompositeActor)new MoMLParser().parse(url,xml.toString());
  for(int i=1;i<a.length;i++){String[] kv=a[i].split("=",2);Parameter p=(Parameter)m.getAttribute(kv[0]);if(p==null)throw new IllegalArgumentException("Unknown parameter "+kv[0]);p.setExpression(kv[1]);}
  for(String k:new String[]{"stepSize","speed","duration","lookahead","omegaMax","turnAngle","Dmin"})if(!(val(m,k)>0))throw new IllegalArgumentException(k+" must be positive");
  for(String k:new String[]{"epsilon1","epsilon2"})if(!(val(m,k)>=0))throw new IllegalArgumentException(k+" must be nonnegative");
  if(!(val(m,"epsilon1")>0 && val(m,"epsilon1")<val(m,"epsilon2")))throw new IllegalArgumentException("Require 0 < epsilon1 < epsilon2 (metres)");
  m.setModelErrorHandler(new BasicModelErrorHandler());Manager manager=new Manager(m.workspace(),"AGVBatch");m.setManager(manager);manager.execute();
  List data=((Recorder)m.getEntity("Recorder")).getHistory(0);
  if(data.isEmpty())throw new IllegalStateException("No samples");
  System.out.println("Ptolemy completed: "+m.getName()+", samples="+data.size()+", final="+data.get(data.size()-1));
 }
}
