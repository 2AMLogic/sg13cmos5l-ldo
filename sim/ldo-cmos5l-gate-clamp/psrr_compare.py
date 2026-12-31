#!/usr/bin/env python3
"""Regulator-only PSRR of the core before and after the gate clamp (issue #31).

    psrr_compare.py stage <work>      # 540 decks of the PVT sweep's PSRR bench
    (cd <work> && klt sim request.json --backend batch --wait-for-capacity 600 \\
        -o <work>/out --format json > report.json)
    psrr_compare.py compare <work>    # worst 1 kHz and 100 kHz rejection per load

45 MOS/resistor/temperature corners x 3 VIN x 2 ESR x 3 loads x 3 capacitors.
"""
import json
import shutil
import sys
from pathlib import Path

REPO=Path(__file__).resolve().parents[2]
SIM=REPO/'sim'
sys.path.insert(0,str(SIM)); sys.path.insert(0,str(SIM/'ldo-cmos5l-pvt-sweep'))
import run  # noqa: E402
from harness import pdk as P  # noqa: E402


def stage():
    work=Path(sys.argv[2]).resolve(); work.mkdir(parents=True,exist_ok=True); pdk=P.find_pdk(SIM)
    for sub,files in (('models',pdk.model_closure()),('osdi',pdk.osdi)):
        (work/sub).mkdir(exist_ok=True)
        for f in files: shutil.copyfile(f,work/sub/f.name)
    nets={'new':run.NETLIST,'old':SIM/'ldo-cmos5l-gate-clamp/pre_clamp_core.spice'}
    for k,p in nets.items(): shutil.copyfile(p,work/f'{k}.spice')
    inputs=[{'path':f'osdi/{p.name}','name':f'osdi/{p.name}'} for p in pdk.osdi]
    decks=[]
    for core in nets:
        for m in run.MOS:
            for r in run.RES:
                for t in run.TEMPS:
                    for v in run.VINS:
                        for e in run.ESRS:
                            uid=f'{core}-{m}-{r}-{t}c-{int(round(v*100))}-e{int(e*1000)}'
                            text,out=run.render('psrr',f'{core}.spice',work/f'{core}.spice',pdk,mos=m,res=r,temp=t,vin=v,vref=1.2,esr=e)
                            (work/f'{uid}.spice').write_text(text)
                            decks.append({'id':uid,'deck':f'{uid}.spice','inputs':inputs,'outputs':out,'timeout_s':600})
    (work/'request.json').write_text(json.dumps({'engine':'ngspice','models':{'pdk':'ihp-sg13g2'},'batch':{'job_timeout_s':2400},'options':{'max_workers':8},'decks':decks}))


def compare():
    W=Path(sys.argv[2]).resolve(); d=json.load(open(W/'report.json'))
    def read(uid,f):
        rows=[l.split() for l in (W/'out'/uid/f).read_text().splitlines()]
        out=[]
        for r in rows:
            try: out.append((float(r[0]),float(r[1])))
            except (ValueError,IndexError): pass
        return out
    def at(t,f): return min(t,key=lambda x:abs(x[0]-f))[1]
    res={}
    ok=[u['id'] for u in d['units'] if u.get('exit_code')==0]
    print(len(ok),len(d['units']))
    for uid in ok:
        core=uid.split('-')[0]
        for n,load in enumerate(['0mA','1mA','50mA']):
            for m,c in enumerate(['0.33u','1u','4.7u']):
                t=read(uid,f'psrr_l{n}_c{m}.dat')
                res[(core,uid[4:],load,c)]=(at(t,1e3),at(t,1e5))
    for load in ['0mA','1mA','50mA']:
        for i,(f,lim) in enumerate([('1kHz',50),('100kHz',20)]):
            keys=[k[1:] for k in res if k[0]=='new' and k[2]==load]
            new=[res[('new',)+k][i] for k in keys]; old=[res[('old',)+k][i] for k in keys]
            dd=[a-b for a,b in zip(new,old)]
            print(f"| {load} | {f} | {min(old):.2f} | {min(new):.2f} | {sum(x<=lim for x in old)} | {sum(x<=lim for x in new)} | {min(dd):+.2f} .. {max(dd):+.2f} | {len(keys)}")


{'stage':stage,'compare':compare}[sys.argv[1]]()
