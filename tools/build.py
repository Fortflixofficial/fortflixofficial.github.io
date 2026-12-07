import os, json, shutil, html, re, sys, base64, datetime, urllib.request
from zoneinfo import ZoneInfo
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # repo root = published site
DATA=ROOT+'/data'; BASE='https://fortflixofficial.github.io'
REPO='Fortflixofficial/fortflix-io-downloads'
REL='https://github.com/'+REPO+'/releases'
NY=ZoneInfo('America/New_York')
TODAY=datetime.date.fromisoformat(os.environ['FF_TODAY']) if os.environ.get('FF_TODAY') else datetime.datetime.now(NY).date()
def jload(p,d=None):
    try: return json.load(open(p))
    except Exception: return d
SITE=jload(DATA+'/site-data.json',{})
# ---- releases (public API; GITHUB_TOKEN optional for rate limits)
def fetch_releases():
    try:
        rq=urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases?per_page=30',headers={'Accept':'application/vnd.github+json','User-Agent':'fortflix-site'})
        tok=os.environ.get('GITHUB_TOKEN')
        if tok: rq.add_header('Authorization','Bearer '+tok)
        r=json.load(urllib.request.urlopen(rq,timeout=30))
        r=[{'tag':x['tag_name'],'name':x.get('name') or x['tag_name'],'date':x.get('published_at') or '','body':x.get('body') or '',
            'assets':{a['name']:a['browser_download_url'] for a in x.get('assets',[])}} for x in r if not x.get('draft') and not x.get('prerelease')]
        if r: json.dump(r,open(DATA+'/releases-cache.json','w'),indent=1); return r
    except Exception as e: print('release fetch failed, using cache:',e,file=sys.stderr)
    return jload(DATA+'/releases-cache.json',[])
RELEASES=fetch_releases()
def nydate(iso):
    try: return datetime.datetime.fromisoformat(iso.replace('Z','+00:00')).astimezone(NY).date().isoformat()
    except Exception: return iso[:10]
LATEST=RELEASES[0] if RELEASES else {'tag':'v19.56','assets':{},'date':'2026-12-07'}
VER=LATEST['tag']
def asset(rx,fallback):
    for n,u in LATEST.get('assets',{}).items():
        if re.search(rx,n,re.I): return u
    return fallback
DLB=REL+'/latest/download/'
APK=asset(r'\.apk$',DLB+f'FortFlix-io-{VER}.apk'); WIN=asset(r'windows.*\.zip$',DLB+f'FortFlix-io-Windows-{VER}.zip'); IOS=asset(r'ios.*\.zip$',DLB+f'FortFlix-io-iOS-Web-{VER}.zip')
BAN=re.compile(r'\b(dev(eloper)?|co-?owner|stashx|roblox|password|anti-?cheat|ban(ned|s)?|admin|tuxxy|cheat)\b',re.I)
def clean_notes(body):
    body=re.split(r'\n\s*(how to install|downloads?:)',body,flags=re.I)[0]
    out=[]
    for ln in body.splitlines():
        t=ln.strip().lstrip('-*• ').strip()
        if not t or t.lower().startswith(('season:','fortflix.io v')) or BAN.search(t): continue
        out.append(t)
    return out
# ---- season: calendar from site-data, overridable by a "season:" line in a release body
def cur_season():
    cal=sorted(SITE.get('seasons',[]),key=lambda x:x['start'])
    cur=None
    for x in cal:
        if x['start']<=TODAY.isoformat(): cur=dict(x)
    cur=cur or (dict(cal[0]) if cal else {'n':1,'name':'Season 1','sub':'','start':'2026-01-01','pal':['#110e30','#5aa8ff','#b65cff','#ffc93c']})
    for r in RELEASES:
        m=re.search(r'^\s*season:\s*(.+)$',r['body'],re.I|re.M)
        if m and nydate(r['date'])>=cur['start']:
            v=m.group(1).strip(); mm=re.match(r'(\d+)\s*[-:·]?\s*(.*)',v)
            if mm: cur['n']=int(mm.group(1)); cur['name']='Season '+mm.group(1); cur['sub']=mm.group(2) or cur.get('sub','')
            else: cur['sub']=v
            cur['from_release']=r['tag']
            break
    return cur
