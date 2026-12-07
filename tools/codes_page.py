# exec'd by build.py: renders /codes/ (baked for TODAY in New York; site.js re-renders live in the browser)
import sys as _s; _s.path.insert(0,os.path.join(ROOT,'tools')); from codes_common import dec as _dec, ORDER as _ORDER
_CJ=jload(ROOT+'/codes.json',{'codes':[]})
_t=TODAY.isoformat(); _live=[];_last=[];_soon={}
for c in _CJ.get('codes',[]):
    L,U=c.get('live'),c.get('until')
    if not L: _live.append(dict(c,code=c.get('code') or _dec(c['x'],L),st='on'))
    elif _t<L: _soon.setdefault(L,set()).add(c['g'])
    elif _t==L: _live.append(dict(c,code=_dec(c['x'],L),st='live'))
    elif _t<=(U or L): _last.append(dict(c,code=_dec(c['x'],L),st='last'))
def _cards(lst):
    out=''
    for g in _ORDER:
        cs=[c for c in lst if c['g']==g]
        if not cs: continue
        out+=f'<h3>{html.escape(g)} ({len(cs)})</h3><div class="codes">'
        for c in cs:
            lab={'live':'LIVE TODAY','last':'RECLAIM DAY · last chance','on':'ACTIVE'}[c['st']]
            out+=f'<div class="code"><div class="t"><span class="st {c["st"]}">{lab}</span><br><code>{html.escape(c["code"])}</code><small>{html.escape(c["r"])}</small></div><button class="copy" data-code="{html.escape(c["code"])}">Copy</button></div>'
        out+='</div>'
    return out
def _fmt(d):
    x=datetime.date.fromisoformat(d); return x.strftime('%a %b ')+str(x.day)
_soon_html=''.join(f'<div class="day"><b>{_fmt(d)}</b>'+''.join(f'<span>{html.escape(g)}</span>' for g in sorted(gs,key=_ORDER.index))+'</div>' for d,gs in sorted(_soon.items())[:31])
CODES_LASTMOD=_t if any(c.get('live') for c in _CJ.get('codes',[])) else (_CJ.get('updated') or UPDATED)[:10]
_body=f'''<h1>Redeem Codes</h1><p class="lead">Free FortFlix.io rewards: one-match XP and chest boosts, Battle Bucks, vouchers, wraps and more. Tap <b>Copy</b>, then paste the code in the game.</p>
<h2>How to redeem</h2><ol class="steps"><li>Open FortFlix.io (version <b class="ver">{VER}</b> or newer).</li><li>Go to <b>Settings › Codes</b>, tap the <b>ticket</b> in the top bar, or use the <b>code box in the Store</b>.</li><li>Paste the code and tap Redeem. Dashes and spaces are optional, and codes aren't case sensitive.</li><li>Each code works once per account. Boost codes apply to your <b>next Battle Royale match</b>. Redeem several boosts before a match and the strongest of each kind stack together.</li></ol>
<p>Codes go live on their date (New York time). You get one extra <b>reclaim day</b> after that, then they expire. Check back every day.</p>
<div id="codes-app" data-today="{_t}">
<h2>Live codes <span class="cd" id="cd-live"></span></h2><div id="c-live">{_cards(_live) or '<p>No codes are live right now. Check the calendar below.</p>'}</div>
<div id="w-last"{'' if _last else ' hidden'}><h2>Last chance: reclaim day <span class="cd" id="cd-last"></span></h2><div id="c-last">{_cards(_last)}</div></div>
<h2>Coming up</h2><p style="color:#9c97d0;font-size:14px">The codes show up here on their live day.</p><div class="cal" id="c-soon">{_soon_html or '<p>New codes come with each update.</p>'}</div>
</div>'''
_ld={"@context":"https://schema.org","@type":"HowTo","name":"How to redeem a FortFlix.io code","step":[{"@type":"HowToStep","text":"Open FortFlix.io."},{"@type":"HowToStep","text":"Go to Settings > Codes, the top-bar ticket, or the Store code box."},{"@type":"HowToStep","text":"Paste the code and tap Redeem."}]}
page('/codes/','FortFlix.io Codes – Free XP Boosts, Battle Bucks & Rewards (Today)','Today\'s working FortFlix.io redeem codes: 10x XP boosts, 5x chest treasure, Battle Bucks, vouchers and wraps. Tap to copy, with how-to-redeem steps.',_body,extra_ld=_ld)
