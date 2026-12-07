/* FortFlix.io site: live downloads, version, season, patch notes and date-aware codes. Built from tools/site.js */
(function(){
var REPO='Fortflixofficial/fortflix-io-downloads', SEASONS=[{"n": 1, "name": "Season 1", "sub": "Frostfall", "start": "2026-12-01", "pal": ["#0e2a4f", "#3fa9ff", "#b65cff", "#e8f6ff"]}, {"n": 2, "name": "Season 2", "sub": "First Contact", "start": "2027-01-01", "pal": ["#2a1a5e", "#9fd47a", "#c77dff", "#3dfcff"]}, {"n": 3, "name": "Season 3", "sub": "Agent Secrets", "start": "2027-02-01", "pal": ["#1a1a1f", "#d4a017", "#b4232c", "#c0c4cc"]}, {"n": 4, "name": "Season 4", "sub": "Treasure Hunt", "start": "2027-03-01", "pal": ["#8e1d1d", "#c9a227", "#1a2a55", "#9aa3ae"]}, {"n": 5, "name": "Season 5", "sub": "Fire & Ice", "start": "2027-04-01", "pal": ["#ff6a1a", "#ff6a1a", "#3dfcff", "#e6f4ff"]}, {"n": 6, "name": "Season 6", "sub": "The Withering", "start": "2027-05-01", "pal": ["#5b2a86", "#c77dff", "#f0c14a", "#8a8f98"]}];
var BAN=/\b(dev(eloper)?|co-?owner|stashx|roblox|password|anti-?cheat|ban(ned|s)?|admin|tuxxy|cheat)\b/i;
function $(s,r){return (r||document).querySelector(s)} function $$(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function nyDate(t){return new Intl.DateTimeFormat('en-CA',{timeZone:'America/New_York',year:'numeric',month:'2-digit',day:'2-digit'}).format(t||new Date())}
function addDays(d,n){var p=d.split('-');var x=new Date(Date.UTC(+p[0],p[1]-1,+p[2]+n,12));return x.toISOString().slice(0,10)}
function nyMidnight(d){/* ms at 00:00 New York on date d */var p=d.split('-');for(var off=3;off<=6;off++){var t=Date.UTC(+p[0],p[1]-1,+p[2],off);if(nyDate(new Date(t))===d&&nyDate(new Date(t-1))!==d)return t}return Date.UTC(+p[0],p[1]-1,+p[2],5)}
function getJSON(url,key,ttl,cb){try{var c=JSON.parse(sessionStorage.getItem(key)||'null');if(c&&Date.now()-c.t<ttl)return cb(c.d)}catch(e){}
  fetch(url,{headers:{'Accept':'application/vnd.github+json'}}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){try{sessionStorage.setItem(key,JSON.stringify({t:Date.now(),d:d}))}catch(e){}cb(d)}).catch(function(){})}
/* ---- downloads + version + newer patch notes */
getJSON('https://api.github.com/repos/'+REPO+'/releases?per_page=10','ff_rel',600000,function(rs){
  rs=(rs||[]).filter(function(r){return !r.draft&&!r.prerelease}); if(!rs.length)return; var L=rs[0];
  var pick=function(rx){var a=(L.assets||[]).filter(function(a){return rx.test(a.name)})[0];return a&&a.browser_download_url};
  var m={apk:pick(/\.apk$/i),win:pick(/windows.*\.zip$/i),ios:pick(/ios.*\.zip$/i)};
  $$('[data-dl]').forEach(function(a){var u=m[a.getAttribute('data-dl')];if(u)a.href=u});
  $$('.ver').forEach(function(e){e.textContent=L.tag_name});
  var box=$('#newrel'); if(!box)return; var baked=box.getAttribute('data-baked'), h='';
  for(var i=0;i<rs.length&&rs[i].tag_name!==baked;i++){var r=rs[i];var body=(r.body||'').split(/\n\s*(how to install|downloads?:)/i)[0];
    var li=body.split('\n').map(function(s){return s.replace(/^[\s\-*•]+/,'').trim()}).filter(function(s){return s&&!/^(season:|fortflix\.io v)/i.test(s)&&!BAN.test(s)});
    h+='<article class="rel"><h3>'+esc(r.tag_name)+': '+esc((r.name||'').replace(/^FortFlix\.io\s*v[\d.]+\s*[-–:]\s*/,''))+'</h3><time>'+nyDate(new Date(r.published_at))+'</time><ul>'+li.map(function(s){return '<li>'+esc(s)+'</li>'}).join('')+'</ul></article>'}
  box.innerHTML=h;
});
/* ---- season by New York date */
var today=nyDate(), cur=null; SEASONS.slice().sort(function(a,b){return a.start<b.start?-1:1}).forEach(function(s){if(s.start<=today)cur=s});
var se=$('#season'); if(se&&cur&&se.textContent.indexOf(cur.sub)<0){se.innerHTML='<b>'+esc(cur.name)+'</b> · <span>'+esc(cur.sub)+'</span>';se.style.setProperty('--a',cur.pal[1]);se.style.setProperty('--b',cur.pal[2])}
/* ---- copy buttons */
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.copy');if(!b)return;var c=b.getAttribute('data-code');
  var ok=function(){b.textContent='Copied!';b.classList.add('ok');setTimeout(function(){b.textContent='Copy';b.classList.remove('ok')},1600)};
  if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(c).then(ok,fb);else fb();
  function fb(){var t=document.createElement('textarea');t.value=c;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok()}catch(x){}t.remove()}});