SEASON=cur_season()
UPDATED=max([nydate(LATEST.get('date','')),SEASON['start']])
# ---- images (box only: needs picks.txt + source screenshots); the Action reuses data/images.json
IMG={k:tuple(v) for k,v in jload(DATA+'/images.json',{}).items()}
if os.environ.get('FF_IMAGES')=='1' and os.path.exists('picks.txt'):
    from PIL import Image
    picks=[l.split() for l in open('picks.txt') if l.strip()]
    skip={'glow-off','br-ramp-rush','gunsmith-start'}
    IMG={}
    for n,f in picks:
        if n in skip: continue
        im=Image.open(f).convert('RGB')
        for w,suf in ((960,''),(480,'-s')):
            c=im.copy(); 
            if c.width>w: c=c.resize((w,round(c.height*w/c.width)),Image.LANCZOS)
            c.save(f'{ROOT}/img/{n}{suf}.webp','WEBP',quality=78,method=6)
        IMG[n]=(min(960,im.width),round(im.height*min(960,im.width)/im.width))
    # og image 1200x630
    im=Image.open([f for n,f in picks if n=='hero-planet'][0]).convert('RGB')
    W,H=im.size; th=round(W*630/1200); top=max(0,(H-th)//2)
    im.crop((0,top,W,top+th)).resize((1200,630),Image.LANCZOS).save(f'{ROOT}/img/og.jpg',quality=82)
    B='/workspace/fortflix-brand-v1958/' if os.path.exists('/workspace/fortflix-brand-v1958/icon-512-store.png') else '/workspace/fortflix-brand/'  # v19.58 new app logo (t650u)
    Image.open(B+'icon-512-store.png').convert('RGBA').resize((192,192),Image.LANCZOS).save(f'{ROOT}/img/logo.webp','WEBP',quality=85)
    shutil.copy(B+'web/favicon.ico',ROOT+'/favicon.ico'); shutil.copy(B+'web/icon-180.png',ROOT+'/img/icon-180.png'); shutil.copy(B+'web/icon-512.png',ROOT+'/img/icon-512.png')
    Image.open(B+'feature-graphic-1024x500.png').convert('RGB').save(f'{ROOT}/img/banner.webp','WEBP',quality=80)
    
    json.dump(IMG,open(DATA+'/images.json','w'))
def pic(n,alt,cap=None,eager=False):
    w,h=IMG[n]
    s=f'<figure><img src="/img/{n}.webp" srcset="/img/{n}-s.webp 480w, /img/{n}.webp 960w" sizes="(max-width:700px) 100vw, 480px" width="{w}" height="{h}" alt="{html.escape(alt)}" {"fetchpriority=high" if eager else "loading=lazy"} decoding="async">'
    if cap: s+=f'<figcaption>{cap}</figcaption>'
    return s+'</figure>'
def gallery(*items): return '<div class="gal">'+''.join(pic(*i) for i in items)+'</div>'

NAV=[('/','Home'),('/modes/','Modes'),('/item-shop/','Item Shop'),('/arsenal-ship/','The Ship'),('/weapons/','Weapons'),('/battle-pass/','Battle Pass'),('/patch-notes/','Patch Notes'),('/codes/','Codes'),('/faq/','FAQ')]
CSS='''*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:#0d0b24;color:#e9e7ff}
a{color:#8fd3ff}header{position:sticky;top:0;z-index:5;background:rgba(17,14,48,.96);border-bottom:1px solid #2c2766}
.bar{display:flex;align-items:center;gap:10px;padding:8px 14px;max-width:1100px;margin:auto}.brand{display:flex;align-items:center;gap:8px;color:#fff;text-decoration:none;font-weight:800;font-size:19px}.brand img{width:34px;height:34px;border-radius:8px}.brand b{color:#ffc93c}
nav{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;padding:0 10px 8px;max-width:1100px;margin:auto}nav::-webkit-scrollbar{display:none}
nav a{flex:none;color:#cfcaff;text-decoration:none;padding:7px 12px;border-radius:99px;background:#1d1950;font-size:14px;font-weight:600}nav a.on{background:linear-gradient(90deg,#5aa8ff,#b65cff);color:#fff}
main{max-width:1100px;margin:auto;padding:14px}h1{font-size:clamp(26px,7vw,44px);line-height:1.1;margin:.3em 0}h2{font-size:clamp(21px,5.5vw,30px);margin:1.4em 0 .4em;color:#fff}h3{margin:1em 0 .3em;color:#ffd36b}
.hero{position:relative;border-radius:18px;overflow:hidden;background:#000}.hero figure{margin:0}.hero{background:#17144a}.hero img{border-radius:0}.hero .txt{padding:14px 16px 16px}@media(min-width:760px){.hero img{opacity:.7}.hero .txt{position:absolute;inset:auto 0 0 0;padding:20px;background:linear-gradient(transparent,rgba(8,6,30,.95))}}
.hero h1{margin:0}.lead{font-size:17px;color:#d6d2ff}
.dl{display:grid;gap:10px;grid-template-columns:1fr;margin:16px 0}@media(min-width:640px){.dl{grid-template-columns:repeat(3,1fr)}}
.btn{display:block;text-align:center;padding:15px 12px;border-radius:14px;font-weight:800;font-size:17px;text-decoration:none;color:#1a1033;background:#ffc93c}.btn small{display:block;font-weight:600;font-size:13px;opacity:.8}.btn.b2{background:#5aa8ff}.btn.b3{background:#c78bff}
figure{margin:0}img{max-width:100%;height:auto;display:block;border-radius:12px;background:#1a1745}figcaption{font-size:13.5px;color:#b9b4e8;padding:6px 2px 0}
.gal{display:grid;gap:14px;grid-template-columns:1fr}@media(min-width:700px){.gal{grid-template-columns:1fr 1fr}}
.cards{display:grid;gap:12px;grid-template-columns:1fr}@media(min-width:640px){.cards{grid-template-columns:1fr 1fr}}@media(min-width:960px){.cards{grid-template-columns:1fr 1fr 1fr}}
.card{background:#17144a;border:1px solid #2c2766;border-radius:14px;padding:14px}.card h3{margin-top:0}.card p{margin:.3em 0}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:99px;background:#2b2475;color:#ffd36b;margin-right:4px}
table{width:100%;border-collapse:collapse;font-size:14.5px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid #2c2766}th{color:#ffd36b}.tw{overflow-x:auto}
.rel{background:#17144a;border-left:4px solid #b65cff;border-radius:10px;padding:10px 14px;margin:12px 0}.rel h3{margin:.2em 0}.rel time{color:#9c97d0;font-size:13px}.rel ul{padding-left:20px;margin:.4em 0}
details{background:#17144a;border-radius:12px;padding:12px 14px;margin:10px 0}summary{font-weight:700;cursor:pointer}
footer{border-top:1px solid #2c2766;margin-top:30px;padding:18px 14px;color:#9c97d0;font-size:13.5px;text-align:center}
.crumbs{font-size:13px;color:#9c97d0}.crumbs a{color:#9c97d0}'''
CSS+='''.season{display:inline-block;margin:0 0 6px;padding:4px 12px;border-radius:99px;font-size:13.5px;color:#fff;background:linear-gradient(90deg,var(--a),var(--b))}
.codes{display:grid;gap:10px;grid-template-columns:1fr}@media(min-width:640px){.codes{grid-template-columns:1fr 1fr}}
.code{display:flex;align-items:center;gap:10px;background:#17144a;border:1px solid #2c2766;border-radius:12px;padding:10px 12px}.code .t{flex:1;min-width:0}.code code{font:700 17px/1.2 ui-monospace,Menlo,Consolas,monospace;color:#fff;letter-spacing:.5px;word-break:break-all}.code small{display:block;color:#b9b4e8;font-size:13px}
.copy{flex:none;border:0;border-radius:10px;padding:10px 14px;font-weight:800;font-size:15px;background:#ffc93c;color:#1a1033;min-width:72px}.copy.ok{background:#4ee08a}
.st{display:inline-block;font-size:11.5px;font-weight:800;padding:2px 8px;border-radius:99px;margin-bottom:3px}.st.live{background:#4ee08a;color:#08301a}.st.last{background:#ff7a59;color:#3a0d00}.st.on{background:#5aa8ff;color:#06203d}
.cd{font-weight:700;color:#ffd36b}.cal{display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}.day{background:#17144a;border:1px solid #2c2766;border-radius:12px;padding:10px}.day b{color:#ffd36b;display:block}.day span{display:block;font-size:13.5px;color:#cfcaff}
.steps li{margin:6px 0}'''
CSSV=str(abs(hash(CSS))%10**8) if False else __import__('hashlib').md5(CSS.encode()).hexdigest()[:8]
open(ROOT+'/style.css','w').write(CSS)

def dlbtns():
    return f'''<div class="dl"><a class="btn" data-dl="apk" href="{APK}" rel="nofollow">Android APK<small>Galaxy and other Android phones</small></a>
<a class="btn b2" data-dl="win" href="{WIN}" rel="nofollow">Windows<small>Zip · 240 FPS mode · low-end PC friendly</small></a>
<a class="btn b3" data-dl="ios" href="{IOS}" rel="nofollow">iPhone / iPad / Web<small>Zip with install steps inside</small></a></div>
<p style="font-size:13.5px;color:#9c97d0;margin-top:-4px">Current version: <b class="ver">{VER}</b>. Already have it? Install the new one right over the old app. Your locker stays. <a href="/faq/">Help</a></p>'''

GAME={"@context":"https://schema.org","@type":"VideoGame","name":"FortFlix.io","url":BASE+"/","image":BASE+"/img/og.jpg",
 "description":"FortFlix.io is an original free-to-play battle royale and shooter with building, editing, a space-station hub, an open-world planet, raids, a gunsmith and hundreds of original skins. It plays on Android, Windows, iPhone and the web.",
 "genre":["Battle royale","Shooter","Action"],"gamePlatform":["Android","Windows","iOS","Web browser"],"operatingSystem":"Android, Windows, iOS",
 "applicationCategory":"Game","playMode":["SinglePlayer","MultiPlayer"],"numberOfPlayers":{"@type":"QuantitativeValue","minValue":1,"maxValue":100},
 "softwareVersion":VER.lstrip('v'),"dateModified":UPDATED,"inLanguage":"en","isFamilyFriendly":True,
 "offers":{"@type":"Offer","price":"0","priceCurrency":"USD","availability":"https://schema.org/InStock","url":REL},
 "author":{"@type":"Organization","name":"FortFlix.io team","url":BASE+"/"},"downloadUrl":[APK,WIN,IOS],"sameAs":["https://github.com/Fortflixofficial/fortflix-io-downloads"]}

PAGES=[]
def page(path,title,desc,body,ogimg='og',extra_ld=None,h1=None):
    url=BASE+path
    ld=[GAME] if path=='/' else [{"@context":"https://schema.org","@type":"WebPage","name":title,"url":url,"description":desc,"dateModified":UPDATED,"about":{"@type":"VideoGame","name":"FortFlix.io","url":BASE+"/"},
        "breadcrumb":{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"FortFlix.io","item":BASE+"/"},{"@type":"ListItem","position":2,"name":dict(NAV)[path],"item":url}]}}]
    if extra_ld: ld.append(extra_ld)
    ogi=BASE+('/img/og.jpg' if ogimg=='og' else f'/img/{ogimg}.webp')
    nav=''.join(f'<a href="{h}"{" class=on aria-current=page" if h==path else ""}>{t}</a>' for h,t in NAV)
    crumbs='' if path=='/' else f'<p class="crumbs"><a href="/">FortFlix.io</a> › {dict(NAV)[path]}</p>'
    doc=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}"><link rel="canonical" href="{url}">
