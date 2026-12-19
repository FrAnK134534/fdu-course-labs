"""Run Ptolemy MoML models; summarize actual Recorder data and verify physics.

Python standard library only. Requires a JDK >= 11 (tested with 21.0.2).
PTII can point to any full Ptolemy II 11.0.1 installation.
"""
import csv
import hashlib
import json
import os
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PTII = Path(os.environ.get('PTII', str(ROOT.parent/'software'/'ptII'))).resolve()
CLASSES = ROOT/'scripts'/'classes'
CP = os.pathsep.join([str(PTII/'vergil_l4j.jar'), str(CLASSES)])
BASE = dict(heatOnThreshold=18.0, heatOffThreshold=22.0, heatingRate=0.1,
            coolingRate=-0.05, initialTemp=15.0, duration=1000.0, stepSize=1.0,
            noiseStandardDeviation=0.0, randomSeed=20261017)
CASES = [
    ('baseline', '基准', {}),
    ('upper24', '仅上限提高至24', dict(heatOffThreshold=24.0)),
    ('lower16', '仅下限降低至16', dict(heatOnThreshold=16.0)),
    ('narrow', '窄滞回19-21', dict(heatOnThreshold=19.0, heatOffThreshold=21.0)),
    ('wide', '宽滞回16-24', dict(heatOnThreshold=16.0, heatOffThreshold=24.0)),
    ('fast_heat', '加热速率加倍', dict(heatingRate=0.2)),
    ('fast_cool', '冷却速率绝对值加倍', dict(coolingRate=-0.1)),
    ('both_fast', '两个速率均加倍', dict(heatingRate=0.2, coolingRate=-0.1)),
]


def execute(domain, case, overrides):
    params = dict(BASE, **overrides)
    model = ROOT/'models'/('Thermostat_SDF.xml' if domain=='SDF' else 'Thermostat_Continuous.xml')
    out = ROOT/'results'/f'{domain}_{case}.csv'
    cmd = ['java', '-Djava.awt.headless=true', f'-Dptolemy.ptII.dir={PTII}',
           f'-Dvertx.cacheDirBase={ROOT.parent / "tmp" / "vertx"}', '-cp', CP,
           'RunThermostat', str(model), str(out)]
    cmd += [f'{k}={v}' for k,v in params.items()]
    p = subprocess.run(cmd, text=True, capture_output=True, timeout=60)
    (ROOT/'verification'/f'{domain}_{case}.log').write_text(p.stdout+p.stderr)
    if p.returncode:
        raise RuntimeError(f'{domain} {case}:\n'+p.stdout+p.stderr)
    with out.open() as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ('time','temperature','heat'):
            r[k]=float(r[k])
    return params, rows


def summary(domain, case, title, p, rows):
    events=[]
    for prev,r in zip(rows, rows[1:]):
        if r['mode'] != prev['mode']:
            events.append(r)
    # The steady interval starts at the first cooling->heating transition.
    on=[r['time'] for r in events if r['mode']=='heating']
    off=[r['time'] for r in events if r['mode']=='cooling']
    cycles=[b-a for a,b in zip(on,on[1:])]
    complete = [r for r in rows if on and on[0] <= r['time'] <= on[-1]]
    # Last row at any physical time determines the subsequent flow (right limit).
    unique={r['time']:r for r in rows}
    seq=list(unique.values())
    begin,end=(on[0],on[-1]) if len(on)>1 else (0,0)
    heat_time=sum(max(0,min(b['time'],end)-max(a['time'],begin))
                  for a,b in zip(seq,seq[1:]) if a['mode']=='heating')
    duty=heat_time/(end-begin) if end>begin else None
    # Do not count the terminal sample as a full interval.
    horizon_switches=sum(e['time']<p['duration'] for e in events)
    w=p['heatOffThreshold']-p['heatOnThreshold']
    expected=w*(1/p['heatingRate']+1/abs(p['coolingRate']))
    return dict(domain=domain,case=case,title=title,**p,
        samples=len(rows),switches=horizon_switches,firstOff=off[0],firstOn=on[0],
        completeCycles=len(cycles),period=statistics.mean(cycles),theoryPeriod=expected,
        duty=duty,theoryDuty=abs(p['coolingRate'])/(p['heatingRate']+abs(p['coolingRate'])),
        steadyMin=min(r['temperature'] for r in complete),
        steadyMax=max(r['temperature'] for r in complete),
        firstTimes=','.join(f"{e['time']:.6f}:{e['mode']}" for e in events[:6]))


