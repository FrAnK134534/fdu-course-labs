"""Execute the actual MoML models, then measure distance to the CSV polyline."""
from pathlib import Path
import os, subprocess, csv, math, json, hashlib, statistics
ROOT=Path(__file__).resolve().parents[1]
PT=Path(os.environ.get('PTII',ROOT.parent/'software/ptII')).resolve()
CP=os.pathsep.join([str(PT/'vergil_l4j.jar'),str(ROOT/'scripts/classes')])
BASE=dict(stepSize=.2,speed=.2,turnAngle=.04,epsilon1=.02,epsilon2=.08,Dmin=.2,lookahead=.8,omegaMax=1.5,duration=400.0,initialX=10.6,initialY=0.0,initialTheta=math.pi/2)
CASES=[('FSM_original','FSM',{'headingCompensation':'false'}),('FSM_baseline','FSM',{}),('FSM_dt01','FSM',{'stepSize':.1}),('FSM_dt05','FSM',{'stepSize':.5}),('FSM_dt1','FSM',{'stepSize':1.0}),('FSM_speed06','FSM',{'speed':.6}),('FSM_speed10','FSM',{'speed':1.0}),('FSM_turn001','FSM',{'turnAngle':.01}),('FSM_turn008','FSM',{'turnAngle':.08}),('FSM_turn020','FSM',{'turnAngle':.2}),('FSM_epsilon1_005','FSM',{'epsilon1':.05}),('FSM_epsilon2_01','FSM',{'epsilon2':.1}),('FSM_Dmin005','FSM',{'Dmin':.05}),('FSM_Dmin05','FSM',{'Dmin':.5}),('FSM_points20','FSM',{'pathPointCount':20}),('FSM_points80','FSM',{'pathPointCount':80}),('PP_baseline','PurePursuit',{}),('PP_lookahead2','PurePursuit',{'lookahead':2.0}),('PP_lookahead4','PurePursuit',{'lookahead':4.0}),('PP_speed06','PurePursuit',{'speed':.6}),('PP_speed10','PurePursuit',{'speed':1.0})]
def load(path):
 with open(path,newline='') as f:return [{k:float(v) for k,v in row.items()} for row in csv.DictReader(f)]
def distance(x,y,p):
 best=math.inf
 for a,b in zip(p,p[1:]+p[:1]):
  dx=b['x_ref']-a['x_ref'];dy=b['y_ref']-a['y_ref']
  u=max(0,min(1,((x-a['x_ref'])*dx+(y-a['y_ref'])*dy)/(dx*dx+dy*dy)))
  best=min(best,math.hypot(x-a['x_ref']-u*dx,y-a['y_ref']-u*dy))
 return best

def measure(case,kind,settings):
 data=load(ROOT/'results'/f'{case}.csv');p=load(ROOT/'results/reference_paths'/f"path_{settings.get('pathPointCount',40)}.csv")
 for row in data:row['path_distance']=distance(row['x'],row['y'],p)
 # Same traveled-distance warmup (10 m) and analysis window (up to 75 m).
 stable=[r for r in data if 10.0<=r['time']*settings['speed']<=75.0+1e-8]
 ds=[r['path_distance'] for r in stable];sorted_ds=sorted(ds)
 omega=[r['omega'] for r in stable]
 assert len(data)==round(settings['duration']/settings['stepSize'])+1,(case,len(data))
 assert all(math.isfinite(v) for r in data for v in r.values())
 assert max(abs(r['omega']) for r in data)<=settings['omegaMax']+1e-8
 assert abs(data[1]['x']-(data[0]['x']+data[0]['velocity']*settings['stepSize']*math.cos(data[0]['theta'])))<1e-8
 assert abs(data[1]['y']-(data[0]['y']+data[0]['velocity']*settings['stepSize']*math.sin(data[0]['theta'])))<1e-8
 assert all(b['segment']-a['segment'] in [0,1] for a,b in zip(data,data[1:])),case
 out=dict(case=case,controller=kind,**settings,samples=len(data),rmse=math.sqrt(statistics.mean(d*d for d in ds)),mean=statistics.mean(ds),p95=sorted_ds[math.ceil(.95*len(ds))-1],maximum=max(ds),whole_max=max(r['path_distance'] for r in data),laps=data[-1]['lap'],omega_rms=math.sqrt(statistics.mean(w*w for w in omega)),command_changes=sum(abs(b-a)>1e-9 for a,b in zip(omega,omega[1:]))/(stable[-1]['time']-stable[0]['time']))
 # Preserve native CSVWriter output; derived per-point metric goes in a separate file.
 with (ROOT/'results'/f'{case}_analysis.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
 return out

def main():
 (ROOT/'scripts/classes').mkdir(exist_ok=True)
 subprocess.run(['javac','--release','8','-Xlint:-options','-cp',str(PT/'vergil_l4j.jar'),'-d',str(ROOT/'scripts/classes'),str(ROOT/'scripts/RunAGV.java')],check=True)
 summaries=[]
 for case,kind,changes in CASES:
  settings=BASE|changes
  # All vehicles travel the same commanded distance, independent of speed.
  settings['duration']=400.0*BASE['speed']/settings['speed']
  settings['duration']=round(settings['duration']/settings['stepSize'])*settings['stepSize']
  dest=ROOT/'results'/f'{case}.csv'
  cmd=['java','-Djava.awt.headless=true',f'-Dptolemy.ptII.dir={PT}','-cp',CP,'RunAGV',str(ROOT/'models'/f'AGV_{kind}.xml'),f'outputFile={dest.as_uri()}']+[f'{k}={v}' for k,v in settings.items()]
  result=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
  (ROOT/'verification'/f'{case}.log').write_text(result.stdout)
  if result.returncode:raise RuntimeError(result.stdout)
  row=measure(case,kind,settings);summaries.append(row)
  print(case,'RMSE=',round(row['rmse'],5),'P95=',round(row['p95'],5),'laps=',row['laps'],flush=True)
 with (ROOT/'results/summary.csv').open('w',newline='') as f:
  fields=list(dict.fromkeys(k for s in summaries for k in s))
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(summaries)
 (ROOT/'results/summary.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2))
 audit={'engine':'Ptolemy II 11.0.1 Manager.execute()', 'cases':len(summaries),'checks':['sample counts','finite CSV values','omega bounds','first Euler x/y update','monotone segment progress'],'minimum_laps':min(s['laps'] for s in summaries),'model_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'models').glob('*.xml')}}
 (ROOT/'verification/validation.json').write_text(json.dumps(audit,indent=2))
if __name__=='__main__':main()