<meta name="theme-color" content="#110e30"><link rel="icon" href="/favicon.ico"><link rel="apple-touch-icon" href="/img/icon-180.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="FortFlix.io"><meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{ogi}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{html.escape(title)}"><meta name="twitter:description" content="{html.escape(desc)}"><meta name="twitter:image" content="{ogi}">
<link rel="stylesheet" href="/style.css?v={CSSV}"><script type="application/ld+json">{json.dumps(ld if len(ld)>1 else ld[0])}</script></head>
<body><header><div class="bar"><a class="brand" href="/"><img src="/img/logo.webp" width="34" height="34" alt="FortFlix.io logo"><span>FortFlix<b>.io</b></span></a></div><nav aria-label="Main">{nav}</nav></header>
<main>{crumbs}{body}</main><footer>FortFlix.io is an original game. All names, characters and art are made for FortFlix.io.<br>Updated {UPDATED} · Version <span class="ver">{VER}</span> · {html.escape(SEASON["name"])}: {html.escape(SEASON.get("sub",""))} · <a href="{REL}">All downloads</a></footer><script src="/site.js" defer></script></body></html>'''
    d=ROOT+path; os.makedirs(d,exist_ok=True); open(d+'index.html','w').write(doc); PAGES.append(path)

# ---------- PATCH NOTES
REL_NOTES=[
('v19.56','2026-12-07','Planet invasions, camps and 100+ codes',[
 'Alien ship invasions on Planet Varuun: a dropship drops armed raiders who attack from range.',
 'Skarn Outposts and new places to discover on Varuun: Crashed Hauler, Ruins, Glimmer Hollow and Outpost Pad.',
 'Planet bugs move at a fair speed and no longer get right under you.',
 'Ship camera room has a big EXIT button, and back now closes every ship panel.',
 'Over 100 new redeem codes, including one-match XP and chest boosts and the Rainbow Raider pickaxe and glider.']),
('v19.55','2026-12-07','Starship, Raids, Gunsmith, Win Pass perks',[
 'Ground-clip fix in every mode: players and bots can no longer sink into stairs, ramps, edited builds or ship decks. If you fall under the map, the game fixes it on the spot.',
 'Arsenal starship opens up behind Sector 7 with many working rooms: labs, medbay, engineering, hydroponics, armory gunsmith, holo aim trainer, comms daily missions, observation deck, investigation room, brig, cargo and security cameras.',
 'Keycards, tools and ship parts drop from 5v5 wins. New missions: Fuel the Ship, Reset Electric Power and Hyper Jump.',
 'Planet Varuun open world in Arsenal.','Raid: 5 players vs Mawgrave, the Hollow Tide (3 phases), with ship parts and loot.',
 'Gunsmith: turn the gun in 3D by touch, fit attachments that change looks and stats, and level up guns. Ability wraps and a Daily Drop.',
 'Win Pass perks: every Battle Royale win unlocks a perk in the new PERKS tab.','Item Shop: Glow Skin of the Week every Saturday.','Arsenal party fixes: friends join your Arsenal match.']),
('v19.54','2026-12-07','Arsenal aim toggle',['In Arsenal, tap AIM to lock it on. It stays aimed while you run, shoot, look or slide. Tap again to unaim.']),
('v19.53','2026-12-06','Support Series 761',['New Support Series outfit: 761, in a black suit with a plain white mask and a tactical vest, plus a "Hood Up" edit style and a matching banner.','The Support Series shop slot now rotates every 3 days.']),
('v19.52','2026-12-06','Glow Sets and free Rainbow Raider',['Glow Sets: a matching glowing outfit for every animated wrap. The headliner is Crimson King.','Free gift: Rainbow Raider for every account that opened the game by Dec 13.','New animated wraps: Vine Camo, Liquid Surge, Glitterstorm, Hexcore, Glitch Camo and Drakescale.']),
('v19.51','2026-12-06','Lobby fix, Arsenal crouch and slide',['Fixed: Quests, CHANGE MODE and READY could stop working after buying a quest pack.','CROUCH and SLIDE in every Arsenal mode. Sprint and crouch for a momentum slide, and you can shoot mid-slide.','Arsenal HUD edit is now in the pause menu and Settings.']),
('v19.50','2026-12-06','Animated weapon wraps',['Animated weapon wraps that other players can see.']),
('v19.49','2026-12-06','Arsenal 1v1 Duel and Team Rumble',['New Arsenal modes: 1v1 Duel and Team Rumble.','A cleaner Select Mode grid.']),
('v19.48','2026-12-06','First Person and Trios',['Battle Royale First Person Solo.','Trios.']),
('v19.47','2026-12-06','Space station hub',['The Arsenal space station hub arrives.']),
('v19.46','2026-12-06','Social update',['Player profiles, direct messages and party markers in Battle Royale.']),
('v19.45','2026-12-05','Arsenal shops',['Arsenal item shop, Battle Bucks shop and voucher tab.','The knife is held in the right hand and slashes diagonally.']),
('v19.44','2026-12-05','Thunderhead Castle',['A new castle landmark with a ramp up from the gate and breakable stone panels.']),
('v19.43','2026-12-05','Arsenal',['Arsenal mode joins the game.']),
('v19.42','2026-12-05','Sharper graphics',['Sharper, less pixelated graphics and lighting.','Map building fixes.']),
('v19.39','2026-12-03','Mic Up shop',['Mic Up shop, minutes and leaderboard.']),
('v19.38','2026-12-03','Smoother mobile matches',['Smoother matches on phones.','Bots build and edit better.','Skill-based matchmaking.']),
('v19.36','2026-12-01','Faster start-up',['Gifts and rewards no longer slow down the first seconds after you sign in.']),
('v19.35','2026-12-01','Hit registration and voucher rotation',['Much better hit registration, even while moving.','The voucher shop rotates every 3 days.']),
('v19.34','2026-11-30','Faster Locker',['The Locker loads much faster.','Contrail trails show while you skydive.']),
('v19.33','2026-11-30','FFWC Championship',['FFWC championship, skin cups, a Leaderboard tab and a Compete tab.','Bots wear Season 1 skins.']),
('v19.32','2026-11-30','Frostfall Gifts',['Frostfall Gifts: a free winter reward track.','Minimap in mode arenas.']),
('v19.31','2026-11-30','Tycoons and adventures',['Two tycoons (including Robot Space Base) and two adventure maps (Frozen Temple and Sky Island).']),
('v19.30','2026-11-29','Map overhaul',['Map overhaul with new named spots: Mirrormere, Skyneedle Square, Duskwhistle Manor, Prism Plaza and Glintdeep Mine.','December winter event chain.','More rare drop skins.']),
('v19.29','2026-11-29','Account Level Pass',['A forever Account Level Pass with skins and level styles.']),
('v19.28','2026-11-29','Build and performance',['Build and edit fixes and sensitivity settings.','Better performance on phones like the Galaxy A16.','Streamer mode, sprint and mantle.']),
('v19.27','2026-11-29','Pillars gifts',['Pillars gives everyone a random item every 10 seconds.','Android notifications.']),
('v19.26','2026-11-28','Pillars and Discover',['New Pillars mode and the Discover mode browser.']),
('v19.25','2026-11-28','Multiplayer fix',['Phones on different graphics settings can now play together.']),
('v19.23','2026-11-28','Voice chat',['Party chat and game chat, push-to-talk, and muting other players.']),
('v19.22','2026-11-28','Summer skins',['Summer outfits return, and hair and clothes move naturally.']),
('v19.20','2026-11-27','Alien story',['A weekly alien story event with a crash site, bosses, Season 2 gear, text chat, sprays and emote icons.']),
('v19.19','2026-11-27','Seasons',['158 original outfits and a seasons calendar for Seasons 2 to 6.']),
]
known={v for v,_,_,_ in REL_NOTES}
for r in reversed(RELEASES):
    if r['tag'] not in known:
        t=re.sub(r'^FortFlix\.io\s*v[\d.]+\s*[-–:]\s*','',r['name']); REL_NOTES.insert(0,(r['tag'],nydate(r['date']),t,clean_notes(r['body'])))
REL_NOTES.sort(key=lambda x:[int(p) for p in re.findall(r'\d+',x[0])],reverse=True)
LATEST_SUMMARY=(REL_NOTES[0][2]+'.') if REL_NOTES else ''
cl=''.join(f'<article class="rel" id="{v.replace(".","-")}"><h3>{v}: {t}</h3><time datetime="{d}">{d}</time><ul>{"".join(f"<li>{x}</li>" for x in li)}</ul></article>' for v,d,t,li in REL_NOTES)
# ---------- HOME
page('/', 'FortFlix.io – Free Battle Royale & Space Shooter for Android, PC and iPhone',
 'FortFlix.io is an original free battle royale with building and editing, the Arsenal starship, the open-world planet Varuun, raids, a gunsmith and hundreds of skins. Download for Android, Windows or iPhone.',
 f'''<div class="hero">{pic('hero-planet','A player lands on the orange canyons of planet Varuun in FortFlix.io',eager=True)}<div class="txt"><p class="season" id="season" style="--a:{SEASON['pal'][1]};--b:{SEASON['pal'][2]}"><b>{html.escape(SEASON['name'])}</b> · <span>{html.escape(SEASON.get('sub',''))}</span></p><h1>FortFlix.io</h1><p class="lead">An original battle royale and space shooter made for phones. Build, edit, drop in, then take the Arsenal starship to an alien planet.</p></div></div>
{dlbtns()}
<h2>What's in the game</h2>
<div class="cards">
<div class="card"><h3>Battle Royale</h3><p>Solo, Duos, Trios and Squads with up to 100 players. Build ramps and walls, edit fast with touch controls and be the last one standing.</p><a href="/modes/">All modes →</a></div>
<div class="card"><h3>Arsenal Starship</h3><p>A huge space station with labs, a medbay, hydroponics, an aim trainer, a gunsmith armory and an observation deck. Every room does something.</p><a href="/arsenal-ship/">Tour the ship →</a></div>
<div class="card"><h3>Planet Varuun</h3><p>An open-world planet with canyons, acid and lava pools, crawlers and Gloomwings. Scan sites, mine ore and recover ship parts.</p><a href="/modes/#varuun">Explore Varuun →</a></div>
<div class="card"><h3>Raids</h3><p>Squad up 5 against Mawgrave, the Hollow Tide. It's a 3-phase boss fight that drops keycards and ship parts.</p><a href="/modes/#raids">Raid guide →</a></div>
<div class="card"><h3>Gunsmith</h3><p>Turn your gun in 3D, fit scopes and grips, level it up and add animated wraps.</p><a href="/weapons/">Weapons →</a></div>
<div class="card"><h3>Item Shop and Skins</h3><p>Hundreds of original outfits, Glow Sets, Flux Vault items, gliders, pickaxes and a weekly Glow Skin drop.</p><a href="/item-shop/">Item Shop →</a></div>
</div>
<h2>Screenshots</h2>
{gallery(('br-build','Building a ramp on Warm-Up Island before the battle bus launches','Building on Warm-Up Island'),('ship-obs','The observation deck of the Arsenal starship looking out at a ringed planet','Arsenal starship observation deck'),('raid-p3','Raid boss Mawgrave in phase 3','Raid: Mawgrave, phase 3'),('shop-flux','Item Shop with the Flux Vault and featured outfits','Item Shop'))}
<h2>Latest update: <span class="ver">{VER}</span></h2><p>{html.escape(LATEST_SUMMARY)} <a href="/patch-notes/">Read the patch notes →</a></p>
<h2>{html.escape(SEASON['name'])}: {html.escape(SEASON.get('sub',''))}</h2><p>{html.escape(SEASON.get('blurb',''))} <a href="/codes/">Today's codes →</a></p>''')

