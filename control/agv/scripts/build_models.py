"""Build portable MoML models using standard Ptolemy actors only."""
from pathlib import Path
import xml.etree.ElementTree as E
import math, csv
ROOT=Path(__file__).resolve().parents[1]
P='ptolemy.data.expr.Parameter'; S='ptolemy.kernel.util.StringAttribute'
def prop(o,n,c=P,v=None):
 a={'name':n,'class':c}
 if v is not None:a['value']=str(v)
 return E.SubElement(o,'property',a)
def loc(o,x,y):prop(o,'_location','ptolemy.kernel.util.Location',f'[{x},{y}]')
def actor(o,n,c,x,y):
 a=E.SubElement(o,'entity',{'name':n,'class':c});loc(a,x,y);return a
def port(o,n,d):
 a=E.SubElement(o,'port',{'name':n,'class':'ptolemy.actor.TypedIOPort'});E.SubElement(a,'property',name=d);return a
def wire(o,n,*ports,xy=None):
 a=E.SubElement(o,'relation',{'name':n,'class':'ptolemy.actor.TypedIORelation'})
 if xy:E.SubElement(a,'vertex',name='junction',value=f'[{xy[0]},{xy[1]}]')
 for p in ports:E.SubElement(o,'link',port=p,relation=n)
def expr(o,n,s,ins,x,y):
 a=actor(o,n,'ptolemy.actor.lib.Expression',x,y);prop(a,'expression',S,s)
 icon=prop(a,'_icon','ptolemy.vergil.icon.BoxedValueIcon');prop(icon,'attributeName',S,'expression');prop(icon,'displayWidth',P,'16')
 for p in ins:port(a,p,'input')
 return a
def note(o,n,s,x,y,size=13):
 a=prop(o,n,'ptolemy.vergil.kernel.attributes.TextAttribute');prop(a,'text',S,s);prop(a,'textSize',P,size);loc(a,x,y)
def plot(o,n,cls,x,y,title,xlabel,ylabel):
 a=actor(o,n,'ptolemy.actor.lib.gui.'+cls,x,y)
 prop(a,'_plotSize','ptolemy.actor.gui.SizeAttribute','[800,420]')
 if cls=='SequencePlotter':prop(a,'xUnit',P,'stepSize')
 c=E.SubElement(a,'configure');c.append(E.ProcessingInstruction('plotml',f'<plot><title>{title}</title><xLabel>{xlabel}</xLabel><yLabel>{ylabel}</yLabel><default connected="yes" marks="none" stems="no"/></plot>'))
 return a
def save(m,name):
 E.indent(m,space='  ')
 (ROOT/'models'/name).write_text('<?xml version="1.0" standalone="no"?>\n<!DOCTYPE entity PUBLIC "-//UC Berkeley//DTD MoML 1//EN" "http://ptolemy.eecs.berkeley.edu/xml/dtd/MoML_1.dtd">\n'+E.tostring(m,encoding='unicode')+'\n')