def main():
    for p in ['results','verification']:
        (ROOT/p).mkdir(exist_ok=True)
    CLASSES.mkdir(exist_ok=True)
    subprocess.run(['javac','-cp',str(PTII/'vergil_l4j.jar'),'-d',str(CLASSES),str(ROOT/'scripts'/'RunThermostat.java')],check=True)
    records=[]; datasets={}
    for domain in ['SDF','CT']:
        for case,title,changes in CASES:
            p,rows=execute(domain,case,changes)
            s=summary(domain,case,title,p,rows)
            records.append(s); datasets[domain,case]=rows
            print(f"{domain:3} {case:10} period={s['period']:.8f}, duty={s['duty']:.6f}, range=[{s['steadyMin']:.7f}, {s['steadyMax']:.7f}]")
    for case,title,changes in [
        ('noise','高斯过程扰动SD=0.2',dict(noiseStandardDeviation=0.2)),
        ('step01','采样步长0.1',dict(stepSize=0.1)),
        ('step001','采样步长0.01',dict(stepSize=0.01))]:
        p,rows=execute('SDF',case,changes)
        records.append(summary('SDF',case,title,p,rows));datasets['SDF',case]=rows
    # Independently assert committed SDF data obey the recurrence (no re-simulation).
    checks=[]
    for (domain,case),rows in datasets.items():
        s=next(x for x in records if x['domain']==domain and x['case']==case)
        assert all(a['time']<=b['time'] for a,b in zip(rows,rows[1:]))
        assert abs(rows[-1]['time']-1000)<1e-6
        if domain=='CT':
            err=abs(s['period']-s['theoryPeriod'])
            assert err<1e-4, (case,err)
            assert abs(s['duty']-s['theoryDuty'])<1e-6
            assert abs(s['firstOff']-(s['heatOffThreshold']-s['initialTemp'])/s['heatingRate'])<1e-4
            checks.append(dict(check='CT analytic cycle and duty',case=case,error=err,passed=True))
        elif case!='noise':
            err=max(abs(b['temperature']-a['temperature']-a['heat']*s['stepSize']) for a,b in zip(rows,rows[1:]))
            assert err<1e-9, err
            for a,b in zip(rows,rows[1:]):
                expected_mode=('cooling' if b['temperature']>=s['heatOffThreshold'] else 'heating') if a['mode']=='heating' else ('heating' if b['temperature']<=s['heatOnThreshold'] else 'cooling')
                # CSV rounds to 12 decimals, so only test away from an equality affected by binary arithmetic.
                if min(abs(b['temperature']-s['heatOffThreshold']),abs(b['temperature']-s['heatOnThreshold']))>1e-10:
                    assert b['mode']==expected_mode
            assert s['steadyMax']<s['heatOffThreshold']+s['heatingRate']*s['stepSize']+1e-8
            assert s['steadyMin']>s['heatOnThreshold']-abs(s['coolingRate'])*s['stepSize']-1e-8
            checks.append(dict(check='SDF recurrence, hysteresis, overshoot bound',case=case,error=err,passed=True))
    # Fixed-seed process noise must repeat exactly.
    before=hashlib.sha256((ROOT/'results/SDF_noise.csv').read_bytes()).hexdigest()
    execute('SDF','noise',dict(noiseStandardDeviation=0.2))
    assert hashlib.sha256((ROOT/'results/SDF_noise.csv').read_bytes()).hexdigest()==before
    checks.append(dict(check='Fixed seed reproducibility',passed=True))
    for key,change in [('inverted_thresholds',dict(heatOnThreshold=23.0)),('bad_heat',dict(heatingRate=0.0)),('bad_cool',dict(coolingRate=0.05))]:
        try:
            execute('SDF',key,change)
        except RuntimeError:
            checks.append(dict(check='Reject invalid parameters',case=key,passed=True))
        else:
            raise AssertionError('Invalid parameters were accepted')
    (ROOT/'results'/'summary.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
    with (ROOT/'results'/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
    hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in (ROOT/'models').glob('*.xml')}
    (ROOT/'verification'/'validation.json').write_text(json.dumps(dict(engine='Ptolemy II 11.0.1',java=subprocess.check_output(['java','-version'],stderr=subprocess.STDOUT,text=True).strip(),cases=len(records),checks=checks,modelSHA256=hashes),ensure_ascii=False,indent=2))
    print(f'PASS: {len(records)} experiments, {len(checks)} validation checks')


if __name__=='__main__':
    main()