# ---------- MODES
page('/modes/','Game Modes – Battle Royale, Arsenal 5v5, Raids, Planet Varuun | FortFlix.io',
 'Every FortFlix.io game mode: Solo, Duos, Trios, Squads, First Person, Arsenal 5v5, 1v1 Duel, Team Rumble, Ranked, raids, the open-world planet Varuun, Pillars, Skystack, Edit Course and more.',
 f'''<h1>Game Modes</h1><p class="lead">FortFlix.io has a mode for every mood, from 100-player Battle Royale to 5v5 space fights and an open-world planet.</p>
{pic('mode-grid','The Select Mode screen in FortFlix.io','The Select Mode screen')}
<h2 id="br">Battle Royale</h2><p>Ride the Sky Bus, drop onto the island, loot and build. Then be the last one standing as the storm closes in. Bots fill empty spots so a match always starts fast.</p>
<div class="cards"><div class="card"><h3>Solo</h3><p>Every player for themselves, up to 100 players.</p></div><div class="card"><h3>Duos · Trios · Squads</h3><p>Teams of 2, 3 or 4. Revive and reboot your teammates.</p></div><div class="card"><h3>First Person Solo</h3><p>The same Battle Royale, seen through your own eyes.</p></div></div>
<p>The map has named spots like <b>Mirrormere</b>, <b>Skyneedle Square</b>, <b>Duskwhistle Manor</b>, <b>Prism Plaza</b>, <b>Glintdeep Mine</b> and <b>Thunderhead Castle</b>.</p>
{gallery(('br-bus','Players waiting on Warm-Up Island for the Sky Bus','Warm-Up Island before the Sky Bus'),('br-edit','Editing a build piece with touch controls','Editing with touch controls'),('br-forest','Running through a forest during a match','Forest run'),('br-sunset','A match at sunset','Sunset match'))}
<h2 id="arsenal">Arsenal</h2><p>Arsenal is the space side of FortFlix.io. You pick a class kit (Striker, Pathfinder, Breaker, Lifeline, Warden or Phantom) and fight in fast arenas. Mobile controls include an AIM toggle, CROUCH and SLIDE. Party up and your friends join the same match.</p>
<div class="cards"><div class="card"><h3>Base Assault 5v5</h3><p>Defend your Generator and break theirs. Each side has 3 lives (15 per team).</p></div><div class="card"><h3>1v1 Duel</h3><p>Small maps, first to 3 rounds.</p></div><div class="card"><h3>Team Rumble</h3><p>Big teams with respawns. The first team to 50 eliminations wins.</p></div><div class="card"><h3>Ranked</h3><p>Climb ranks from Iron upward.</p></div><div class="card"><h3>Co-op and Story</h3><p>Play with bots or friends against the Alien side.</p></div></div>
{gallery(('gun-inmatch','Humans vs Aliens Base Assault match','Base Assault: Humans vs Aliens'),('victory','Victory screen with ship drops and quest rewards','Victory with ship drops'))}
<h2 id="raids">Raids</h2><p>Five players take on <b>Mawgrave, the Hollow Tide</b>. In Phase 2 the tide rises and Hollow Spawn join in. In Phase 3 Mawgrave is enraged: shoot the glowing maw when it opens for double damage. Clear it for keycards, hull plates and ship crates.</p>
{gallery(('raid-boss','Raid start against Mawgrave','The raid begins'),('raid-win','Raid cleared screen with loot','Raid cleared'))}
<h2 id="varuun">Planet Varuun (Open World)</h2><p>Land the dropship on Varuun, a huge open world with canyons, lakes, acid and lava pools. Crawlers hunt you, and brood eggs hatch into Gloomwings that fly at you and shoot. Expedition goals: scan survey sites, mine Varuun ore, recover ship parts and burn out brood nests, then fly home.</p>
{gallery(('planet-ramp','Building a ramp on Varuun','Building on Varuun'),('planet-crawler','A crawler attacks on Varuun','Crawler attack'),('planet-gloomwing','A Gloomwing hatches from a brood egg','Gloomwing incoming'),('planet-scanned','A survey site scanned at the Shattered Arch','Site scanned'),('planet-end','Expedition complete screen','Expedition complete'),('mission-kiosk','Mission Kiosk listing Planet Varuun and Arsenal modes','The Mission Kiosk'))}
<h2 id="more">More Modes</h2><div class="cards">
<div class="card"><h3>Pillars</h3><p>Fight on top of pillars, with a random item every 10 seconds.</p></div>
<div class="card"><h3>Skystack</h3><p>A long climb through themed zones, with checkpoints, a height meter and a timer.</p></div>
<div class="card"><h3>Zone Wars</h3><p>Late-game practice with fast moving zones.</p></div>
<div class="card"><h3>Edit Course and Aim Training</h3><p>Sharpen your edits and your aim against the clock.</p></div>
<div class="card"><h3>Tycoons and Adventure Maps</h3><p>Build up a base, or explore a frozen temple and sky islands.</p></div>
<div class="card"><h3>Creative</h3><p>Build your own island on maps like Grassy Hills, Desert, Snowy, Tropical Beach and Sky Void.</p></div>
<div class="card"><h3>Mic Up</h3><p>A social hangout mode with paintball blasters.</p></div>
<div class="card"><h3>Tournament Practice and Cups</h3><p>Practice for FFWC cups and climb the leaderboard.</p></div>
</div>''','mode-grid')