def build(improved):
 name='AGV_PurePursuit' if improved else 'AGV_FSM'
 m=E.Element('entity',{'name':name,'class':'ptolemy.actor.TypedCompositeActor'})
 prop(m,'_createdBy','ptolemy.kernel.attributes.VersionAttribute','11.0.1')
 prop(m,'_vergilSize','ptolemy.actor.gui.SizeAttribute','[1120,660]')
 d=prop(m,'SDFDirector','ptolemy.domains.sdf.kernel.SDFDirector');loc(d,60,40)
 prop(d,'iterations',P,'roundToInt(duration/stepSize)+1');prop(d,'period',P,'stepSize')
 params=[('stepSize','0.2'),('speed','0.2'),('turnAngle','0.04'),('epsilon1','0.02'),('epsilon2','0.08'),('Dmin','0.2'),('lookahead','0.8'),('omegaMax','1.5'),('duration','400.0'),('initialX','10.6'),('initialY','0.0'),('initialTheta','PI/2.0')]
 for i,(n,v) in enumerate(params):
  p=prop(m,n,P,v);prop(p,'_icon','ptolemy.vergil.icon.ValueIcon');loc(p,210+(i//4)*250,25+(i%4)*23)
 prop(m,'outputFile','ptolemy.data.expr.StringParameter','result_'+('pure_pursuit' if improved else 'fsm')+'.csv')
 prop(m,'startEnabled',P,'true');prop(m,'stopRequest',P,'false');prop(m,'headingCompensation',P,'true')
 pcount=prop(m,'pathPointCount',P,'40');prop(pcount,'_icon','ptolemy.vergil.icon.ValueIcon');loc(pcount,930,45)
 for count in [20,40,80]:
  points='{' + ','.join('{'+f'{10*math.cos(2*math.pi*i/count):.9f}, {10*math.sin(2*math.pi*i/count):.9f}'+'}' for i in range(count)) + '}'
  prop(m,'path'+str(count),P,points)
 r=actor(m,'PathData','ptolemy.actor.TypedCompositeActor',100,205);port(r,'path','output')
 prop(r,'_vergilSize','ptolemy.actor.gui.SizeAttribute','[760,360]')
 f=actor(r,'EmbeddedPath','ptolemy.actor.lib.Const',280,150)
 prop(f,'value',P,'pathPointCount==20 ? path20 : (pathPointCount==80 ? path80 : path40)')
 wire(r,'path','EmbeddedPath.output','path')
 note(r,'ReadNotes','All coordinates are embedded in this XML. No input file is required.\npathPointCount selects 20, 40 or 80 equally spaced circle points.\nClosed polyline, radius 10 m; no duplicated closing point.',60,25)
 # A one-token pose delay starts and breaks the closed feedback loop.
 q=actor(m,'PoseDelay','ptolemy.domains.sdf.lib.SampleDelay',550,470)
 prop(q,'initialOutputs',P,'{{x=initialX,y=initialY,theta=initialTheta,index=0}}')
 # Explicit geometry stages keep individual expressions readable.
 g=actor(m,'Guidance','ptolemy.actor.TypedCompositeActor',330,205)
 for n in ['path','pose']:port(g,n,'input')
 port(g,'geometry','output');prop(g,'_vergilSize','ptolemy.actor.gui.SizeAttribute','[1000,480]')
 expr(g,'Segment','{x=q.x,y=q.y,theta=q.theta,index=q.index,ax=p(q.index%p.length())(0),ay=p(q.index%p.length())(1),bx=p((q.index+1)%p.length())(0),by=p((q.index+1)%p.length())(1)}',['p','q'],120,170)
 expr(g,'Advance','{x=s.x,y=s.y,theta=s.theta,index=s.index+((sqrt((s.x-s.bx)^2+(s.y-s.by)^2)<=Dmin || (s.x-s.ax)*(s.bx-s.ax)+(s.y-s.ay)*(s.by-s.ay)>=(s.bx-s.ax)^2+(s.by-s.ay)^2)?1:0)}',['s'],320,170)
 expr(g,'SelectPoints','{x=q.x,y=q.y,theta=q.theta,index=q.index,ax=p(q.index%p.length())(0),ay=p(q.index%p.length())(1),bx=p((q.index+1)%p.length())(0),by=p((q.index+1)%p.length())(1),n=p.length()}',['p','q'],510,170)
 expr(g,'Ahead','{x=s.x,y=s.y,theta=s.theta,index=s.index,ax=s.ax,ay=s.ay,bx=s.bx,by=s.by,n=s.n,offset=max(0.0,min(1.0,((s.x-s.ax)*(s.bx-s.ax)+(s.y-s.ay)*(s.by-s.ay))/((s.bx-s.ax)^2+(s.by-s.ay)^2)))+lookahead/sqrt((s.bx-s.ax)^2+(s.by-s.ay)^2)}',['s'],700,170)
 expr(g,'TargetPosition','{x=s.x,y=s.y,theta=s.theta,index=s.index,ax=s.ax,ay=s.ay,bx=s.bx,by=s.by,n=s.n,tx=(1.0-(s.offset-floor(s.offset)))*p((s.index+roundToInt(floor(s.offset)))%s.n)(0)+(s.offset-floor(s.offset))*p((s.index+roundToInt(floor(s.offset))+1)%s.n)(0),ty=(1.0-(s.offset-floor(s.offset)))*p((s.index+roundToInt(floor(s.offset)))%s.n)(1)+(s.offset-floor(s.offset))*p((s.index+roundToInt(floor(s.offset))+1)%s.n)(1)}',['s','p'],700,300)
 expr(g,'Error','{x=s.x,y=s.y,theta=s.theta,index=s.index,tx=s.tx,ty=s.ty,n=s.n,refx=s.ax,refy=s.ay,e=((s.bx-s.ax)*(s.y-s.ay)-(s.by-s.ay)*(s.x-s.ax))/sqrt((s.bx-s.ax)^2+(s.by-s.ay)^2),heading=atan2(s.by-s.ay,s.bx-s.ax),alpha=atan2(s.ty-s.y,s.tx-s.x)-s.theta,dist=sqrt((s.tx-s.x)^2+(s.ty-s.y)^2)}',['s'],470,300)
 wire(g,'p','path','Segment.p','SelectPoints.p','TargetPosition.p',xy=(70,90));wire(g,'q','pose','Segment.q');wire(g,'s','Segment.output','Advance.s');wire(g,'next','Advance.output','SelectPoints.q');wire(g,'pts','SelectPoints.output','Ahead.s');wire(g,'ahead','Ahead.output','TargetPosition.s');wire(g,'target','TargetPosition.output','Error.s');wire(g,'out','Error.output','geometry')
 note(g,'Algorithm','Advance segment when close to its endpoint or after passing its projection.\nSigned cross-track error comes from the current segment.\nTarget is interpolated lookahead metres along the uniform polyline.',80,390)
 if not improved:
  expr(m,'GuidanceError','g.e+(headingCompensation ? lookahead*sin(g.theta-g.heading) : 0.0)',['g'],530,205)
  c=actor(m,'TurnFSM','ptolemy.domains.modal.kernel.FSMActor',730,205)
  port(c,'error','input');port(c,'omega','output');port(c,'velocity','output')
  prop(c,'_vergilSize','ptolemy.actor.gui.SizeAttribute','[960,620]');prop(c,'w0',P,'min(turnAngle/stepSize,omegaMax)')
  for n,x,y in [('straight',450,130),('left',200,330),('right',700,330),('stop',450,510)]:
   a=actor(c,n,'ptolemy.domains.modal.kernel.State',x,y);prop(a,'isInitialState',P,str(n=='stop').lower())
  def transition(src,dst,guard,n):
   a=E.SubElement(c,'relation',{'name':src+'_'+n,'class':'ptolemy.domains.modal.kernel.Transition'})
   omega={'straight':'0.0','left':'w0','right':'-w0','stop':'0.0'}[dst]
   velocity='0.0' if dst=='stop' else 'speed'
   prop(a,'guardExpression',S,guard);prop(a,'outputActions','ptolemy.domains.modal.kernel.OutputActionsAttribute','omega='+omega+';velocity='+velocity);prop(a,'reset',P,'false')
   prop(a,'exitAngle',P,'2.3' if src==dst else '0.55')
   E.SubElement(c,'link',port=src+'.outgoingPort',relation=src+'_'+n);E.SubElement(c,'link',port=dst+'.incomingPort',relation=src+'_'+n)
  transition('stop','straight','!stopRequest && startEnabled','start')
  transition('stop','stop','stopRequest || !startEnabled','wait')
  for src in ['straight','left','right']:
   transition(src,'stop','stopRequest','stop')
   transition(src,'left','!stopRequest && error < -epsilon2','left')
   transition(src,'right','!stopRequest && error > epsilon2','right')
   transition(src,'straight','!stopRequest && abs(error) < epsilon1','straight')
   transition(src,src,'!stopRequest && abs(error)>=epsilon1 && abs(error)<=epsilon2','hold')
  note(c,'Rules','Example 4.8 with optional heading anticipation; both thresholds in metres.\ncontrol error = lateral error + L sin(heading error). Disable headingCompensation for the original rule.\nKeep the current mode between bands. Stop has priority; start leaves stop.',55,20)
  wire(m,'error','GuidanceError.output','TurnFSM.error');control='TurnFSM.omega';velocity='TurnFSM.velocity'
 else:
  expr(m,'PurePursuit','(!stopRequest && startEnabled) ? max(-omegaMax,min(omegaMax,2.0*speed*sin(g.alpha)/max(g.dist,0.001))) : 0.0',['g'],680,205)
  velocity_actor=actor(m,'Velocity','ptolemy.actor.lib.Const',670,290);prop(velocity_actor,'value',P,'(!stopRequest && startEnabled)?speed:0.0')
  control='PurePursuit.output';velocity='Velocity.output'
 motion=expr(m,'Kinematics','{x=g.x+v*stepSize*cos(g.theta),y=g.y+v*stepSize*sin(g.theta),theta=atan2(sin(g.theta+w*stepSize),cos(g.theta+w*stepSize)),index=g.index}',['g','w','v'],930,205)
 # A record drives both the CSVWriter and the batch evidence recorder.
 out=expr(m,'OutputRecord','{time=k*stepSize,x=g.x,y=g.y,theta=g.theta,segment=g.index,x_ref=g.refx,y_ref=g.refy,x_target=g.tx,y_target=g.ty,error=g.e,target_distance=g.dist,omega=w,velocity=v,lap=1.0*g.index/g.n}',['g','k','w','v'],890,365)
 ramp=actor(m,'Sample','ptolemy.actor.lib.Ramp',680,365);prop(ramp,'init',P,'0');prop(ramp,'step',P,'1')
 f=actor(m,'CSVWriter','ptolemy.actor.lib.io.CSVWriter',1070,365);prop(f,'fileName','ptolemy.actor.parameters.FilePortParameter','$outputFile');prop(f,'confirmOverwrite',P,'false')
 rec=actor(m,'Recorder','ptolemy.actor.lib.Recorder',1070,470)
 diag=actor(m,'Plots','ptolemy.actor.TypedCompositeActor',460,365);port(diag,'g','input')
 prop(diag,'_vergilSize','ptolemy.actor.gui.SizeAttribute','[720,440]')
 plot(diag,'Trajectory','XYPlotter',520,170,'Reference and AGV trajectory','x (m)','y (m)')
 plot(diag,'ErrorPlot','SequencePlotter',520,350,'Signed segment error','Time (s)','Error (m)')
 for n,s,ins,x,y in [('RefX','g.refx',['g'],200,90),('RefY','g.refy',['g'],200,170),('ActualX','g.x',['g'],200,250),('ActualY','g.y',['g'],200,330),('CrossTrack','g.e',['g'],360,350)]:expr(diag,n,s,ins,x,y)
 wire(diag,'geometry','g','RefX.g','RefY.g','ActualX.g','ActualY.g','CrossTrack.g',xy=(80,250))
 wire(diag,'refx','RefX.output','Trajectory.inputX');wire(diag,'actualx','ActualX.output','Trajectory.inputX')
 wire(diag,'refy','RefY.output','Trajectory.inputY');wire(diag,'actualy','ActualY.output','Trajectory.inputY')
 wire(diag,'error','CrossTrack.output','ErrorPlot.input')
 wire(m,'path','PathData.path','Guidance.path')
 wire(m,'pose','PoseDelay.output','Guidance.pose',xy=(330,470))
 gps=['Guidance.geometry','Kinematics.g','OutputRecord.g','Plots.g']+(['PurePursuit.g'] if improved else ['GuidanceError.g'])
 wire(m,'geometry',*gps,xy=(400,255));wire(m,'motion','Kinematics.output','PoseDelay.input',xy=(930,470))
 wire(m,'command',control,'Kinematics.w','OutputRecord.w',xy=(800,270));wire(m,'velocity',velocity,'Kinematics.v','OutputRecord.v',xy=(800,305))
 wire(m,'sample','Sample.output','OutputRecord.k');wire(m,'record','OutputRecord.output','CSVWriter.input','Recorder.input',xy=(1000,410))
 note(m,'ModelNotes',('Pure pursuit: omega = 2 v sin(alpha) / distance to target' if improved else 'Four-mode hysteresis with heading anticipation')+'\nEmbedded path; one pose token per SDF iteration.\nOpen PathData and Guidance to inspect details. CSV output is beside this XML.',50,620)
 save(m,name+'.xml')
(ROOT/'results/reference_paths').mkdir(parents=True,exist_ok=True)
for n in [20,40,80]:
 with (ROOT/'results/reference_paths'/f'path_{n}.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['x_ref','y_ref'])
  for i in range(n):w.writerow([f'{10*math.cos(2*math.pi*i/n):.9f}',f'{10*math.sin(2*math.pi*i/n):.9f}'])
for improved in [False,True]:build(improved)
print('Built AGV_FSM.xml and AGV_PurePursuit.xml')