/* ---- codes: LIVE TODAY / RECLAIM DAY (last chance) / coming-up calendar (no code text) */
var app=$('#codes-app'); if(!app)return;
var ORDER=['XP Boosts','Chest Treasure Boosts','Extra Loot & Combos','Battle Bucks Boosts','Battle Bucks','Vouchers','Wraps','Rainbow Raider Set','Other Rewards'];
function dec(x,live){var k='FFIO'+(live||''),b=atob(x),o='';for(var i=0;i<b.length;i++)o+=String.fromCharCode(b.charCodeAt(i)^k.charCodeAt(i%k.length));return o}
function cards(l){var h='';ORDER.forEach(function(g){var cs=l.filter(function(c){return c.g===g});if(!cs.length)return;h+='<h3>'+esc(g)+' ('+cs.length+')</h3><div class="codes">';
  cs.forEach(function(c){var lab={live:'LIVE TODAY',last:'RECLAIM DAY · last chance',on:'ACTIVE'}[c.st];h+='<div class="code"><div class="t"><span class="st '+c.st+'">'+lab+'</span><br><code>'+esc(c.code)+'</code><small>'+esc(c.r)+'</small></div><button class="copy" data-code="'+esc(c.code)+'">Copy</button></div>'});h+='</div>'});return h}
function fmtDay(d){var p=d.split('-');return new Date(Date.UTC(+p[0],p[1]-1,+p[2],12)).toLocaleDateString('en-US',{weekday:'short',month:'short',day:'numeric',timeZone:'UTC'})}
var data=null,ends={};
function render(){if(!data)return;var t=nyDate(),live=[],last=[],soon={};ends={};
  (data.codes||[]).forEach(function(c){var L=c.live,U=c.until||L;
    if(!L)live.push({g:c.g,r:c.r,code:c.code||dec(c.x,L),st:'on'});
    else if(t<L)(soon[L]=soon[L]||{})[c.g]=1;
    else if(t===L){live.push({g:c.g,r:c.r,code:dec(c.x,L),st:'live'});ends.live=Math.max(ends.live||0,nyMidnight(addDays(L,1)))}
    else if(t<=U){last.push({g:c.g,r:c.r,code:dec(c.x,L),st:'last'});var e=nyMidnight(addDays(U,1));ends.last=ends.last?Math.min(ends.last,e):e}});
  $('#c-live').innerHTML=cards(live)||'<p>No codes are live right now. Check the calendar below.</p>';
  $('#w-last').hidden=!last.length;$('#c-last').innerHTML=cards(last);
  var ds=Object.keys(soon).sort().slice(0,31);
  $('#c-soon').innerHTML=ds.length?ds.map(function(d){return '<div class="day"><b>'+fmtDay(d)+'</b>'+ORDER.filter(function(g){return soon[d][g]}).map(function(g){return '<span>'+esc(g)+'</span>'}).join('')+'</div>'}).join(''):'<p>New codes come with each update.</p>';
  app.setAttribute('data-today',t);tick()}
function hms(ms){ms=Math.max(0,ms);var s=Math.floor(ms/1000),h=Math.floor(s/3600),m=Math.floor(s%3600/60);s%=60;return h+'h '+(m<10?'0':'')+m+'m '+(s<10?'0':'')+s+'s'}
function tick(){var n=Date.now();if(nyDate()!==app.getAttribute('data-today'))return render();
  $('#cd-live').textContent=ends.live?'· ends in '+hms(ends.live-n):'';$('#cd-last').textContent=ends.last?'· expires in '+hms(ends.last-n):''}
fetch('/codes.json?h='+Math.floor(Date.now()/3600000)).then(function(r){return r.json()}).then(function(d){data=d;render();setInterval(tick,1000)}).catch(function(){});
})();