# ---------- ITEM SHOP
page('/item-shop/','Item Shop & Skins Gallery – Outfits, Glow Sets, Wraps | FortFlix.io',
 'The FortFlix.io Item Shop: hundreds of original outfits, Glow Sets, the Flux Vault, gliders, pickaxes, animated weapon wraps and the weekly Glow Skin of the Week.',
 f'''<h1>Item Shop &amp; Skins</h1><p class="lead">Every outfit in FortFlix.io is original, with hundreds of skins across seven rarities and new ones added all the time. Items are bought with Battle Bucks, an in-game currency.</p>
{gallery(('shop-flux','The Item Shop with the Flux Vault and featured outfits Sir Saucy and Neko Volt','Featured items and the Flux Vault'),('locker','The Locker showing many original outfits','The Locker'))}
<h2>Rarities</h2><p><span class="tag">Common</span><span class="tag">Uncommon</span><span class="tag">Rare</span><span class="tag">Epic</span><span class="tag">Legendary</span><span class="tag">Icon Series</span><span class="tag">Galaxy Exclusive</span><span class="tag">Flux</span></p>
<h2>Glow Sets</h2><p>Each animated wrap has a matching outfit that glows and moves with the same pattern. Look for Crimson King (crimson fire through heavy armor), Glitch Gunner and more under Item Shop › GLOW SETS.</p>
{pic('glow-set','Glitch Camo Glow Set offer in the Item Shop','Glitch Camo Glow Set')}
<h2>Glow Skin of the Week</h2><p>Every Saturday, one Glow Skin shows up in the Item Shop for the whole day (New York time). Then it's gone until its next turn.</p>
<h2>Flux Vault</h2><p>FortFlix's own rarity, above Legendary. You'll find Flux gliders, contrails and more here.</p>
<h2>Free and Event Items</h2><p>Free gifts and seasonal items come during events like Frostfall (winter), Hallow Veil and Heartbound Week. <b>Rainbow Raider</b>, a rainbow-glow outfit, was free for every account that opened the game by Sunday, Dec 13, 2026.</p>
<h2>Weapon Wraps</h2><p>Animated wraps like Vine Camo, Liquid Surge, Glitterstorm, Hexcore, Glitch Camo, Drakescale and Crimson Vein. Put one on every weapon or on one at a time. Other players see them too.</p>''','shop-flux')

