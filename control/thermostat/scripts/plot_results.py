"""Publication-style figures drawn only from Ptolemy Recorder CSV outputs."""
from pathlib import Path
import csv
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,
    'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold',
    'axes.labelcolor':'#233247','text.color':'#233247','axes.edgecolor':'#a8b3c0',
    'grid.color':'#e3e9ee','grid.linewidth':0.7,'savefig.facecolor':'white'})
C=['#137c8b','#e88736','#5a61a5','#be4b69']


def data(name):
    with (ROOT/'results'/f'{name}.csv').open() as f:
        rows=list(csv.DictReader(f))
    return {k:np.array([float(r[k]) for r in rows]) for k in ['time','temperature','heat']}


def draw(ax,name,label,color,field='temperature',limit=500,**kw):
    d=data(name);mask=d['time']<=limit
    if field=='heat':
        ax.step(d['time'][mask],d[field][mask],where='post',label=label,color=color,lw=1.5,**kw)
    else:
        ax.plot(d['time'][mask],d[field][mask],label=label,color=color,lw=1.5,**kw)
    ax.grid(True,alpha=0.8)
    ax.set_xlim(0,limit)


def save(fig,name):
    fig.savefig(ROOT/'figures'/f'{name}.png',dpi=220,bbox_inches='tight')
    plt.close(fig)


fig,axs=plt.subplots(2,1,figsize=(8.4,5.3),sharex=True,gridspec_kw={'height_ratios':[2,1]},layout='constrained')
for a,field in zip(axs,['temperature','heat']):
    draw(a,'CT_baseline','Continuous',C[0],field)
    draw(a,'SDF_baseline','SDF, step = 1',C[1],field,ls='--')
axs[0].axhline(18,color='#798593',ls=':',lw=1)
axs[0].axhline(22,color='#798593',ls=':',lw=1)
axs[0].set(ylabel='Temperature (°C)',title='Baseline: hysteresis holds temperature near 18-22°C')
axs[0].legend(loc='lower right',ncol=2)
axs[1].set(ylabel='Net rate',xlabel='Model time')
axs[1].set_yticks([-.05,0,.1])
save(fig,'01_baseline')

fig,axs=plt.subplots(2,2,figsize=(8.4,5.8),sharex=True,sharey=True,layout='constrained')
for a,(case,title,lo,hi) in zip(axs.flat,[('upper24','Upper threshold: 22 → 24',18,24),('lower16','Lower threshold: 18 → 16',16,22),('narrow','Narrow band: 19-21',19,21),('wide','Wide band: 16-24',16,24)]):
    draw(a,'CT_baseline','Baseline',C[0])
    draw(a,'CT_'+case,'Changed',C[1])
    for y in [lo,hi]:a.axhline(y,color='#87919d',lw=.7,ls=':')
    a.set_title(title,fontsize=10)
axs[0,0].legend(ncol=2,loc='lower right',fontsize=8)
for a in axs[-1,:]:a.set_xlabel('Model time')
for a in axs[:,0]:a.set_ylabel('Temperature (°C)')
save(fig,'02_thresholds')

fig,axs=plt.subplots(3,1,figsize=(8.4,6.7),sharex=True,layout='constrained')
for a,(case,title) in zip(axs,[('fast_heat','Heating rate: 0.1 → 0.2; cycle = 100; duty = 20%'),('fast_cool','Cooling rate: -0.05 → -0.1; cycle = 80; duty = 50%'),('both_fast','Both rates doubled; cycle = 60; duty = 33.3%')]):
    draw(a,'CT_baseline','Baseline',C[0])
    draw(a,'CT_'+case,'Changed',C[1])
    a.set(ylabel='Temp. (°C)',title=title)
axs[0].legend(ncol=2,loc='lower right',fontsize=8)
axs[-1].set_xlabel('Model time')
save(fig,'03_rates')

summ=json.loads((ROOT/'results/summary.json').read_text())
ct=[s for s in summ if s['domain']=='CT']
labels=['Baseline','Upper 24','Lower 16','Band 19-21','Band 16-24','Fast heat','Fast cool','Both fast']
fig,axs=plt.subplots(1,2,figsize=(8.4,4.2),layout='constrained')
y=np.arange(len(ct))
for a,key,title,mult in [(axs[0],'period','Cycle length',1),(axs[1],'duty','Heater duty (%)',100)]:
    values=[s[key]*mult for s in ct]
    bars=a.barh(y,values,color=[C[0] if i==0 else '#92bbc2' for i in range(len(ct))],height=.65)
    a.set_yticks(y,labels if a is axs[0] else ['']*len(ct))
    a.invert_yaxis();a.set_title(title);a.grid(axis='x');a.set_axisbelow(True)
    a.set_xlim(0,max(values)*1.2)
    a.bar_label(bars,labels=[f'{v:.1f}' for v in values],padding=4,fontsize=9)
save(fig,'04_metrics')

fig,axs=plt.subplots(2,1,figsize=(8.4,5.1),sharex=True,gridspec_kw={'height_ratios':[2,1]},layout='constrained')
for a,field in zip(axs,['temperature','heat']):
    draw(a,'SDF_baseline','No disturbance',C[0],field)
    draw(a,'SDF_noise','Process noise SD = 0.2',C[2],field)
axs[0].set(ylabel='Temperature (°C)',title='Process disturbance: threshold crossings and extrema vary')
axs[0].legend(ncol=2,fontsize=9,loc='lower right')
axs[1].set(ylabel='Net rate',xlabel='Model time')
save(fig,'05_noise')

fig,axs=plt.subplots(1,2,figsize=(8.4,3.6),layout='constrained')
for name,label,color in [('SDF_baseline','SDF step 1',C[1]),('SDF_step01','SDF step 0.1',C[2]),('SDF_step001','SDF step 0.01',C[0]),('CT_baseline','Continuous','#37414f')]:
    d=data(name);mask=(d['time']>=147)&(d['time']<=154)
    axs[0].plot(d['time'][mask],d['temperature'][mask],label=label,color=color,lw=1.4)
axs[0].axhline(18,color='#929292',ls=':',lw=.8)
axs[0].set(title='First lower-threshold crossing',xlabel='Model time',ylabel='Temperature (°C)')
axs[0].legend(fontsize=7)
axs[0].grid()
step=[1,.1,.01];period=[next(s['period'] for s in summ if s['case']==k and s['domain']=='SDF') for k in ['baseline','step01','step001']]
axs[1].loglog(step,[x-120 for x in period],'o-',color=C[0],label='Measured cycle error')
axs[1].loglog(step,[3*x for x in step],ls='--',color='#aab2bc',label='3 × step (reference)')
axs[1].set(title='Convergence toward cycle = 120',xlabel='SDF step size',ylabel='Absolute cycle error')
axs[1].legend(fontsize=8);axs[1].grid(which='both')
save(fig,'06_convergence')
print('Created 6 figures from actual Ptolemy output.')
