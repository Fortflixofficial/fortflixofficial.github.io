#!/usr/bin/env python3
"""Sync redeem codes into the site's codes.json.
Source: newest /workspace/fortnite-v19*-checkpoints/CODES_SCHEDULE.json (dated codes), else newest CODES.txt (undated, always active).
Only uses a checkpoints version that is already released on GitHub (use --force to skip that check).
Usage: python3 tools/sync_codes.py [--push] [--force] [--file PATH]
Schedule format accepted: [ {code, reward, live|live_date|date, reclaim_end|reclaimEnd|until|expires} ] or {"codes":[...]}. Dates are New York dates (YYYY-MM-DD or ISO)."""
import glob, json, os, re, sys, subprocess, datetime, urllib.request
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path.insert(0,HERE)
from codes_common import enc, group
args=sys.argv[1:]
def vnum(p):
    m=re.search(r'v(\d)(\d+)-checkpoints',p); return (int(m.group(1)),int(m.group(2))) if m else (0,0)
def released():
    try:
        r=json.load(urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/Fortflixofficial/fortflix-io-downloads/releases/latest',headers={'User-Agent':'ff'}),timeout=20))
        a,b=r['tag_name'].lstrip('v').split('.')[:2]; return (int(a),int(b))
    except Exception: return (99,999)
lim=(99,999) if '--force' in args else released()
f=None
if '--file' in args: f=args[args.index('--file')+1]
else:
    cands=[p for p in glob.glob('/workspace/fortnite-v19*-checkpoints/CODES_SCHEDULE.json')+glob.glob('/workspace/fortnite-v19*-checkpoints/CODES.txt') if vnum(p)<=lim]
    cands.sort(key=lambda p:(vnum(p),p.endswith('.json')))
    f=cands[-1] if cands else None
if not f: sys.exit('no CODES file found')
def d10(v):
    if not v: return None
    v=str(v)
    if re.match(r'\d{4}-\d\d-\d\d$',v): return v
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.fromisoformat(v.replace('Z','+00:00')).astimezone(ZoneInfo('America/New_York')).date().isoformat()
    except Exception: return v[:10]
out=[]
if f.endswith('.json'):
    j=json.load(open(f)); items=j.get('codes',j) if isinstance(j,dict) else j
    for it in items:
        code=it.get('code') or it.get('c'); r=it.get('reward') or it.get('r') or ''
        live=d10(it.get('live') or it.get('live_date') or it.get('liveDate') or it.get('date'))
        until=d10(it.get('reclaim_end') or it.get('reclaimEnd') or it.get('until') or it.get('expires'))
        if live and not until: until=(datetime.date.fromisoformat(live)+datetime.timedelta(days=1)).isoformat()
        if not code: continue
        e={'g':group(r),'r':r,'live':live,'until':until}
        if live: e['x']=enc(code,live)
        else: e['code']=code
        out.append(e)
else:
    for ln in open(f):
        m=re.match(r'\s*\d+\.\s+(\S+)\s+->\s+(.+?)\s*$',ln)
        if m: out.append({'g':group(m.group(2)),'r':m.group(2),'live':None,'until':None,'code':m.group(1)})
out.sort(key=lambda e:(e['live'] or '',))
src=os.path.basename(os.path.dirname(f)).replace('fortnite-','').replace('-checkpoints','')
new={'source':src+'/'+os.path.basename(f),'count':len(out),'codes':out}
p=os.path.join(ROOT,'codes.json'); old=json.load(open(p)) if os.path.exists(p) else {}
if {k:v for k,v in old.items() if k!='updated'}==new: print('codes.json unchanged',len(out)); sys.exit(0)
new['updated']=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
json.dump(new,open(p,'w'),indent=0,ensure_ascii=False); print('codes.json <-',f,len(out),'codes')
if '--push' in args:
    g=lambda *a: subprocess.run(['git','-C',ROOT,*a],check=True)
    g('add','codes.json'); g('commit','-m','Sync codes from '+new['source']); g('pull','--rebase','-q'); g('push','-q')