# ---------- SHIP
rooms=[('Command Bridge','Take the helm for the Hyper Jump mission and land on Planet Varuun.'),('Xeno-Science Lab (Kit Lab)','Spend Rift Coins to upgrade your class kit: lower ability cooldowns and more ability power.'),('Holo-Training Deck','Aim trainer. Hit targets for a score and beat your personal best.'),('Armory (Gunsmith)','Level up guns, fit attachments and preview them in 3D.'),('Medbay','Get patched up and grab healing gear.'),('Hydroponics Garden','Grow plants and craft consumables at the grow bench.'),('Engineering and Reactor','Ship upgrades and the Reset Electric Power mission.'),('Fuel Bay','The Fuel the Ship mission.'),('Comms Array','Daily missions like "Land 10 headshots" and "Clear a Raid".'),('Observation Deck','Chart the constellations with the telescope and watch the planets go by.'),('Evidence Lab','Look over the evidence table and decode intel.'),('Security Office','Watch the security cameras around the ship.'),('The Brig','Question the prisoner. Needs a security keycard.'),('Cargo Bay','Open the crates you win.'),('Mess Hall','Crew quarters and food.')]
page('/arsenal-ship/','The Arsenal Starship – Rooms, Missions and Keycards | FortFlix.io',
 'Tour the FortFlix.io Arsenal starship: the bridge, Xeno-Science Lab, Holo-Training aim trainer, Armory gunsmith, medbay, hydroponics, observation deck, brig and the Hyper Jump, Fuel and Power missions.',
 f'''<h1>The Arsenal Starship</h1><p class="lead">The Arsenal hub is a whole space station drifting through the Lantern Drift nebula. Walk the halls, look out the windows into space and open locked rooms with keycards and tools you win in 5v5 matches.</p>
{gallery(('ship-bridge','Command bridge with a view of a nebula','The bridge'),('ship-obs','Observation deck window with a ringed planet','Observation deck'))}
<h2>Rooms</h2><div class="cards">{''.join(f'<div class="card"><h3>{n}</h3><p>{d}</p></div>' for n,d in rooms)}</div>
{gallery(('ship-science','Xeno-Science Lab with glowing crystal tanks','Xeno-Science Lab'),('ship-hydro','Hydroponics garden','Hydroponics'),('ship-holo','Holo-Training Deck aim trainer','Holo-Training Deck'),('trainer','Aim trainer target','Aim trainer run'),('ship-armory','Armory gunsmith station','Armory'),('ship-window','Hallway window looking into space','Hallway window'))}
<h2>Missions</h2><ul><li><b>Fuel the Ship</b>: bring fuel rods to the Fuel Bay.</li><li><b>Reset Electric Power</b>: bring the reactor back online.</li><li><b>Hyper Jump</b>: take the helm and jump. Then land on Planet Varuun.</li></ul>
<h2>Keycards, Tools and Ship Parts</h2><p>Winning 5v5 matches drops power cells, ship crates, hull plates and keycards. Some rooms need a certain keycard or tool before they open. Check Ship Ops for the deck map, your inventory, missions, the log and today's daily drop.</p>
{gallery(('ship-ops','Ship Ops deck map','Ship Ops deck map'),('ship-kitlab','Kit Lab upgrade screen','Kit Lab upgrades'),('ship-comms','Comms Array daily missions','Comms Array daily missions'),('ship-hyperjump','The helm for the Hyper Jump mission','Hyper Jump at the helm'))}''','ship-bridge')

# ---------- WEAPONS
SRCF='/workspace/fortnite/src/js/02_data.js'
if os.path.exists(SRCF):
    wrows=re.findall(r"^\s*(\w+): \{ name: '([^']+)', cls: '(\w+)', ammo: '(\w+)', dmg: \[([^\]]+)\], .*?mag: (\d+)",open(SRCF).read(),re.M); json.dump(wrows,open(DATA+'/weapons.json','w'))
else: wrows=[tuple(x) for x in jload(DATA+'/weapons.json',[])]
AM={'light':'Light','medium':'Medium','heavy':'Heavy','shells':'Shells','rockets':'Rockets'}
def dmg(s):
    v=[x.strip() for x in s.split(',') if x.strip()!='null']; return v[0] if len(v)==1 else f'{v[0]}–{v[-1]}'
trs=''.join(f'<tr><td>{n}</td><td>{AM[a]}</td><td>{dmg(d)}</td><td>{m if m!="0" else "∞"}</td></tr>' for k,n,c,a,d,m in wrows)
items=['Patch Kit','Med Case','Mini Shield Vial','Big Shield Jug','Fizz Pop','Fizz Barrel','Splash Fish','Glow Shroom','Frag Grenade','Sticky Bomb','Bounce Burst','Groove Bomb','Shockwave Grenade','Spike Trap','Bounce Pad','Comfy Fire Pit']
page('/weapons/','Weapons, Items & Gunsmith Guide | FortFlix.io',
 'Every FortFlix.io Battle Royale weapon with damage and magazine size, plus healing items, throwables, the Arsenal Gunsmith, attachments, gun levels and animated wraps.',
 f'''<h1>Weapons &amp; Gunsmith</h1><p class="lead">Battle Royale weapons come in rarities from Common to Legendary. Higher rarity means more damage. Arsenal has its own guns, which you upgrade at the Gunsmith.</p>
<h2>Battle Royale Weapons</h2><p>{len(wrows)} weapons. Damage is per shot (per full blast for shotguns) across the rarities the gun comes in.</p>
<div class="tw"><table><thead><tr><th>Weapon</th><th>Ammo</th><th>Damage</th><th>Mag</th></tr></thead><tbody>{trs}</tbody></table></div>
<h2>Healing, Throwables and Traps</h2><p>{', '.join(items)}.</p>
<h2 id="gunsmith">Arsenal Gunsmith</h2><p>Visit the Armory on the starship. Drag to turn your gun in 3D, fit scopes, muzzles, barrels, grips, mags and handles, then spend Rift Coins to level it up. Each part changes both the look and the stats (damage, range, accuracy, stability, magazine, reload).</p>
<p>Arsenal guns: <b>Pulse Carbine</b>, <b>Stinger SMG</b>, <b>Breacher</b>, <b>Longshot Lance</b>, <b>Starfall Requiem</b>, <b>Wraithmaw Repeater</b> and <b>Tempest Howler</b>.</p>
{pic('gunsmith','Armory Gunsmith screen showing the Pulse Carbine with stats and attachments','Gunsmith: Pulse Carbine, level 1')}
<h2>Ability Wraps</h2><p>Ability wraps power up your weapon's ability for a few seconds, with a cooldown. They're capped against real players so fights stay fair. Examples: Solar Pulse (Deadeye), Hollow Crown (Surge) and Ghostline (headshot bonus). Every day the Daily Drop gives a free wrap and attachments.</p>
{pic('vault-wraps','The Vault wraps tab','The Vault: wraps, guns, blades, caches and more')}''','gunsmith')

# ---------- BATTLE PASS
page('/battle-pass/','Battle Pass, Perks & Win Rewards | FortFlix.io',
 'How the FortFlix.io Battle Pass, Account Level Pass, Win Pass perks, quests, quest packs, vouchers and daily rewards work.',
 f'''<h1>Battle Pass, Perks &amp; Win Rewards</h1>
{pic('battle-pass','Battle Pass reward track','The Battle Pass reward track')}
<h2>Battle Pass</h2><p>Every season has a reward track with free and premium tiers: outfits, pickaxes, gliders, wraps, XP boosts and Battle Bucks. Earn XP from matches, daily challenges, weekly challenges and quest packs (Scout, Raid and Legend).</p>
<h2>Account Level Pass</h2><p>Your forever level. It never resets, and it gives out skins and level styles as you climb.</p>
<h2 id="perks">Win Pass Perks</h2><p>Every Battle Royale win unlocks a perk in the PERKS tab, plus a wrap, vouchers or Battle Bucks. Arm a perk and it works in your next match. Perks include:</p>
<div class="cards"><div class="card"><h3>Fleet Feet</h3><p>Move faster for your whole next match.</p></div><div class="card"><h3>Double Down</h3><p>Double XP if you win your next match.</p></div><div class="card"><h3>Treasure Sense</h3><p>Chests drop better loot in your next match.</p></div><div class="card"><h3>Jackpot</h3><p>Big XP if you win your next match.</p></div></div>
{gallery(('perks-pick','Perks tab with perks to pick','Pick a perk'),('perks-armed','A perk armed for the next match','Perk armed'))}
<h2>Arsenal Rewards</h2><p>In Arsenal you earn Advent Tier XP, Rift Coins and ship drops. Quests unlock attachments, wraps and banners. Ranked climbs from Iron upward.</p>
<h2>Daily Rewards</h2><p>Log in for the daily calendar, check the Comms Array for daily missions and claim the Daily Drop in Ship Ops.</p>''','perks-pick')

# ---------- PATCH NOTES page
page('/patch-notes/','Patch Notes & Changelog | FortFlix.io',
 f'Every FortFlix.io update, newest first. Latest: {VER}, {REL_NOTES[0][2]}.',
 f'<h1>Patch Notes</h1><div id="newrel" data-baked="{REL_NOTES[0][0]}"></div><p class="lead">Newest first. Downloads for every version are on the <a href="{REL}">releases page</a>.</p>{dlbtns()}{cl}<p style="color:#9c97d0;font-size:13.5px">Dates are when each update shipped (New York time). Older versions before v19.19 aren\'t listed.</p>','victory')

# ---------- FAQ
faqs=[('Is FortFlix.io free?','Yes. The game is free to download and play. Battle Bucks are an in-game currency you earn by playing.'),
('How do I install it on Android?','Tap the Android APK button and open the file when it finishes downloading. If your phone asks, allow installs from this source (for example, your browser or Files app). Then tap Install.'),
('How do I update? Do I lose my stuff?','Download the newest APK and install it right over the old app. Do not uninstall first. Your locker, level and progress stay.'),
('It says "App not installed". What do I do?','Make sure you downloaded the newest APK from this site. Check that your phone has free space, and try the download again. Only uninstall the old app as a last resort, because that can remove progress saved on the phone.'),
('How do I play on Windows?','Download the Windows zip, right-click it, choose Extract All, then run "Play FortFlix.io". If Windows SmartScreen shows a warning, tap More info, then Run anyway. It has a 240 FPS mode, and the graphics start on low so it runs on weaker PCs.'),
('How do I play on iPhone, iPad or a browser?','Download the iOS/Web zip and follow HOW TO INSTALL.txt inside.'),
('Which phones does it run on?',"It's made to run smoothly on budget Android phones like the Samsung Galaxy A16. Graphics settings (Quality Preset, Render Scale, View Distance, Battery Saver) let you trade looks for speed."),
('Can I play with friends?','Yes. Make a party, then ready up. Friends join your Battle Royale or Arsenal match. There is party voice chat and game voice chat.'),
('Is FortFlix.io related to other battle royale games?','No. FortFlix.io is its own original game. Its characters, maps, items and names are all made for FortFlix.io.'),
('Is it safe for kids?','The game has cartoon-style action and no adult content. Voice and text chat can be muted in the settings.')]
fl={"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faqs]}
page('/faq/','FAQ – Install, Update and Play FortFlix.io',
 'How to install FortFlix.io on Android, Windows and iPhone, how to update over the old app without losing your locker, and answers to common questions.',
 f'<h1>FAQ</h1>{dlbtns()}'+''.join(f'<details{" open" if i<3 else ""}><summary>{q}</summary><p>{a}</p></details>' for i,(q,a) in enumerate(faqs)),extra_ld=fl)

# ---------- CODES
exec(open(os.path.join(ROOT,'tools','codes_page.py')).read())
# ---------- client script
SJ=open(os.path.join(ROOT,'tools','site.js')).read().replace('__SEASONS__',json.dumps([{k:x[k] for k in ('n','name','sub','start','pal')} for x in SITE.get('seasons',[])])).replace('__REPO__',REPO)
open(ROOT+'/site.js','w').write(SJ)
# ---------- 404, robots, sitemap, manifest
open(ROOT+'/404.html','w').write(open(ROOT+'/index.html').read().replace('<title>','<meta name="robots" content="noindex"><title>Page not found · ',1))
open(ROOT+'/robots.txt','w').write(f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
pri={'/':'1.0','/patch-notes/':'0.9'}
open(ROOT+'/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{BASE}{p}</loc><lastmod>{CODES_LASTMOD if p=='/codes/' else UPDATED}</lastmod><priority>{pri.get(p,"0.8")}</priority></url>\n' for p in PAGES)+'</urlset>\n')
open(ROOT+'/.nojekyll','w').write('')
print('pages',PAGES,'imgs',len(IMG))
