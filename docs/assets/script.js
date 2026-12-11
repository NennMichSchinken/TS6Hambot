// Translations: the page puts them in a JSON block (id=hb-language), the key is the English text. {name} gets replaced.
function TR(t,w){var d=window.HB_LANGUAGE;if(d===undefined){var el=document.getElementById('hb-language');
try{d=el?JSON.parse(el.textContent):{}}catch(e){d={}}window.HB_LANGUAGE=d}
var s=d[t]||t;return w?s.replace(/\{(\w+)\}/g,function(m,k){return k in w?w[k]:m}):s}

function changed(f){if(f.type=='hidden'||f.type=='submit'||f.type=='button')return false;
if(f.type=='checkbox'||f.type=='radio')return f.checked!==f.defaultChecked;
if(f.tagName=='SELECT'){var d=0;[].forEach.call(f.options,function(o,i){if(o.defaultSelected)d=i});return f.selectedIndex!==d}
return f.value!==f.defaultValue}
// Reload, but not while a menu or a setting is open or someone is typing. Loading cards (data-reload) ask more often,
// the side panel (details.grp) does not count as an open menu, an open dialog (wizard) does.
function calm(){return !document.querySelector('details[open]:not(.grp),select:focus,input:focus,textarea:focus,.dialog,.question,dialog[open],.dd-k.opened,.hp-k.opened,.peek-list,.tray:not([hidden]),.menu-open')&&
![].some.call(document.querySelectorAll('input,select,textarea'),changed)}
setInterval(function(){if(calm())location.reload()},30000);
(function(){var l=document.querySelector('[data-reload]');if(!l)return;
setInterval(function(){if(calm())location.reload()},Math.max(2,+l.dataset.reload||3)*1000)})();
document.addEventListener('click',function(ev){document.querySelectorAll('details.menu[open],details.dropdown[open]').forEach(function(d){if(!d.contains(ev.target))d.removeAttribute('open')})});
// Switching group or channel without saving: the page saves the changes by itself and moves on afterwards.
document.querySelectorAll('.roles-grid').forEach(function(r){var f=r.querySelector('form.once input[name=op][value=save]');
if(!f)return;f=f.form;r.querySelectorAll('.roles a').forEach(function(a){a.addEventListener('click',function(ev){
if(![].some.call(f.elements,changed))return;var w=new URLSearchParams(a.search).get('g')||new URLSearchParams(a.search).get('k');
if(!w)return;ev.preventDefault();var i=document.createElement('input');i.type='hidden';i.name='proceed';i.value=w;f.appendChild(i);f.submit()})})});
// Dropdown with images (mapping badges): show the choice on top and collapse.
document.querySelectorAll('details.dropdown').forEach(function(d){d.addEventListener('change',function(ev){
var l=ev.target.closest('label'),s=d.querySelector('summary');if(!l)return;s.innerHTML='';
[].forEach.call(l.children,function(c){if(c.tagName!='INPUT')s.appendChild(c.cloneNode(true))});d.removeAttribute('open')})});
// Questions before deleting etc. (data-question on a button or form) and the copy button. Here instead of in the HTML,
// so the page can forbid scripts in the HTML completely (Content Security Policy).
document.addEventListener('click',function(ev){var b=ev.target.closest('button[data-question]');
if(b&&!confirm(b.dataset.question)){ev.preventDefault();return}
var k=ev.target.closest('[data-copy]');if(k&&navigator.clipboard)navigator.clipboard.writeText(k.previousElementSibling.textContent)});
document.addEventListener('submit',function(ev){var f=ev.target;if(f.dataset&&f.dataset.question&&!confirm(f.dataset.question))ev.preventDefault()});

// Buttons show that they are working (save, start …) until the next page is there.
document.addEventListener('submit',function(ev){var f=ev.target,b=ev.submitter;setTimeout(function(){if(ev.defaultPrevented)return;
if(!b)b=f.querySelector('button:not([type=button])');if(b&&b.classList.contains('btn'))b.classList.add('working')},0)});
// Side panel: remember collapsed groups (only in this browser).
document.querySelectorAll('details.grp[data-grp]').forEach(function(d){var k='grp-'+d.dataset.grp;
try{if(localStorage.getItem(k)==='fold'&&!d.classList.contains('has-active'))d.removeAttribute('open')}catch(e){}
d.addEventListener('toggle',function(){if(document.documentElement.classList.contains('folded'))return;   // folding opens them all
try{localStorage.setItem(k,d.open?'unfold':'fold')}catch(e){}})});
// Menu folded to icons (from 901 px): the round arrow on its edge folds and unfolds it. The browser remembers it in a
// cookie, so the server sends the next page folded right away (no jump). Folded, every group is open (only icons, no
// titles), the titles leave the Tab order; unfolding closes again what was closed before.
(function(){var b=document.querySelector('[data-fold]'),root=document.documentElement;if(!b)return;
function groups(on){document.querySelectorAll('details.grp').forEach(function(d){var s=d.querySelector('summary');
  if(on){if(!d.open){d.dataset.shut='1';d.open=true}if(s)s.tabIndex=-1}
  else{if(d.dataset.shut){delete d.dataset.shut;d.open=false}if(s)s.removeAttribute('tabindex')}})}
function set(on){root.classList.toggle('folded',on);b.setAttribute('aria-expanded',on?'false':'true');
  b.setAttribute('aria-label',on?TR('Unfold menu'):TR('Fold menu'));groups(on&&wide.matches);
  document.cookie='hb_fold='+(on?'1':'0')+';path=/;max-age=31536000;samesite=lax'+(location.protocol==='https:'?';secure':'')}
b.addEventListener('click',function(){set(!root.classList.contains('folded'))});
var wide=matchMedia('(min-width:901px)');
if(root.classList.contains('folded')&&wide.matches)groups(true);
wide.addEventListener('change',function(){if(root.classList.contains('folded'))groups(wide.matches)});
})();
// Search in lists (Groups → “+”): filters while typing, Enter asks the server.
document.querySelectorAll('input[data-search]').forEach(function(i){var l=document.getElementById(i.dataset.search);if(!l)return;
i.addEventListener('input',function(){var q=i.value.trim().toLowerCase();
l.querySelectorAll('.prow').forEach(function(r){r.hidden=q&&r.dataset.name.indexOf(q)<0})})});
// Esc closes the side panel.
document.addEventListener('keydown',function(ev){var z=document.querySelector('.side_panel .panel-head a.ibtn');
if(ev.key==='Escape'&&z)location.href=z.getAttribute('href')});
// Preview of an announcement (Twitch): replaces {name}, {title}, {game} and {link} while typing. Text only, no HTML.
document.querySelectorAll('textarea[data-preview]').forEach(function(t){var z=document.getElementById(t.dataset.preview);if(!z)return;
var alt={titel:'title',spiel:'game',rang:'rank',stunden:'hours'};   // placeholders from before 1.0.1
t.addEventListener('input',function(){z.textContent=t.value.replace(/\{(\w+)\}/g,function(a,k){k=alt[k]||k;return k in z.dataset?z.dataset[k]:a}).slice(0,1000)})});

// Game servers: wizard for creating and editing (dialog in the middle), groups as chips with search and the question
// when deleting. The data comes as a JSON block from the page (#games-data), questions to the bot go to
// /game-servers/query, saving uses a normal form to /game-servers.
(function(){
var source=document.getElementById('games-data');if(!source)return;
var D=JSON.parse(source.textContent);
var $=function(s){return document.querySelector(s)};
var esc=function(t){return String(t==null?'':t).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
var ic=function(n,k){return '<svg class="i'+(k?' '+k:'')+'" aria-hidden="true"><use href="#i-'+n+'"/></svg>'};
var ADDR=/^[A-Za-z0-9.-]+:\d{1,5}$/,ALL='__all';
var layer=document.createElement('div'),popLayer=document.createElement('div');popLayer.id='pop-layer';
document.body.appendChild(layer);document.body.appendChild(popLayer);

var GAMES={steam:{t:TR('Steam game'),s:TR('Enshrouded, Valheim, Palworld, ARK and others'),a:TR('Player count via the Steam query')},
  minecraft:{t:'Minecraft',s:TR('Java Edition'),a:TR('Player count via the Minecraft status')},
  other:{t:TR('Other game'),s:TR('Without player count'),a:TR('The panel or your script says whether it is running')}};
var HOSTS={kinetic:{t:TR('Kinetic Panel'),ic:'cloud',s:TR('Rented server at Kinetic. Start, restart and stop via the Kinetic API')},
  panel:{t:TR('Own panel'),ic:'server',s:TR('Pterodactyl or Pelican, for example at home. The same API as Kinetic')},
  script:{t:TR('Own script'),ic:'code',s:TR('The bot calls an address when someone starts or stops. For Docker, AMP, Crafty or Home Assistant')},
  status:{t:TR('Status only'),ic:'eye',s:TR('No starting and stopping. The bot only shows whether it is running and how many play')}};
var CH=[['status','Status-Channel',TR('The bot renames it every minute, e.g. “Enshrouded: 3/16”')],
  ['start','Start-Channel',TR('Whoever enters starts the server')],['restart','Restart-channel',TR('Whoever enters restarts the server')],
  ['stop','Stop-channel',TR('Whoever enters stops it, but only when nobody is playing')]];
var STEPS=[TR('Game'),'Hosting',TR('Connection'),'TeamSpeak',TR('Check')];
var PATH={};D.channels.forEach(function(c){PATH[c[0]]=c[1]});
var kineticPanel=function(){return D.panels.find(function(p){return p.kinetic})};
var ownPanels=function(){return D.panels.filter(function(p){return !p.kinetic})};

function bot(data){var b=new URLSearchParams(data);
  return fetch('/game-servers/query',{method:'POST',body:b,credentials:'same-origin'}).then(function(r){return r.json()})
  .catch(function(){return {ok:false,text:TR('No answer from the bot. Please reload the page.')}})}

var w=null,gpop=null;
function blank(){return {mode:'new',old:'',step:0,visited:0,game:null,name:'',host:null,panel:'',sid:'',sidHand:'',address:'',
  checkResult:null,script:{url:'',key:'',saved:false},scriptTest:null,newPanel:null,items:{},
  ch:{status:'new',start:'new',restart:'new',stop:'new'},parent:D.spacer?'spacer':'0',
  groups:D.groups.indexOf('Admin')>=0?['Admin']:[],pause:5,error:''}}
function panelId(){return w.host==='kinetic'?(kineticPanel()||{}).id||'__new':w.panel}

function opt(name,value,title,text,o){o=o||{};
  return '<label class="opt"><input type="radio" name="'+name+'" value="'+esc(value)+'"'+(o.chosen?' checked':'')+(o.off?' disabled':'')+'>'
  +'<span class="opt-k">'+(o.icon?'<span class="oic">'+ic(o.icon)+'</span>':'')+'<span class="ot"><b>'+title+'</b><small>'+text+'</small>'
  +(o.off&&o.reason?'<span class="reason">'+o.reason+'</span>':'')+'</span>'+(o.fold?'<span class="fold">'+o.fold+'</span>':'')+'</span></label>'}

function stepGame(){
  return '<div class="wz-part"><h3>'+TR('Which game runs on it?')+'</h3><p class="note">'+TR('This decides how the bot queries the player count')+'</p>'
  +'<div class="options three">'+Object.keys(GAMES).map(function(k){var v=GAMES[k];return opt('game',k,v.t,v.s+'. '+v.a,{chosen:w.game===k})}).join('')+'</div></div>'
  +'<div class="wz-part"><label class="field"><span>'+TR('Name')+'</span><input type="text" id="wz-name" maxlength="24" value="'+esc(w.name)+'" placeholder="'+TR('e.g. Valheim')+'" autocomplete="off">'
  +'<small>'+TR('That\'s its name in TeamSpeak and here · {n} of 24 characters',{n:'<span data-live="symbol">'+w.name.length+'</span>'})+'</small></label></div>'}

function stepHosting(){
  var k=kineticPanel(),n=ownPanels().length;
  return '<div class="wz-part"><h3>'+TR('Who starts and stops the server?')+'</h3><p class="note">'+TR('With control the bot also creates start and stop channels in TeamSpeak')+'</p>'
  +'<div class="options two-sp">'
  +opt('host','kinetic',HOSTS.kinetic.t+' '+(k?'<span class="pill ok">'+TR('Connected')+'</span>':'<span class="count">'+TR('not connected yet')+'</span>'),HOSTS.kinetic.s,{icon:HOSTS.kinetic.ic,chosen:w.host==='kinetic'})
  +opt('host','panel',HOSTS.panel.t+(n?' <span class="count">'+n+' connected</span>':''),HOSTS.panel.s,{icon:HOSTS.panel.ic,chosen:w.host==='panel'})
  +opt('host','script',HOSTS.script.t,HOSTS.script.s,{icon:HOSTS.script.ic,chosen:w.host==='script'})
  +opt('host','status',HOSTS.status.t,HOSTS.status.s,{icon:HOSTS.status.ic,chosen:w.host==='status',off:w.game==='other',reason:TR('With “Other game” there would be nothing to query then')})
  +'</div></div><p class="hint u-m0">'+TR('Self-hosted? With Pterodactyl or Pelican pick “Own panel”. Without a panel use “Own script” or “Status only”.')+'</p>'}

function newPanelBox(){var np=w.newPanel,kin=w.host==='kinetic';
  return '<div class="box"><div class="fields">'
  +(kin?'':'<label class="field"><span>'+TR('Name')+'</span><input type="text" id="np-name" maxlength="24" value="'+esc(np.name)+'" placeholder="Homelab"></label>')
  +'<label class="field"><span>'+TR('Address')+'</span><input type="text" id="np-url" maxlength="200" value="'+esc(np.url)+'" placeholder="https://panel.example.org"></label>'
  +'<label class="field"><span>'+TR('Key')+'</span><input type="password" id="np-key" maxlength="300" value="'+esc(np.key)+'" placeholder="ptlc_…" autocomplete="off">'
  +'<small>'+TR('In the panel under Account, API Credentials')+'</small></label></div>'
  +'<p class="hint u-m0">'+(kin?TR('You create the key on kineticpanel.net under Account Settings, API credentials.'):
   TR('The bot has to reach the panel. If it isn\'t on your network, the panel needs an https address from outside with a valid certificate, e.g. via a Cloudflare tunnel.'))
  +' '+TR('The page never shows the key again.')+'</p>'
  +(np.error?'<p class="error">'+esc(np.error)+'</p>':'')
  +'<div><button type="button" class="btn primary" data-a="np-connect">'+TR('Connect')+'</button></div></div>'}

function panelChoice(){
  var items=ownPanels(),html='<div class="wz-part"><label class="field"><span>'+TR('Panel')+'</span><select id="wz-panel" class="dd full" aria-label="'+esc(TR('Panel'))+'">'
  +items.map(function(p){return '<option value="'+esc(p.id)+'"'+(w.panel===p.id?' selected':'')+'>'+esc(p.name)+' · '+esc(p.host)+'</option>'}).join('')
  +'<option value="__new"'+(w.panel==='__new'?' selected':'')+'>'+TR('Connect new panel …')+'</option></select>'
  +'<small>'+TR('Connected panels are under Admin → Connection')+'</small></label>';
  if(w.panel==='__new')html+=newPanelBox();
  return html+'</div>'}

function serverList(){
  var id=panelId(),p=D.panels.find(function(x){return x.id===id});if(!p)return '';
  var l=w.items[id];if(!l){l=w.items[id]={loads:true};bot({op:'server_list',panel:id}).then(function(a){w&&(w.items[id]=a.ok?{server:a.server}:{error:a.text});if(a.ok===false)w.sidOpen=true;draw()})}
  var already=function(s){return D.server.some(function(x){return x.control==='panel'&&x.panel===id&&x.panel_server_id===s.id&&x.name!==w.old})};
  var lines=l.loads?'<p class="muted u-m0">'+TR('Loading the servers from the panel …')+'</p>':l.error?'<p class="error">'+esc(l.error)+'</p>':
    !l.server.length?'<p class="muted u-m0">'+TR('There is no server in this account.')+'</p>':
    '<div class="options items">'+l.server.map(function(s){var off=already(s);
      return opt('sid',s.id,esc(s.name),s.ip?esc(s.ip+':'+s.port):TR('No address in the panel'),{off:off,reason:TR('Already added here'),fold:esc(s.id),chosen:w.sid===s.id})}).join('')+'</div>';
  return '<div class="wz-part"><h3>'+(w.host==='kinetic'?TR('Which server from your Kinetic account?'):TR('Which server from “{name}”?',{name:esc(p.name)}))+'</h3>'
  +'<p class="note">'+TR('The list comes straight from the panel. You don\'t have to type the server ID')+'</p>'+lines
  +'<details class="flap"'+(w.sidHand||w.sidOpen?' open':'')+'><summary>'+ic('right')+TR('Enter server ID by hand')+'</summary>'
  +'<div class="box"><label class="field"><span>Server-ID</span><input type="text" id="wz-sid" maxlength="40" value="'+esc(w.sidHand)+'" placeholder="1a2b3c4d">'
  +'<small>'+TR('From the address bar in the panel: …/server/1a2b3c4d')+'</small></label></div></details></div>'}

function scriptPart(){var t=w.scriptTest;
  return '<div class="wz-part"><h3>'+TR('Where does the bot send the commands?')+'</h3>'
  +'<p class="note">'+TR('When starting, restarting and stopping, the bot sends a request to this address. Your script decides what happens then')+'</p>'
  +'<div class="fields"><label class="field"><span>'+TR('Address')+'</span><input type="text" id="sk-url" maxlength="200" value="'+esc(w.script.url)+'" placeholder="https://homelab.example.org/ts-bot"></label>'
  +'<label class="field"><span>'+TR('Key')+'</span><input type="password" id="sk-key" maxlength="200" value="'+esc(w.script.key)+'" autocomplete="off" placeholder="'+(w.script.saved?TR('Saved. Leave empty to keep it'):TR('You make it up'))+'">'
  +'<small>'+TR('Your script checks it. The page never shows it again')+'</small></label></div>'
  +'<pre class="code"><b>POST</b> '+esc(w.script.url||'https://homelab.example.org/ts-bot')+'\nAuthorization: Bearer ••••••••\n{"action": "start", "server": "'+esc(w.name||'Valheim')+'"}\n\n'
  +'<b>action</b> '+TR('start, restart, stop or status')+'\n'+'<b>'+TR('Answer')+'</b> '+TR('on status: {"running": true}')+'</pre>'
  +'<div class="wz-line u-ai-center"><button type="button" class="btn" data-a="sk-test">'+ic('send')+TR('Send “status” request')+'</button>'
  +'<span class="result '+(t?(t.ok?'good':'bad'):'')+'">'+(t?ic(t.ok?'tick':'x')+esc(t.text):'')+'</span></div></div>'}

function addressPart(){if(w.game==='other')return '';var p=w.checkResult,required=w.host==='status';
  return '<div class="wz-part"><h3>'+TR('Where does the bot query the player count?')+'</h3>'
  +'<div class="wz-line"><label class="field"><span>'+TR('Address with query port')+(required?'':' <span class="dim">('+TR('optional')+')</span>')+'</span>'
  +'<input type="text" id="wz-addr" maxlength="100" value="'+esc(w.address)+'" placeholder="'+(w.game==='minecraft'?'203.0.113.10:25565':'203.0.113.10:15637')+'">'
  +'<small>'+(w.game==='minecraft'?TR('For Minecraft the same port as for playing, usually 25565'):TR('For Steam games usually the game port plus 1. In the panel under Network'))+(w.suggestion?' '+TR('· suggested by the panel'):'')+'</small></label>'
  +'<button type="button" class="btn" data-a="check">'+TR('Check')+'</button></div>'
  +'<span id="wz-addr-result" class="result '+(p?(p.ok?'good':'bad'):'')+'" aria-live="polite">'+(p?ic(p.ok?'tick':'x')+esc(p.text):'')+'</span>'
  +(w.host!=='kinetic'?'<p class="hint u-m0">'+TR('If the server runs at your home and the bot somewhere else, the query port has to be reachable from outside (UDP for Steam games). On the same network the internal address is enough.')+'</p>':'')+'</div>'}

function stepConnection(){var html='';
  if(w.host==='panel')html+=panelChoice();
  if(w.host==='kinetic'&&!kineticPanel())html+='<div class="wz-part"><h3>'+TR('Connect Kinetic')+'</h3>'+newPanelBox()+'</div>';
  else if(w.host==='kinetic'||(w.host==='panel'&&w.panel!=='__new'&&w.panel))html+=serverList();
  if(w.host==='script')html+=scriptPart();
  if(html&&w.game!=='other')html+='<hr class="wz-separator">';
  return html+addressPart()}

var withControl=function(){return w.host!=='status'};
var chActive=function(k){return k==='status'||withControl()};
function tsTree(){var n=w.name||TR('New server'),z=[];
  if(D.spacer)z.push('<div class="ts-z spacer">'+esc(D.spacer_name)+'</div>');
  D.server.forEach(function(s){if(s.name===w.old||!s.title)return;z.push('<div class="ts-z e1">'+ic('mic','ci')+'<span class="nm">'+esc(s.title)+'</span></div>')});
  var title={status:TR('⚪ {name}: checking',{name:n}),start:TR('▶ Start {name}',{name:n}),restart:TR('🔄 Restart {name}',{name:n}),stop:TR('⏹ Stop {name}',{name:n})},hasStatus=w.ch.status!=='0';
  CH.forEach(function(c){var k=c[0];if(!chActive(k)||w.ch[k]==='0')return;var isNew=w.ch[k]==='new';
    var name=isNew?title[k]:(PATH[w.ch[k]]||'').split('/').pop();
    z.push('<div class="ts-z '+(k==='status'||!hasStatus?'e1':'e2')+' '+(isNew?'new':'here')+'">'+ic('mic','ci')+'<span class="nm">'+esc(name)+'</span><span class="tg">'+(isNew?'new':'')+'</span></div>')});
  return '<div class="ts-tree" aria-label="'+TR('Preview in TeamSpeak')+'"><div class="headline">'+ic('eye')+TR('This is how it will look in TeamSpeak')+'</div>'+z.join('')+'</div>'}

function gName(g){return g===ALL?TR('Everyone on the server'):g}
function groupsText(){return !w.groups.length?TR('Nobody, only via the website'):w.groups.map(gName).join(', ')}
function groupsHint(){if(!w.groups.length)return TR('No group yet. Then only those with the right on the website start it');
  if(w.groups.indexOf(ALL)>=0)return TR('Everyone who enters the start channel starts the server');
  return TR('Only these groups start it via the start channel. On the website the account permissions apply')}
function groupsChips(){return w.groups.map(function(g){return '<span class="gchip'+(g===ALL?' everyone':'')+'">'+esc(gName(g))
  +'<button type="button" class="gchip-x" data-gr-gone="'+esc(g)+'" aria-label="'+esc(TR('Remove {name}',{name:gName(g)}))+'">'+ic('x')+'</button></span>'}).join('')
  +'<button type="button" class="gchip-plus" data-a="gr-plus" aria-haspopup="listbox" aria-expanded="'+(gpop?'true':'false')+'">'+ic('plus')+(w.groups.length?TR('Group'):TR('Add group'))+'</button>'}

function stepTeamspeak(){
  var opts=function(k){var l=[['new',TR('Create new')],['0',TR('None')]].concat(D.channels);var value=chActive(k)?w.ch[k]:'0';
    return l.map(function(o){return '<option value="'+esc(o[0])+'"'+(value===o[0]?' selected':'')+'>'+esc(o[1])+'</option>'}).join('')};
  var lines=CH.map(function(c){var a=chActive(c[0]);return '<div class="ch-z'+(a?'':' off')+'"><div><b>'+c[1]+'</b><small>'+(a?c[2]:TR('Only exists with control'))+'</small></div>'
    +'<select class="dd full" data-ch="'+c[0]+'" aria-label="'+c[1]+'"'+(a?'':' disabled')+'>'+opts(c[0])+'</select></div>'}).join('');
  var parent=(D.spacer?[['spacer',TR('Under the spacer “{name}” (top level)',{name:D.spacer_name})]]:[]).concat([['0',TR('Top level')]],D.channels);
  var left='<div class="wz-part"><h3>'+TR('Channels in TeamSpeak')+'</h3><div class="ch-list">'+lines+'</div>'
  +'<label class="field"><span>'+TR('Located under')+'</span><select id="wz-parent" class="dd full" aria-label="'+esc(TR('Located under'))+'">'+parent.map(function(o){return '<option value="'+esc(o[0])+'"'+(w.parent===o[0]?' selected':'')+'>'+esc(o[1])+'</option>'}).join('')+'</select>'
  +'<small>'+TR('New channels are created there, the bot moves existing ones there')+'</small></label></div>';
  if(withControl())left+='<hr class="wz-separator"><div class="wz-part"><h3>'+TR('Start via TeamSpeak')+'</h3><div class="start-row">'
  +'<div class="field"><span id="gr-l">'+TR('Who may start via TeamSpeak')+'</span><div class="gr-chips" id="gr-chips" role="group" aria-labelledby="gr-l">'+groupsChips()+'</div>'
  +'<small id="gr-hint">'+esc(groupsHint())+'</small></div>'
  +'<label class="field"><span>'+TR('Pause after a start')+'</span><input type="number" id="wz-pause" min="0" step="1" value="'+esc(w.pause)+'"><small>'+TR('Minutes until the next start')+'</small></label></div></div>';
  return '<div class="ts-grid"><div class="ts-left">'+left+'</div><div class="ts-right">'+tsTree()+'</div></div>'}

function controlText(){
  if(w.host==='kinetic'||w.host==='panel'){var p=D.panels.find(function(x){return x.id===panelId()}),l=w.items[panelId()]||{};
    var s=(l.server||[]).find(function(x){return x.id===w.sid});
    return [HOSTS[w.host].t+(w.host==='panel'&&p?' · '+p.name:''),s?s.name+' · '+s.id:'Server-ID '+(w.sid||w.sidHand)]}
  if(w.host==='script')return [TR('Own script'),w.script.url];
  return [TR('Status only'),TR('No starting and stopping')]}
var newChannels=function(){return CH.filter(function(c){return chActive(c[0])&&w.ch[c[0]]==='new'}).length};
function checkStep(){var st=controlText(),n=newChannels(),p=w.checkResult,checks=[];
  var entry=function(t,value,small,s){return '<div><dt>'+t+'</dt><dd>'+value+(small?'<small>'+small+'</small>':'')+'</dd><button type="button" class="change" data-geh="'+s+'">'+TR('Change')+'</button></div>'};
  if(w.game!=='other'&&w.address)checks.push(p&&p.ok?['',TR('Server answers at {address}',{address:w.address})]:['opened',TR('Address not checked yet. After creating, the bot asks every minute')]);
  if(w.host==='script')checks.push(w.scriptTest&&w.scriptTest.ok?['',TR('Your script answers')]:['opened',TR('Script not tested yet')]);
  var nested=w.parent==='spacer'?D.spacer_name:w.parent==='0'?TR('top level'):PATH[w.parent]||'';
  return '<div class="wz-part"><h3>'+TR('All correct?')+'</h3><dl class="summ u-m0">'
  +entry(TR('Name'),esc(w.name),'',0)+entry(TR('Game'),GAMES[w.game].t,GAMES[w.game].a,0)+entry(TR('Control'),esc(st[0]),esc(st[1]),1)
  +(w.game!=='other'?entry(TR('Player count'),w.address?esc(w.address):'<span class="muted">'+TR('No address')+'</span>',w.address?'':TR('Status then only comes from the panel'),2):'')
  +entry('Channels',n?TR('{n} new under “{where}”',{n:n,where:esc(nested)}):TR('No new ones'),'',3)
  +(withControl()?entry(TR('Start via TS'),esc(groupsText()),TR('Then a {n} minute pause',{n:esc(w.pause)}),3):'')
  +'</dl></div>'+(checks.length?'<ul class="checklist">'+checks.map(function(c){return '<li class="'+c[0]+'">'+ic(c[0]?'info':'tick')+esc(c[1])+'</li>'}).join('')+'</ul>':'')}

var RENDER=[stepGame,stepHosting,stepConnection,stepTeamspeak,checkStep];

function missing(i){
  if(i===0){if(!w.game)return TR('Please choose a game');if(!w.name.trim())return TR('Please enter a name');
    var n=w.name.trim().toLowerCase();if(D.server.some(function(s){return s.name.toLowerCase()===n&&s.name!==w.old}))return TR('A game server “{name}” already exists',{name:w.name.trim()})}
  if(i===1&&!w.host)return TR('Please choose who controls the server');
  if(i===2){
    if(w.host==='kinetic'||w.host==='panel'){if(panelId()==='__new'||!panelId())return TR('Connect the panel first');
      if(!w.sid&&!/^[A-Za-z0-9_-]{1,40}$/.test(w.sidHand.trim()))return TR('Please choose a server from the list')}
    if(w.host==='script'){if(!/^https:\/\/\S{4,}$/i.test(w.script.url))return TR('The script address has to start with https://');
      if(!w.script.key&&!w.script.saved)return TR('Please enter the key for the script')}
    if(w.host==='status'&&w.game!=='other'&&!w.address.trim())return TR('Without a panel the bot needs the address, otherwise it sees nothing');
    if(w.game!=='other'&&w.address.trim()&&!ADDR.test(w.address.trim()))return TR('Please write the address as IP:port, e.g. 203.0.113.10:15637')}
  return ''}

function launch(data){w=data;
  layer.innerHTML='<div class="scrim" data-a="fold"></div><aside class="dialog wz" role="dialog" aria-modal="true" aria-labelledby="wz-title">'
  +'<div class="panel-head"><div class="top"><h2 id="wz-title">'+(w.mode==='new'?TR('New game server'):TR('Edit {name}',{name:esc(w.old)}))+'</h2>'
  +'<button type="button" class="ibtn" data-a="fold" aria-label="'+TR('Close')+'">'+ic('x')+'</button></div>'
  +(w.mode==='new'?'<ol class="steps" id="wz-steps"></ol>':'<div class="seg" role="tablist" id="wz-tabs"></div>')+'</div>'
  +'<div class="wz-body" id="wz-body"></div><div class="footer wz-footer" id="wz-footer"></div></aside>';
  draw(true)}

function draw(focus){if(!w)return;popClose(false);
  var body=$('#wz-body'),top=body.scrollTop;
  if(w.mode==='new')$('#wz-steps').innerHTML=STEPS.map(function(t,i){
    var kl=i===w.step?'on':(i<w.visited||i<w.step)?'done':'',content='<span>'+(kl==='done'?ic('tick'):i+1)+'</span><span class="lb">'+t+'</span>';
    return '<li class="'+kl+'">'+(kl==='done'?'<button type="button" data-geh="'+i+'" aria-label="'+TR('Back to {step}',{step:t})+'">'+content+'</button>':content)+'</li>'}).join('');
  else $('#wz-tabs').innerHTML=STEPS.slice(0,4).map(function(t,i){return '<button type="button" role="tab" data-geh="'+i+'"'+(i===w.step?' aria-current="page" aria-selected="true"':'')+'>'+t+'</button>'}).join('');
  body.innerHTML=RENDER[w.step]();body.scrollTop=focus?0:top;drawFooter();
  if(focus){var f=body.querySelector('input:checked:not([disabled]),input[type=text]');f&&f.focus({preventScroll:true})}}

function drawFooter(){var f=missing(w.step),last=w.step===STEPS.length-1,feh=w.error?'<span class="error u-as-center">'+esc(w.error)+'</span>':'';
  $('#wz-footer').innerHTML=w.mode==='new'
    ?(w.step>0?'<button type="button" class="btn left" data-a="back">'+TR('Back')+'</button>':'<button type="button" class="btn left" data-a="fold">'+TR('Cancel')+'</button>')
     +feh+'<button type="button" class="btn primary" data-a="'+(last?'create':'proceed')+'"'+(f?' aria-disabled="true"':'')+'>'+(last?TR('Create game server'):TR('Next'))+'</button>'
    :'<button type="button" class="btn left" data-a="fold">'+TR('Cancel')+'</button>'+feh+'<button type="button" class="btn primary" data-a="save">'+TR('Save changes')+'</button>'}

function fold(){popClose(false);w=null;layer.innerHTML=''}
function proceed(){var f=missing(w.step);if(f){w.error=f;drawFooter();return}
  w.error='';w.step++;w.visited=Math.max(w.visited,w.step);draw(true)}

function submit(){
  for(var i=0;i<3;i++){var f=missing(i);if(f){w.step=i;w.error=f;draw(true);return}}
  var values=[['op','save'],['old',w.old],['name',w.name.trim()],['game',w.game],['address',w.game==='other'?'':w.address.trim()],
    ['control',w.host==='kinetic'?'panel':w.host],['panel',w.host==='kinetic'||w.host==='panel'?panelId():''],['panel_server_id',w.sid||w.sidHand.trim()],
    ['script_url',w.host==='script'?w.script.url.trim():''],['script_key',w.host==='script'?w.script.key:''],
    ['start_all',w.groups.indexOf(ALL)>=0?'1':''],['lock_minutes',String(w.pause)],['parent',w.parent]];
  w.groups.forEach(function(g){if(g!==ALL)values.push(['allowed_groups',g])});
  CH.forEach(function(c){values.push([c[0]+'_channel_id',chActive(c[0])?w.ch[c[0]]:'0'])});
  var form=document.createElement('form');form.method='post';form.action='/game-servers';form.hidden=true;
  values.forEach(function(p){var i=document.createElement('input');i.type='hidden';i.name=p[0];i.value=p[1];form.appendChild(i)});
  document.body.appendChild(form);var k=$('#wz-footer .btn.primary');k&&k.classList.add('working');form.submit()}

function edit(name){var s=D.server.find(function(x){return x.name===name});if(!s)return;
  var kp=s.control==='panel'&&(D.panels.find(function(p){return p.id===s.panel})||{}).kinetic;
  var d=blank();Object.assign(d,{mode:'edit',old:s.name,visited:4,game:s.game,name:s.name,host:s.control==='panel'?(kp?'kinetic':'panel'):s.control,
    panel:s.control==='panel'&&!kp?s.panel:'',sid:s.panel_server_id,address:s.address,script:{url:s.script_url,key:'',saved:s.script_key},
    ch:Object.assign({},s.ch),parent:s.parent,groups:s.start_all?[ALL]:s.groups.slice(),pause:s.pause});
  if(d.host==='panel'&&!d.panel)d.panel=(ownPanels()[0]||{id:'__new'}).id;launch(d)}

/* Group search: own layer above the dialog, stays inside the dialog and opens towards where there is more room */
function refreshGroups(){var c=$('#gr-chips');if(c)c.innerHTML=groupsChips();var h=$('#gr-hint');if(h)h.textContent=groupsHint();if(gpop){drawPop();popSituation()}}
function popHits(){var such=gpop.such.trim().toLowerCase(),free=function(g){return w.groups.indexOf(g)<0&&(!such||gName(g).toLowerCase().indexOf(such)>=0)};
  return {everyone:w.groups.indexOf(ALL)<0&&free(ALL)?[ALL]:[],groups:D.groups.filter(free),ranks:D.ranks.filter(free)}}
function drawPop(){var t=popHits(),flat=t.everyone.concat(t.groups,t.ranks),n=0;gpop.active=Math.min(gpop.active,Math.max(0,flat.length-1));
  var line=function(g){var i=n++;return '<button type="button" role="option" class="gp-z'+(i===gpop.active?' on':'')+(g===ALL?' everyone':'')+'" data-gr-add="'+esc(g)+'" id="gp-'+i+'"'+(i===gpop.active?' aria-selected="true"':'')+'>'
    +(g===ALL?ic('crowd'):'')+'<span>'+esc(gName(g))+'</span>'+(g===ALL?'<small>'+TR('without restriction')+'</small>':'')+'</button>'};
  var part=function(title,l){return l.length?(title?'<div class="gp-title">'+title+'</div>':'')+l.map(line).join(''):''};
  var l=$('#gp-list');if(!l)return;
  l.innerHTML=flat.length?part('',t.everyone)+part(TR('Groups'),t.groups)+part(TR('Ranks'),t.ranks):'<p class="gp-empty">'+(gpop.such?TR('No group matching “{name}”',{name:esc(gpop.such)}):TR('All groups are already picked'))+'</p>';
  var a=document.getElementById('gp-'+gpop.active);a&&a.scrollIntoView({block:'nearest'});$('#gp-such').setAttribute('aria-activedescendant',flat.length?'gp-'+gpop.active:'')}
function popOpen(){gpop={such:'',active:0};
  popLayer.innerHTML='<div class="gpop" id="gpop" role="dialog" aria-label="'+TR('Add group')+'"><label class="search">'+ic('search')
  +'<input type="search" id="gp-such" placeholder="'+TR('Search group')+'" autocomplete="off" role="combobox" aria-expanded="true" aria-controls="gp-list"></label>'
  +'<div class="gp-list" id="gp-list" role="listbox" aria-label="'+TR('Groups')+'"></div></div>';
  drawPop();popSituation();var p=$('.gchip-plus');p&&p.setAttribute('aria-expanded','true');$('#gp-such').focus()}
function popSituation(){var button=$('.gchip-plus'),pop=$('#gpop');if(!button||!pop)return;
  var r=button.getBoundingClientRect(),b=pop.offsetWidth,dlg=($('.dialog.wz')||document.body).getBoundingClientRect(),border=8,head=pop.querySelector('.search').offsetHeight+10,needed=head+264;
  var bottom=Math.min(dlg.bottom,innerHeight)-border-(r.bottom+4),top=r.top-4-(Math.max(dlg.top,0)+border),toBottom=bottom>=needed||bottom>=top;
  pop.querySelector('.gp-list').style.maxHeight=Math.max(96,Math.min(264,(toBottom?bottom:top)-head))+'px';
  pop.style.top=toBottom?(r.bottom+4)+'px':'auto';pop.style.bottom=toBottom?'auto':(innerHeight-r.top+4)+'px';
  pop.style.left=Math.max(dlg.left+border,Math.min(r.left,dlg.right-b-border))+'px'}
function popClose(focus){if(!gpop)return;gpop=null;popLayer.innerHTML='';var p=$('.gchip-plus');if(p){p.setAttribute('aria-expanded','false');focus&&p.focus()}}
function addGroup(g){if(g===ALL){w.groups=[ALL];refreshGroups();popClose(true);return}
  w.groups=w.groups.filter(function(x){return x!==ALL}).concat(g);gpop.such='';var s=$('#gp-such');if(s){s.value='';s.focus()}refreshGroups()}

/* Question when deleting: with a switch for the channels, so an own dialog instead of confirm() */
function removeServer(name){
  layer.innerHTML='<div class="scrim" data-a="fold"></div><div class="question" role="alertdialog" aria-modal="true" aria-labelledby="fr-t">'
  +'<h2 id="fr-t">'+TR('Delete {name}?',{name:esc(name)})+'</h2><p>'+TR('The bot stops querying it. Nothing changes on the game server itself.')+'</p>'
  +'<form method="post" action="/game-servers" id="fr-form"><input type="hidden" name="op" value="delete"><input type="hidden" name="old" value="'+esc(name)+'">'
  +'<label class="toggle_switch"><input type="checkbox" name="delete_channels" value="1"><span class="track"></span><span>'+TR('Also delete its channels in TeamSpeak')+'</span></label>'
  +'<div class="footer"><button type="button" class="btn" data-a="fold">'+TR('Cancel')+'</button><button class="btn danger">'+TR('Delete')+'</button></div></form></div>';
  $('#fr-form .btn.danger').focus()}

document.addEventListener('click',function(ev){var t=ev.target;
  if(gpop&&!t.closest('#gpop,.gchip-plus,.gchip-x'))popClose(false);
  var a=t.closest('[data-wizard]');if(a){ev.preventDefault();var m=a.closest('details');m&&m.removeAttribute('open');
    a.dataset.wizard==='new'?launch(blank()):edit(a.dataset.name);return}
  var l=t.closest('[data-delete]');if(l){var m2=l.closest('details');m2&&m2.removeAttribute('open');removeServer(l.dataset.delete);return}
  if(!w&&!t.closest('[data-a="fold"]'))return;
  var gone=t.closest('[data-gr-gone]');if(gone){w.groups=w.groups.filter(function(x){return x!==gone.dataset.grGone});refreshGroups();var p=$('.gchip-x')||$('.gchip-plus');p&&p.focus();return}
  var add=t.closest('[data-gr-add]');if(add){addGroup(add.dataset.grAdd);return}
  var geh=t.closest('[data-geh]');if(geh){w.step=+geh.dataset.geh;w.error='';draw(true);return}
  var el=t.closest('[data-a]');if(!el)return;var op=el.dataset.a;
  if(op==='fold')fold();else if(op==='proceed')proceed();else if(op==='back'){w.error='';w.step--;draw(true)}
  else if(op==='create'||op==='save')submit();
  else if(op==='gr-plus')gpop?popClose(true):popOpen();
  else if(op==='check'){var addr=w.address.trim();if(!ADDR.test(addr)){w.checkResult={ok:false,text:TR('Please write it as IP:port, e.g. 203.0.113.10:15637')};draw();return}
    el.classList.add('working');bot({op:'address',game:w.game,address:addr}).then(function(r){if(!w)return;if(r.address){w.address=r.address;addr=r.address}w.checkResult={ok:r.ok,text:r.text,address:addr};draw()})}
  else if(op==='sk-test'){el.classList.add('working');bot({op:'script',script_url:w.script.url.trim(),script_key:w.script.key,old:w.old,name:w.name}).then(function(r){if(!w)return;w.scriptTest=r;draw()})}
  else if(op==='np-connect'){var np=w.newPanel;el.classList.add('working');
    bot({op:'panel_new',name:w.host==='kinetic'?'Kinetic':np.name,api_url:np.url,api_key:np.key}).then(function(r){if(!w)return;
      if(!r.ok){np.error=r.text;draw();return}
      D.panels.push(r.panel);w.items[r.panel.id]={server:r.server};if(w.host==='panel')w.panel=r.panel.id;w.newPanel=null;w.sid='';draw()})}});

document.addEventListener('change',function(ev){if(!w)return;var t=ev.target;
  if(t.name==='game'){w.game=t.value;if(w.game==='other'&&w.host==='status')w.host=null;w.checkResult=null}
  else if(t.name==='host'){w.host=t.value;w.sid='';w.checkResult=null;
    if(w.host==='panel'&&!w.panel)w.panel=(ownPanels()[0]||{id:'__new'}).id;
    if((w.host==='panel'&&w.panel==='__new')||(w.host==='kinetic'&&!kineticPanel()))w.newPanel={name:'',url:w.host==='kinetic'?'https://kineticpanel.net':'',key:'',error:''}}
  else if(t.name==='sid'){w.sid=t.value;w.sidHand='';var l=w.items[panelId()]||{},s=(l.server||[]).find(function(x){return x.id===w.sid});
    if(s&&s.ip&&s.port&&w.game!=='other'){w.address=s.ip+':'+(w.game==='steam'?s.port+1:s.port);w.suggestion=true;w.checkResult=null}}
  else if(t.id==='wz-panel'){w.panel=t.value;w.sid='';if(t.value==='__new')w.newPanel={name:'',url:'',key:'',error:''}}
  else if(t.dataset.ch)w.ch[t.dataset.ch]=t.value;
  else if(t.id==='wz-parent')w.parent=t.value;
  else return;
  w.error='';draw()});

document.addEventListener('input',function(ev){if(!w)return;var t=ev.target,v=t.value;
  if(t.id==='wz-name'){w.name=v;var z=$('[data-live=symbol]');if(z)z.textContent=v.length}
  else if(t.id==='wz-addr'){w.address=v;w.checkResult=null;w.suggestion=false;var e=$('#wz-addr-result');if(e){e.className='result';e.innerHTML=''}}
  else if(t.id==='wz-sid'){w.sidHand=v;if(v){w.sid='';document.querySelectorAll('input[name=sid]').forEach(function(r){r.checked=false})}}
  else if(t.id==='wz-pause')w.pause=Math.max(0,parseInt(v,10)||0);
  else if(t.id==='sk-url'){w.script.url=v;w.scriptTest=null}
  else if(t.id==='sk-key')w.script.key=v;
  else if(t.id==='gp-such'&&gpop){gpop.such=v;gpop.active=0;drawPop();return}
  else if(/^np-/.test(t.id)&&w.newPanel)w.newPanel[{'np-name':'name','np-url':'url','np-key':'key'}[t.id]]=v;
  else return;
  w.error='';drawFooter()});

document.addEventListener('keydown',function(ev){
  if(gpop&&ev.target.id==='gp-such'){var k=[].slice.call(document.querySelectorAll('#gp-list [data-gr-add]'));
    if(ev.key==='ArrowDown'||ev.key==='ArrowUp'){ev.preventDefault();gpop.active=(gpop.active+(ev.key==='ArrowDown'?1:-1)+k.length)%Math.max(1,k.length);drawPop();return}
    if(ev.key==='Enter'){ev.preventDefault();var b=k[gpop.active];b&&addGroup(b.dataset.grAdd);return}
    if(ev.key==='Escape'){ev.preventDefault();popClose(true);return}}
  if(ev.key==='Escape'&&gpop){popClose(true);return}
  // Esc in an open dropdown closes only the dropdown (its own handler), not the whole wizard
  if(ev.key==='Escape'&&layer.innerHTML&&!(ev.target.closest&&ev.target.closest('.dd-k.opened,details.dropdown[open]'))){fold();return}
  if(ev.key==='Enter'&&w&&w.mode==='new'&&ev.target.matches('.wz input[type=text],.wz input[type=number]')){ev.preventDefault();proceed()}});
document.addEventListener('scroll',function(){if(gpop)popSituation()},true);
addEventListener('resize',function(){if(gpop)popSituation()});
})();

// ---- Building blocks ----
// Dropdown: <select class=dd> gets its own button with a list (fixed width, long entries end with …). The real field
// stays below and is submitted. Keys like a listbox: arrows, Home/End, Enter, Esc, Tab, a letter jumps to the next entry
// starting with it. More than 10 entries get a search field. The list opens upwards (or to the left) when there is no
// room, and gets shorter with a scrollbar when it fits nowhere, so the last entry is never cut off.
(function(){
var ARROW='<svg class="i" viewBox="0 0 24 24"><path d="M6.5 9.5L12 15l5.5-5.5"/></svg>',
    TICK='<svg class="i" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>',
    LOUPE='<svg class="i" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.4-4.4"/></svg>',
    SEARCH_FROM=11,typed='',typedAt=0;
function text(s){var o=s.options[s.selectedIndex];return o?o.textContent:''}
function esc(t){return String(t).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function items(l){return [].slice.call(l.querySelectorAll('button[role=option]')).filter(function(b){return !b.hidden})}
// Room inside the viewport and inside the nearest box that cuts off its content (drawer, dialog).
function room(k){var top=0,bottom=innerHeight,left=0,right=innerWidth,p=k.parentElement;
  for(;p&&p!==document.body;p=p.parentElement){var cs=getComputedStyle(p);
    if(cs.overflowY!=='visible'||cs.overflowX!=='visible'){var r=p.getBoundingClientRect();
      top=Math.max(top,r.top);bottom=Math.min(bottom,r.bottom);left=Math.max(left,r.left);right=Math.min(right,r.right);break}}
  return {top:top,bottom:bottom,left:left,right:right}}
function place(k,l,trigger){var b=(trigger||k.querySelector('.dd-button')).getBoundingClientRect(),a=room(k),edge=8,gap=8;
  l.classList.remove('up','left');l.style.maxHeight='';
  var want=Math.min(320,l.scrollHeight),below=a.bottom-edge-(b.bottom+gap),above=b.top-gap-(a.top+edge),up=below<want&&above>below;
  l.classList.toggle('up',up);l.style.maxHeight=Math.max(120,Math.min(320,up?above:below))+'px';
  if(l.getBoundingClientRect().right>a.right-edge)l.classList.add('left')}
function fold(k,focus){if(!k)return;k.classList.remove('opened');var l=k.querySelector('.dd-list');if(l)l.remove();
  var b=k.querySelector('.dd-button');b.setAttribute('aria-expanded','false');if(focus)b.focus()}
function filter(l,q){q=q.trim().toLowerCase();var n=0;
  [].forEach.call(l.querySelectorAll('button[role=option]'),function(b){var hit=!q||b.textContent.toLowerCase().indexOf(q)>=0;b.hidden=!hit;if(hit)n++});
  l.querySelector('.dd-none').hidden=n>0}
function unfold(k){document.querySelectorAll('.dd-k.opened').forEach(function(x){fold(x)});var s=k.querySelector('select'),
  l=document.createElement('div'),n=0;l.className='dd-list';
  var list=document.createElement('div');list.setAttribute('role','listbox');list.className='dd-options';
  [].forEach.call(s.options,function(o,i){if(o.disabled||o.hidden)return;n++;var b=document.createElement('button');b.type='button';
    b.setAttribute('role','option');b.setAttribute('aria-selected',i===s.selectedIndex?'true':'false');b.dataset.i=i;
    b.innerHTML=TICK+'<span>'+esc(o.textContent)+'</span>';list.appendChild(b)});
  if(n>=SEARCH_FROM){var f=document.createElement('div');f.className='search dd-search';
    f.innerHTML=LOUPE+'<input type="search" autocomplete="off" placeholder="'+esc(TR('Search'))+'" aria-label="'+esc(TR('Search'))+'">';
    l.appendChild(f);var none=document.createElement('p');none.className='dd-none';none.hidden=true;none.textContent=TR('Nothing found');
    list.appendChild(none)}
  l.appendChild(list);k.appendChild(l);k.classList.add('opened');k.querySelector('.dd-button').setAttribute('aria-expanded','true');
  place(k,l);var c=l.querySelector('[aria-selected=true]')||l.querySelector('button[role=option]');
  if(c){c.focus();c.scrollIntoView({block:'nearest'})}}
function choose(k,i){var s=k.querySelector('select');s.selectedIndex=+i;k.querySelector('.dd-button span').textContent=text(s);
  s.dispatchEvent(new Event('change',{bubbles:true}));fold(k,true)}
function enhance(s){if(s.closest('.dd-k'))return;var k=document.createElement('span');
  k.className='dd-k'+(s.classList.contains('s')?' s':'')+(s.classList.contains('l')?' l':'')+(s.classList.contains('full')?' full':'');
  s.parentNode.insertBefore(k,s);k.appendChild(s);s.tabIndex=-1;s.setAttribute('aria-hidden','true');
  var b=document.createElement('button');b.type='button';b.className='dd-button';b.setAttribute('aria-haspopup','listbox');
  b.setAttribute('aria-expanded','false');if(s.getAttribute('aria-label'))b.setAttribute('aria-label',s.getAttribute('aria-label'));
  b.disabled=s.disabled;b.innerHTML='<span>'+esc(text(s))+'</span>'+ARROW;k.appendChild(b);
  s.addEventListener('change',function(){b.querySelector('span').textContent=text(s)})}
document.querySelectorAll('select.dd').forEach(enhance);
// Dropdowns that scripts draw later (wizard steps) get the same button.
new MutationObserver(function(){document.querySelectorAll('select.dd').forEach(enhance)}).observe(document.body,{childList:true,subtree:true});
document.addEventListener('click',function(ev){var b=ev.target.closest('.dd-button'),o=ev.target.closest('.dd-list button[role=option]');
  if(o){choose(o.closest('.dd-k'),o.dataset.i);return}
  if(ev.target.closest('.dd-search'))return;
  if(b){var k=b.closest('.dd-k');k.classList.contains('opened')?fold(k,true):unfold(k);return}
  document.querySelectorAll('.dd-k.opened').forEach(function(x){fold(x)})});
document.addEventListener('input',function(ev){var f=ev.target.closest&&ev.target.closest('.dd-list .dd-search');if(f)filter(f.closest('.dd-list'),ev.target.value)});
addEventListener('resize',function(){var k=document.querySelector('.dd-k.opened');if(k)place(k,k.querySelector('.dd-list'))});
document.addEventListener('keydown',function(ev){var t=ev.target,k=t.closest&&t.closest('.dd-k');if(!k)return;
  if(t.classList.contains('dd-button')&&(ev.key==='ArrowDown'||ev.key==='ArrowUp')){ev.preventDefault();unfold(k);return}
  var l=k.querySelector('.dd-list');if(!l)return;var bs=items(l),i=bs.indexOf(t),inSearch=t.type==='search',q=l.querySelector('.dd-search input');
  var go=function(j){if(bs.length){ev.preventDefault();bs[Math.max(0,Math.min(bs.length-1,j))].focus()}};
  if(ev.key==='ArrowDown')go(inSearch?0:i+1);
  else if(ev.key==='ArrowUp'){if(i===0&&q){ev.preventDefault();q.focus()}else go(i-1)}
  else if(ev.key==='Home'&&!inSearch)go(0);
  else if(ev.key==='End'&&!inSearch)go(bs.length-1);
  else if(ev.key==='Enter'&&inSearch){ev.preventDefault();if(bs[0])choose(k,bs[0].dataset.i)}
  else if(ev.key==='Escape'){ev.preventDefault();fold(k,true)}
  else if(ev.key==='Tab')fold(k);
  else if(!inSearch&&ev.key.length===1&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey){
    if(q){q.focus();return}                       // with a search field the letter goes there
    var now=Date.now();typed=(now-typedAt>600?'':typed)+ev.key.toLowerCase();typedAt=now;
    var start=typed.length===1?i+1:i,hit=null;
    for(var n=0;n<bs.length&&!hit;n++){var c=bs[(start+n)%bs.length];if(c.textContent.trim().toLowerCase().indexOf(typed)===0)hit=c}
    if(hit){ev.preventDefault();hit.focus()}}});

// The picker with pictures (<details class=dropdown> with radio buttons, e.g. rank badges) works without script; with it
// it behaves like the dropdowns above: opens where there is room, a search field from 11 entries, Esc closes.
document.addEventListener('toggle',function(ev){var d=ev.target;if(!d.matches||!d.matches('details.dropdown'))return;
  var l=d.querySelector('.items');if(!d.open||!l)return;
  var labels=l.querySelectorAll('label');
  if(labels.length>=SEARCH_FROM&&!l.querySelector('.dd-search')){var f=document.createElement('div');f.className='search dd-search';
    f.innerHTML=LOUPE+'<input type="search" autocomplete="off" placeholder="'+esc(TR('Search'))+'" aria-label="'+esc(TR('Search'))+'">';
    l.insertBefore(f,l.firstChild);var none=document.createElement('p');none.className='dd-none';none.hidden=true;none.textContent=TR('Nothing found');l.appendChild(none);
    f.querySelector('input').addEventListener('input',function(){var q=this.value.trim().toLowerCase(),n=0;
      [].forEach.call(labels,function(x){var hit=!q||x.textContent.toLowerCase().indexOf(q)>=0;x.hidden=!hit;if(hit)n++});none.hidden=n>0})}
  place(d,l,d.querySelector('summary'));var c=l.querySelector('input:checked')||l.querySelector('label input');
  if(c)c.closest('label').scrollIntoView({block:'nearest'})},true);
document.addEventListener('keydown',function(ev){if(ev.key!=='Escape')return;var d=ev.target.closest&&ev.target.closest('details.dropdown[open]');
  if(d){ev.preventDefault();d.open=false;d.querySelector('summary').focus()}});
})();

// ---- Permission pages (Groups and Channels) ----
(function(){
function esc(t){return String(t).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function li(n){return '<svg class="i" aria-hidden="true"><use href="#i-'+n+'"/></svg>'}
function flat(list){return [].concat.apply([],list)}
function and(n){return n.length>1?n.slice(0,-1).join(', ')+' '+TR('and')+' '+n[n.length-1]:n[0]||''}
// Long lists: the first names, the rest as a number, so no sentence gets endless.
function some(n,max){return n.length>max+1?TR('{names} and {n} more',{names:n.slice(0,max).join(', '),n:n.length-max}):and(n)}
function all(box,q){return [].slice.call(box.querySelectorAll(q))}

// “+6 more”: the other groups of a level, on hover, focus or click.
(function(){var now=null,timer=0;
function hide(){clearTimeout(timer);if(!now)return;now.box.remove();now.btn.setAttribute('aria-expanded','false');now=null}
function show(b){if(now&&now.btn===b)return;hide();var names=JSON.parse(b.dataset.names),x=document.createElement('div');
  if(b.querySelector('.w').offsetWidth)names=names.slice(1);   // wide: two names are in the row, on phones only one
  x.className='peek-list';x.setAttribute('role','status');
  x.innerHTML='<small>'+TR('Also on this level')+'</small>'+names.map(function(n){return '<span>'+esc(n)+'</span>'}).join('');
  b.parentNode.appendChild(x);b.setAttribute('aria-expanded','true');now={btn:b,box:x};
  if(x.getBoundingClientRect().right>innerWidth-8)x.classList.add('left');if(x.getBoundingClientRect().bottom>innerHeight-8)x.classList.add('up')}
document.addEventListener('pointerover',function(ev){if(ev.pointerType!=='mouse')return;var k=ev.target.closest('.peek-k');clearTimeout(timer);
  if(k){var b=k.querySelector('.peek');if(!now||now.btn!==b)timer=setTimeout(function(){show(b)},now?0:200)}
  else if(now)timer=setTimeout(hide,120)});
document.addEventListener('click',function(ev){var b=ev.target.closest('.peek');
  if(b){ev.preventDefault();if(now&&now.btn===b&&ev.detail&&!matchMedia('(hover:hover)').matches)hide();else show(b)}
  else if(!ev.target.closest('.peek-list'))hide()});
document.addEventListener('focusout',function(ev){if(now&&ev.target===now.btn)hide()});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&now){ev.stopPropagation();ev.preventDefault();hide()}},true);
})();

// Groups to tick (select[data-picker], see picker_entry in widgets.py): a tick brings the stronger groups along, taking
// one out takes the weaker ones out too, because power in TeamSpeak works only that way. Groups with the same power can
// only change together: they stand in one block with a heading and light up as one. The footer says before the click what
// it does. The list stays open, the real <select> below is what gets submitted.
var open=null;
function shut(focus){if(!open)return;var p=open;open=null;p.box.remove();p.btn.setAttribute('aria-expanded','false');p.host.classList.remove('opened');
  if(focus)p.btn.focus({preventScroll:true})}
document.addEventListener('pointerdown',function(ev){if(open&&!open.host.contains(ev.target))shut()});
function picker(select){
  var levels=[].filter.call(select.options,function(o){return o.dataset.groups}).map(function(o){
      return {i:o.index,power:+o.dataset.power||0,g:JSON.parse(o.dataset.groups)}}),
    entry=select.closest('.entry'),small=entry.querySelector('[data-who]'),d=select.dataset,lowest=+d.lowest,unfolded=false,
    host=document.createElement('span'),btn=document.createElement('button'),chips=document.createElement('div');
  var p={select:select,levels:levels,at:function(){return levels.findIndex(function(l){return l.i===select.selectedIndex})},
    set:function(at){at=Math.max(at,lowest);var o=at<0?0:levels[at].i;if(select.disabled||select.selectedIndex===o)return;
      select.selectedIndex=o;select.dispatchEvent(new Event('change',{bubbles:true}))},
    names:function(at){return levels[at].g.map(function(g){return g[0]})},draw:draw};
  host.className='hp-k';btn.type='button';btn.className='hp-button';btn.disabled=select.disabled;btn.innerHTML='<span class="nm"></span>'+li('down');
  btn.setAttribute('aria-haspopup','listbox');btn.setAttribute('aria-expanded','false');host.appendChild(btn);
  select.hidden=true;select.parentNode.insertBefore(host,select);chips.className='who chips';entry.appendChild(chips);
  btn.addEventListener('click',unfold);
  btn.addEventListener('keydown',function(ev){if(!open&&(ev.key==='ArrowDown'||ev.key==='ArrowUp')){ev.preventDefault();unfold()}});
  // Below the title: a short explanation and, from three groups on, “Show all 11”. A click lists them as chips below the
  // field; they stay and follow every change until “Show less”.
  small.addEventListener('click',function(ev){if(!ev.target.closest('[data-all]'))return;unfolded=!unfolded;draw();
    small.querySelector('[data-all]').focus({preventScroll:true})});
  function draw(){var at=p.at(),everyone=d.everyone&&at===levels.length-1,
      list=at<0||everyone?[]:flat(levels.slice(0,at+1).reverse().map(function(l){return l.g.map(function(g){return g[0]})})),
      text=at<0?TR('Nobody'):everyone?TR('Everyone'):some(list,2),many=list.length>2,on=many&&unfolded,nm=btn.firstChild;
    nm.textContent=text;nm.classList.toggle('dim',at<0);btn.setAttribute('aria-label',select.getAttribute('aria-label')+': '+text);
    small.innerHTML=esc(at<0&&d.nobody?d.nobody:everyone?d.everyone:d.note)+(many?' <button type="button" class="linkknopf" data-all aria-expanded="'+on+'">'
      +(on?TR('Show less'):TR('Show all {n}',{n:list.length}))+'</button>':'');
    chips.hidden=!on;chips.innerHTML=on?list.map(function(n){return '<span class="chip plain">'+esc(n)+'</span>'}).join(''):''}
  function unfold(){if(open&&open.btn===btn){shut();return}shut();
    var items=flat(levels.map(function(l,i){return l.g.map(function(){return i})})),long=items.length>10,box=document.createElement('div'),told=null;
    box.className='dd-list hp';
    box.innerHTML=(long?'<div class="search dd-search">'+li('search')+'<input type="search" autocomplete="off" placeholder="'+esc(TR('Search groups'))+'" aria-label="'+esc(TR('Search groups'))+'"></div>':'')
      +'<div class="hp-list dd-options" role="listbox" aria-multiselectable="true" aria-label="'+esc(select.getAttribute('aria-label'))+'">'
      +levels.map(function(l,i){var n=l.g.length,h=l.g.map(function(g){return '<button type="button" role="option" class="hp-row" data-i="'+i+'">'+li('tick')
          +'<span class="nm">'+esc(g[0])+'</span>'+(g[1]?'<small>'+TR('everyone')+'</small>':'')+'</button>'}).join('');
        return n<2?h:'<div class="hp-block" role="group" aria-label="'+esc(TR('Same power · {n} groups',{n:n}))+'"><p class="hp-same" aria-hidden="true">'
          +TR('Same power · {n} groups',{n:n})+'</p>'+h+'</div>'}).join('')
      +'<p class="dd-none" hidden>'+TR('Nothing found')+'</p></div><p class="hp-foot" aria-live="polite"></p>';
    host.appendChild(box);host.classList.add('opened');btn.setAttribute('aria-expanded','true');open={box:box,btn:btn,host:host};
    var list=box.querySelector('.hp-list'),foot=box.querySelector('.hp-foot'),b=btn.getBoundingClientRect(),below=innerHeight-b.bottom-16,
      above=b.top-16,want=Math.min(400,box.scrollHeight),up=below<want&&above>below,rest=TR('Groups above always come along.');
    function rows(){return all(list,'.hp-row')}
    function shown(){return rows().filter(function(x){return !x.hidden})}
    function count(from,to){return items.filter(function(i){return i>from&&i<=to}).length}
    function show(){rows().forEach(function(x){x.setAttribute('aria-selected',+x.dataset.i<=p.at())})}
    function own(i){return levels[i].g.length}
    function fixed(i){return i<=p.at()&&i<=lowest}
    function top(i){return own(i)>1?TR('These {n} are on top and always may.',{n:own(i)}):TR('{name} is on top and always may.',{name:levels[i].g[0][0]})}
    show();foot.textContent=rest;box.classList.toggle('up',up);box.style.maxHeight=Math.max(200,Math.min(400,up?above:below))+'px';
    if(box.getBoundingClientRect().right>innerWidth-8)box.classList.add('left');
    var on=rows().filter(function(x){return +x.dataset.i<=p.at()}),now=on[on.length-1]||shown()[0];
    if(now){now.focus({preventScroll:true});list.scrollTop=now.offsetTop-list.clientHeight/2}
    function toggle(x){var i=+x.dataset.i,was=p.at(),out=i<=was;if(fixed(i)){foot.textContent=top(i);return}
      p.set(out?i-1:i);show();told=null;
      var k=own(i),w={name:levels[i].g[0][0],k:k,n:(out?count(i-1,was):count(was,i))-k};
      foot.textContent=k>1?(out?(w.n?TR('These {k} are out, {n} more with them.',w):TR('These {k} are out.',w)):(w.n?TR('These {k} are in, {n} more with them.',w):TR('These {k} are in.',w)))
        :(out?(w.n?TR('{name} is out, {n} more with it.',w):TR('{name} is out.',w)):(w.n?TR('{name} is in, {n} more with it.',w):TR('{name} is in.',w)))}
    function tell(x){var i=x?+x.dataset.i:null;if(i===told)return;told=i;if(i===null){foot.textContent=rest;return}
      if(fixed(i)){foot.textContent=top(i);return}
      var out=i<=p.at(),k=own(i),n=(out?count(i-1,p.at()):count(p.at(),i))-k,w={what:k>1?TR('these {n}',{n:k}):levels[i].g[0][0],n:n};
      foot.textContent=out?(n>1?TR('Removes {what} and {n} weaker groups.',w):n?TR('Removes {what} and 1 weaker group.',w):TR('Removes {what}.',w))
        :(n>1?TR('Adds {what} and {n} stronger groups.',w):n?TR('Adds {what} and 1 stronger group.',w):TR('Adds {what}.',w))}
    function hit(t){var x=t.closest('.hp-row'),k=t.closest('.hp-block');return x||(k&&k.querySelector('.hp-row'))}
    list.addEventListener('pointerover',function(ev){tell(hit(ev.target))});
    list.addEventListener('pointerleave',function(){tell(null)});
    list.addEventListener('focusin',function(ev){if(ev.target.matches(':focus-visible'))tell(hit(ev.target))});
    // the script of the other dropdowns listens on the whole page and must not see clicks and keys from this list
    box.addEventListener('click',function(ev){ev.stopPropagation()});
    list.addEventListener('click',function(ev){var x=hit(ev.target);if(x)toggle(x)});
    if(long)box.querySelector('input').addEventListener('input',function(ev){ev.stopPropagation();var q=this.value.trim().toLowerCase(),n=0;
      rows().forEach(function(x){x.hidden=!!q&&x.querySelector('.nm').textContent.toLowerCase().indexOf(q)<0;if(!x.hidden)n++});
      all(list,'.hp-block').forEach(function(k){k.hidden=!k.querySelector('.hp-row:not([hidden])')});list.querySelector('.dd-none').hidden=n>0});
    box.addEventListener('keydown',function(ev){ev.stopPropagation();var a=shown(),i=a.indexOf(document.activeElement),k=ev.key,
        to=k==='ArrowDown'?i+1:k==='ArrowUp'?i-1:k==='Home'&&i>=0?0:k==='End'&&i>=0?a.length-1:null;
      if(k==='Escape'){ev.preventDefault();shut(true)}else if(k==='Tab')shut(true);
      else if(k==='Enter'&&i<0){ev.preventDefault();if(a[0])a[0].click()}
      else if(to!==null){ev.preventDefault();if(to<0&&long)box.querySelector('input').focus();else if(a[to])a[to].focus()}
      else if(i>=0&&k.length===1&&k!==' '&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey){if(long){box.querySelector('input').focus();return}
        var h=a.concat(a).slice(i+1).find(function(x){return x.textContent.trim().toLowerCase().indexOf(k.toLowerCase())===0});if(h)h.focus()}})}
  draw();return p}

// The ladder (table.reach, see reach in groups.py): the picked row and everything below it counts, always in this
// direction. Hover and keyboard focus show the whole bar a click would give.
function ladder(f,table){
  var cols=all(table,'th[data-col]').map(function(h){return {th:h,name:h.dataset.col,say:h.dataset.say,need:JSON.parse(h.dataset.need),names:JSON.parse(h.dataset.names),
    odd:'odd' in h.dataset?{power:h.dataset.odd,names:JSON.parse(h.dataset.hits)}:null}}),
    start={};cols.forEach(function(c){var x=all(table,'input[name='+c.name+']').find(function(i){return i.defaultChecked});start[c.name]=x?+x.closest('.cell').dataset.i:null});
  // -2: nothing picked, the numbers from TeamSpeak fit no row (data-odd)
  function at(c){var x=table.querySelector('input[name='+c.name+']:checked');return x?+x.closest('.cell').dataset.i:c.odd?-2:-1}
  function cells(name){return all(table,'.cell[data-c='+name+']')}
  function clear(){all(table,'.cell.pre').forEach(function(x){x.classList.remove('pre','from')})}
  function preview(ev){var e=ev.target.closest('.cell');clear();if(!e||e.matches('.none'))return;
    cells(e.dataset.c).forEach(function(x){if(+x.dataset.i>=+e.dataset.i){x.classList.add('pre');if(x===e)x.classList.add('from')}})}
  table.addEventListener('pointerover',preview);table.addEventListener('pointerleave',clear);
  // whom the picked row includes. Groups only given on the website are not part of it until another row is picked.
  function whom(c,v){var out=[];c.names.forEach(function(r,i){if(i<v||!r.length)return;
    var x=table.querySelector('.cell[data-c='+c.name+'][data-i="'+i+'"]');if(x&&(!x.matches('.web')||v!==start[c.name]))out=out.concat(r)});return out}
  var l={cols:cols,at:at,whom:whom,last:cols.find(function(c){return at(c)===-2})||cols.find(function(c){return at(c)>=0})||cols[0],
    // “everyone below this group”: the first row below the own level that can be picked
    below:function(name){var c=cells(name).filter(function(x){return +x.dataset.i>=(table.hasAttribute('data-own')?1:0)}),first=c.length?+c[0].dataset.i:-1;
      return first>=0?first:table.hasAttribute('data-own')&&cells(name).length>1?0:-1},
    set:function(name,i){var x=table.querySelector('.cell[data-c='+name+'][data-i="'+i+'"] input');
      if(x&&!x.checked){x.checked=true;x.dispatchEvent(new Event('change',{bubbles:true}))}},
    draw:function(){var free=!!f.querySelector('input[name=move_music]:checked');   // may move only the music bot
      cols.forEach(function(c){var v=at(c),open=false;
        table.querySelector('[data-own='+c.name+']').textContent=v===-2?c.odd.power:v>=0?c.need[v]:free&&c.name==='target_move'?1:0;
        cells(c.name).forEach(function(e){var i=+e.dataset.i,on=i>=0&&v>=0&&i>=v&&(!e.matches('.web')||v!==start[c.name]);
          e.classList.toggle('real',v===-2&&i>=0);e.classList.toggle('in',on);e.classList.toggle('pick',v===-1?i===-1:on&&!open);open=on})});
      var c=l.last,v=at(c),w={name:esc(f.dataset.name),verb:esc(c.say)},e=f.querySelector('[data-why]');
      if(v===-2){w.n=c.odd.power;e.innerHTML=TR('<b>{name} has power {n} for “{verb}”.</b> Whoever needs that much or less is included. The number in a cell is what the group needs.',w);return}
      var hit=v<0?[]:whom(c,v);if(!hit.length){e.innerHTML=free&&c.name==='target_move'?TR('<b>{name} may {verb}: only the music bot.</b>',w):TR('{name} may {verb}: nobody.',w);return}
      w.whom=esc(some(hit,4));e.innerHTML=TR('<b>{name} may {verb}: {whom}.</b>',w)}};
  return l}

// “Move the music bot”: whoever may move others always can, then the switch is on and fixed. It has no name then, so the
// save bar does not count it.
function musicSwitch(f,l){var x=f.querySelector('input[data-wish]');if(!x)return function(){};
  var wish=x.dataset.wish==='1',move=l.cols.find(function(c){return c.name==='target_move'});x.defaultChecked=wish;
  x.addEventListener('change',function(){if(!x.disabled)wish=x.checked});f.addEventListener('back',function(){wish=x.defaultChecked});
  return function(){var v=l.at(move),fixed=v===-2?move.odd.power>0:v>=0,flip=x.disabled!==fixed;
    if(fixed)x.removeAttribute('name');else x.name='move_music';x.disabled=fixed;x.checked=fixed||wish;x.closest('.entry').classList.toggle('fixed',fixed);
    if(flip)f.dispatchEvent(new Event('input',{bubbles:true}))}}

// Shows a place on the page: scrolls there and lets it light up twice.
function flash(list){if(!list.length)return;var r=list[0].getBoundingClientRect(),still=matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(r.top<80||r.bottom>innerHeight-120)list[0].scrollIntoView({block:'center',behavior:still?'auto':'smooth'});
  list.forEach(function(x){x=x.closest('td,th')||x;x.classList.remove('flash');void x.offsetWidth;x.classList.add('flash');
    x.addEventListener('animationend',function done(ev){if(ev.animationName.indexOf('flash')===0){x.classList.remove('flash');x.removeEventListener('animationend',done)}})})}
// Yellow note above the ladder: “Show” lights up the cells in the way, or the head of the column. After an error the
// link leads to the other group with #show-<column>.
document.addEventListener('click',function(ev){var j=ev.target.closest('.jump');if(!j)return;
  var t=j.closest('form').querySelector('table.reach'),rows=JSON.parse(j.dataset.rows);
  flash(rows.length?all(t,'.cell[data-c='+j.dataset.jump+']').filter(function(x){return rows.indexOf(+x.dataset.i)>=0}):all(t,'th[data-col='+j.dataset.jump+']'))});
(function(){var m=/^#show-([a-z_]+)$/.exec(location.hash);if(!m)return;history.replaceState(null,'',location.pathname+location.search);
  var h=document.querySelector('table.reach th[data-col=target_'+m[1]+']');
  if(h)setTimeout(function(){flash([h].concat(all(document,'.cell.off[data-c=target_'+m[1]+']')))},350)})();

// Quick pick: marks the button whose values are set right now, otherwise the last one (Custom).
function quick(f,fits,use){var box=f.querySelector('[data-quick]');if(!box)return function(){};var bs=all(box,'button');
  function value(b){return b.dataset.pick?JSON.parse(b.dataset.pick):null}
  box.addEventListener('click',function(ev){var b=ev.target.closest('button'),v=b&&value(b);if(v)use(v)});
  return function(){var hit=bs.find(function(b){var v=value(b);return v&&fits(v)})||bs[bs.length-1];
    bs.forEach(function(b){if(b===hit)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current')})}}
function flip(x,on){if(x&&x.checked!==on){x.checked=on;x.dispatchEvent(new Event('change',{bubbles:true}))}}

document.querySelectorAll('form.groups-form').forEach(function(f){var table=f.querySelector('table.reach');if(!table)return;
  var l=ladder(f,table),pickers=all(f,'select[data-picker]').map(picker),switches=all(f,'input[name=toggle_switch]'),music=musicSwitch(f,l);
  // the quick pick leaves “give” alone
  function targets(){return l.cols.filter(function(c){return c.name!=='target_give'}).map(function(c){return [c.name.slice(7),l.at(c),l.below(c.name)]})}
  var mark=quick(f,function(v){return switches.every(function(x){return x.checked===(v.switches.indexOf(x.value)>=0)})
      &&targets().every(function(t){return t[1]===(v.targets.indexOf(t[0])>=0?t[2]:-1)})},
    function(v){switches.forEach(function(x){flip(x,v.switches.indexOf(x.value)>=0)});
      targets().forEach(function(t){l.set('target_'+t[0],v.targets.indexOf(t[0])>=0?t[2]:-1)})});
  function draw(ev){var c=ev&&l.cols.find(function(c){return c.name===ev.target.name});if(c||ev&&ev.target.name==='move_music')l.last=c||l.cols[0];music();l.draw();pickers.forEach(function(p){p.draw()});mark()}
  f.addEventListener('change',draw);f.addEventListener('back',draw);draw()});

document.querySelectorAll('form.channel-form').forEach(function(f){var ps=all(f,'select[data-picker]').map(picker),
    talk=f.querySelector('input[name=talk]'),why=f.querySelector('[data-why]'),last=ps.find(function(p){return !p.select.disabled})||ps[0];
  var say={join:TR('join'),upload:TR('upload files')};
  // everyone, without_guest (everyone but the lowest level) or none (only who always may)
  function row(p,kind){var n=p.levels.length-1;return Math.max(+p.select.dataset.lowest,kind==='everyone'?n:kind==='without_guest'?n-1:0)}
  var mark=quick(f,function(v){return ps.every(function(p){return p.select.disabled||p.at()===row(p,v[p.select.name])})&&talk.checked===!v.silent},
    function(v){ps.forEach(function(p){p.set(row(p,v[p.select.name]))});flip(talk,!v.silent)});
  function draw(ev){var hit=ev&&ps.find(function(p){return p.select===ev.target});if(hit)last=hit;ps.forEach(function(p){p.draw()});mark();
    var at=last.at(),w={verb:esc(say[last.select.name])};
    if(at<0){why.innerHTML=TR('Nobody may {verb} right now.',w);return}
    if(at===last.levels.length-1){why.innerHTML=TR('<b>Everyone may {verb}.</b> The channel needs no power for it.',w);return}
    var above=flat(last.levels.slice(0,at).reverse().map(function(l){return l.g.map(function(g){return g[0]})}));
    w.names=esc(some(last.names(at),2));w.n=last.levels[at].power;w.others=esc(some(above,2));
    why.innerHTML=TR('<b>{names} may {verb}.</b> That is power {n}.',w)+' '+(above.length>1?TR('{others} have more, so TeamSpeak always includes them.',w):
      above.length?TR('{others} has more, so TeamSpeak always includes them.',w):TR('Every other group has less.'))}
  f.addEventListener('change',draw);f.addEventListener('back',draw);draw()});

// outside of the two pages (components page): only the list
document.querySelectorAll('select[data-picker]:not([hidden])').forEach(function(x){var p=picker(x);x.form.addEventListener('change',p.draw);x.form.addEventListener('back',p.draw)});

// Search in the group list (from 11 groups on) and in the channel tree.
document.querySelectorAll('.gsearch').forEach(function(i){i.addEventListener('input',function(){var q=i.value.trim().toLowerCase(),nav=i.closest('nav');
  all(nav,'a').forEach(function(a){a.hidden=!!q&&a.querySelector('span').textContent.toLowerCase().indexOf(q)<0});
  all(nav,'.gl-st').forEach(function(s){s.hidden=!!q&&!s.querySelector('a:not([hidden])')})})});
document.querySelectorAll('.kbaum .tree-search').forEach(function(i){i.addEventListener('input',function(){var q=i.value.trim().toLowerCase();
  all(document,'.tree-list .kz').forEach(function(a){var show=!q||a.dataset.name.indexOf(q)>=0;a.hidden=!show;
    var n=a.nextElementSibling;while(n&&n.classList.contains('cl')){n.hidden=!show;n=n.nextElementSibling}})})});

// Place in the hierarchy (dialog[data-levels], see place_dialog in groups.py): for a new group or one made in the
// TeamSpeak program. spot: “with:key” on the level of a group, “above:key” on a level of its own right above it.
document.querySelectorAll('dialog[data-levels]').forEach(function(d){
  var rows=JSON.parse(d.dataset.levels),box=d.querySelector('.spots'),name=d.querySelector('input[name=name]'),source=d.querySelector('select[name=source]'),
    sum=d.querySelector('.ng-sum span'),others=JSON.parse(d.dataset.others||'[]'),lowest=rows[rows.length-1],spot='above:'+lowest.key;
  function line(r){var n=r.names;return '<span class="nm">'+esc(n.slice(0,2).join(', '))+'</span>'+(n.length>2?'<small title="'+esc(n.slice(2).join(', '))+'">'+TR('+{n} more',{n:n.length-2})+'</small>':'')}
  function title(){return name?name.value.trim()||TR('New group'):d.dataset.name}
  function draw(){var mine='<span class="mine">'+li('plus')+esc(title())+'</span>',h='';
    rows.forEach(function(r,i){
      // a level of its own above this one, not above what is fixed at the top
      if(r.key){var b='above:'+r.key,at=spot===b,over=rows[i-1];
        h+='<label class="spot between'+(at?' on':'')+'"><input type="radio" name="spot" value="'+b+'"'+(at?' checked':'')+' aria-label="'
          +esc(over?TR('New level between {a} and {b}',{a:and(over.names),b:and(r.names)}):TR('New level above {b}',{b:and(r.names)}))+'">'
          +(at?'<span class="lv-g">'+mine+'</span><small>'+TR('own level')+'</small>':'<span class="ln"></span>'+li('plus')+'<span class="ln"></span>')+'</label>'}
      var w='with:'+r.key,on=spot===w;
      h+='<label class="spot'+(r.fix?' fix':'')+(on?' on':'')+'">'+(r.fix?'':'<input type="radio" name="spot" value="'+w+'"'+(on?' checked':'')+' aria-label="'
        +esc(TR('Same level as {a}',{a:and(r.names)}))+'">')+'<span class="lv-g">'+line(r)+(on?mine:'')+'</span><small>'+esc(r.fix||(on?TR('same level'):''))+'</small></label>'});
    box.innerHTML=h;
    var same=spot.slice(0,5)==='with:',key=spot.slice(spot.indexOf(':')+1),i=rows.findIndex(function(r){return r.key===key}),o=source&&source.options[source.selectedIndex],
      w={name:esc(title()),other:esc(some(rows[i].names,2)),above:i?esc(some(rows[i-1].names,2)):''};
    sum.innerHTML=(same?TR('<b>{name}</b> shares the level of {other} and joins the same channels.',w):w.above?
        TR('<b>{name}</b> gets its own level below {above} and joins the channels that {other} may join.',w):
        TR('<b>{name}</b> gets its own level at the top and joins the channels that {other} may join.',w))+' '
      +(o?(o.dataset.hits==='1'?TR('It gets the same switches as {source}.',{source:esc(o.textContent)}):TR('It can’t move, kick or ban anyone yet.'))+' ':'')
      +(others.length?TR('The numbers on this server don’t follow the hierarchy yet, so the bot works all of them out anew. That also changes the rights of {names}.',{names:esc(some(others,3))}):
        TR('The bot works out the power by itself, the other groups keep their rights.'))}
  d.addEventListener('change',function(ev){if(ev.target.name==='spot'){spot=ev.target.value;draw();var x=box.querySelector('input:checked');if(x)x.focus({preventScroll:true})}
    if(ev.target===source){var r=rows.find(function(r){return (r.keys||[]).indexOf(source.value)>=0});spot=r&&!r.fix?'with:'+r.key:'above:'+lowest.key;draw()}});
  if(name)name.addEventListener('input',draw);
  // opens at the chosen place
  new MutationObserver(function(){var x=box.querySelector('.on');if(d.open&&x)box.scrollTop=x.offsetTop-box.offsetTop-80}).observe(d,{attributes:true,attributeFilter:['open']});
  draw()});

// Saving the hierarchy: if the new order opens channels for more groups, the page shows which ones and asks first. The
// bot works that out (ranking_check in groups.py); mark tells it what was shown.
(function(){var f=document.querySelector('form.ranking');if(!f)return;var busy=false,d=document.createElement('dialog');
  d.className='confirm opens';d.setAttribute('aria-labelledby','opens-t');document.body.appendChild(d);
  function send(mark){var i=f.querySelector('input[name=opens]');if(!i){i=document.createElement('input');i.type='hidden';i.name='opens';f.appendChild(i)}
    i.value=mark||'';f.dataset.sends='1';f.submit()}
  function who(r){var w=function(n){return {names:esc(some(n,3))}};
    if(String(r.join)===String(r.upload))return TR('{names} can join and upload too.',w(r.join));
    return [r.join.length?TR('{names} can join too.',w(r.join)):'',r.upload.length?TR('{names} can upload too.',w(r.upload)):''].join(' ').trim()}
  function ask(a){var n=a.rows.length;
    d.innerHTML='<div class="b-content"><h2 id="opens-t">'+(n===1?TR('More groups get access to 1 channel'):TR('More groups get access to {n} channels',{n:n}))
      +'</h2><p>'+TR('In TeamSpeak, a group always gets into the channels of the groups below it. After saving:')+'</p><ul class="open-list">'
      +a.rows.map(function(r){return '<li><b>'+esc(r.channel)+'</b><span>'+who(r)+'</span></li>'}).join('')+'</ul><p>'
      +TR('Moving the groups back later does not close them again. You can do that on the Channels page.')
      +'</p></div><div class="b-footer"><button type="button" class="btn quiet" data-dialog-close autofocus>'+TR('Keep editing')
      +'</button><button type="button" class="btn primary" data-save>'+TR('Save anyway')+'</button></div>';
    d.querySelector('[data-save]').addEventListener('click',function(){this.classList.add('working');send(a.mark)});
    d.showModal()}
  f.addEventListener('submit',function(ev){ev.preventDefault();if(busy)return;busy=true;
    fetch(f.getAttribute('action'),{method:'POST',body:new URLSearchParams({op:'ranking_check',bg:'1',levels:f.querySelector('input[name=levels]').value}),
      credentials:'same-origin'}).then(function(r){return r.json()}).then(function(a){busy=false;
        if(a.ok&&!a.rows.length){send('');return}
        delete f.dataset.sends;   // still here: leaving the page warns again
        if(a.ok)ask(a);else toast(a.text)},function(){busy=false;send('')})});
})();
})();

// Stepper: − and + on a number field, empty means ∞. Takes decimals with a point or a comma (0,5) and keeps the comma;
// fields for whole numbers only (inputmode=numeric, e.g. Max. people) get whole numbers.
document.addEventListener('click',function(ev){var b=ev.target.closest('.stepper button');if(!b)return;ev.preventDefault();
  var f=b.parentNode.querySelector('input'),comma=f.value.indexOf(',')>=0,whole=f.inputMode==='numeric',
      n=Math.round(((parseFloat(f.value.replace(',','.'))||0)+(+b.dataset.step||0))*100)/100;if(whole)n=Math.round(n);
  f.value=n<=0?'':(comma?String(n).replace('.',','):String(n));f.dispatchEvent(new Event('input',{bubbles:true}))});

// My account → Appearance: light or dark shows right away as a preview, “Save” keeps it for the account.
document.addEventListener('change',function(ev){var i=ev.target;if(i.name!=='theme'||i.type!=='radio'||!/^(light|dark|)$/.test(i.value))return;
  var r=document.documentElement;r.classList.remove('t-auto','t-light','t-dark');r.classList.add('t-'+(i.value||'auto'))});

// Switch light/dark in the head: changes right away and saves for the account in the background (without script the
// form does it). The focus moves to the other button, which is the visible one now. Fast clicks are sent one after the
// other, so the last one is what stays saved; keepalive lets it finish when the page changes right after. If it could
// not be saved (signed out, no connection), the page goes back to how it was and says so.
var themeSaving=Promise.resolve();
function themeNow(){var r=document.documentElement;return r.classList.contains('t-light')?'light':r.classList.contains('t-dark')?'dark':'auto'}
function themeShow(t){var r=document.documentElement;r.classList.remove('t-auto','t-light','t-dark');r.classList.add('t-'+t);
  var v=t==='auto'?'':t;document.querySelectorAll('input[name=theme][type=radio]').forEach(function(i){i.checked=i.defaultChecked=i.value===v})}
function toast(text,kind){var old=document.querySelector('.toast');if(old)old.remove();var d=document.createElement('div');kind=kind||'bad';
  d.className='toast '+kind;d.setAttribute('role',kind==='bad'?'alert':'status');
  function i(n){return '<svg class="i" aria-hidden="true"><use href="#i-'+n+'"/></svg>'}
  d.innerHTML=i(kind)+'<div class="toast-b"><b></b></div><button type="button" class="toast-x">'+i('x')+'</button>'+(kind==='bad'?'':'<span class="time" aria-hidden="true"><i></i></span>');
  // The first sentence (what happened) in bold, the rest (what to do next) below it. With textContent: no HTML.
  var m=String(text).trim().match(/^([\s\S]+?)([.!?:…])\s+(\S[\s\S]*)$/);
  d.querySelector('b').textContent=m?m[1]+('!?…'.indexOf(m[2])>=0?m[2]:''):text;
  if(m){var p=document.createElement('p');p.textContent=m[3];d.querySelector('.toast-b').appendChild(p)}
  d.querySelector('.toast-x').setAttribute('aria-label',TR('Close'));document.body.appendChild(d);armToast(d)}
document.addEventListener('click',function(ev){var b=ev.target.closest('.theme-switch button');if(!b)return;
  var t=b.value;if(t!=='light'&&t!=='dark')return;ev.preventDefault();var f=b.form,before=themeNow();themeShow(t);
  var o=f.querySelector('button:not([value='+t+'])');if(o)o.focus({preventScroll:true});
  function back(text){if(themeNow()===t)themeShow(before);toast(text||TR('Not saved.'))}
  themeSaving=themeSaving.then(function(){return fetch(f.action,{method:'POST',body:new URLSearchParams({op:'theme',theme:t,bg:'1'}),
    credentials:'same-origin',keepalive:true})}).then(function(a){return a.json()}).then(function(a){if(!a||!a.ok)back(a&&a.text)},
    function(){back()})});

// What's new: the version at the bottom of the menu opens the changelog in the middle (Esc, the dark layer or Close
// shut it, the focus goes back to the version). Opening marks it as read in the background, the chip “New” goes away.
// Without script the link #changelog shows it and Close sends the form.
(function(){var d=document.getElementById('changelog');if(!d||!d.showModal)return;var from=null;
function seen(){var c=document.querySelectorAll('.new-chip');if(!c.length)return;c.forEach(function(x){x.remove()});
  fetch('/changelog',{method:'POST',body:new URLSearchParams({op:'seen',bg:'1'}),credentials:'same-origin',keepalive:true})
    .catch(function(){})}
function open(a){from=a;if(!d.open)d.showModal();var s=d.querySelector('.cl-choice:checked')||d.querySelector('[data-changelog-close]');
  if(s)s.focus({preventScroll:true});seen()}
document.addEventListener('click',function(ev){var a=ev.target.closest('[data-changelog]');
  if(a){ev.preventDefault();open(a);return}
  if(!d.open)return;
  if(ev.target===d||ev.target.closest('[data-changelog-close]')){ev.preventDefault();d.close()}});
d.addEventListener('close',function(){if(from&&document.contains(from))from.focus({preventScroll:true})});
function fromLink(){if(location.hash!=='#changelog')return;history.replaceState(null,'',location.pathname+location.search);
  open(document.querySelector('[data-changelog]'))}
fromLink();addEventListener('hashchange',fromLink);
})();

// Phone: the menu button opens the side panel, the dark layer behind it, Esc or a wider window close it again.
// aria-expanded tells screen readers whether it is open; the focus moves into the panel and back to the button. While
// it is open the page behind is inert, so Tab stays in the panel.
(function(){var b=document.querySelector('[data-menu]'),side=document.getElementById('side_drawer'),root=document.documentElement,
  main=document.querySelector('main');
if(!b||!side)return;
function set(on,back){root.classList.toggle('menu-open',on);b.setAttribute('aria-expanded',on?'true':'false');if(main)main.inert=on;
  if(on){var f=side.querySelector('a,button,summary');if(f)f.focus({preventScroll:true})}else if(back)b.focus({preventScroll:true})}
b.addEventListener('click',function(){set(!root.classList.contains('menu-open'),false)});
document.addEventListener('click',function(ev){if(ev.target.closest('[data-menu-close]')){ev.preventDefault();set(false,true)}});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'&&root.classList.contains('menu-open'))set(false,true)});
var wide=matchMedia('(min-width:901px)');if(wide.addEventListener)wide.addEventListener('change',function(m){if(m.matches)set(false,false)});
})();

// Save bar for forms with data-draft: counts the changed fields (by name, not by clicks).
(function(){
document.querySelectorAll('form[data-draft]').forEach(function(f){
  var drawer=document.createElement('div');drawer.className='save_bar';drawer.hidden=true;drawer.setAttribute('role','status');
  drawer.innerHTML='<span></span><button type=button class="btn quiet">'+TR('Discard')+'</button><button type=button class="btn primary">'+TR('Save')+'</button>';
  document.body.appendChild(drawer);
  function count(){var names={};[].forEach.call(f.elements,function(x){if(!x.name||!changed(x))return;
    // Switches with the same name count separately.
    names[x.type==='checkbox'?x.name+'='+x.value:x.name]=1});
    var n=Object.keys(names).length;drawer.hidden=!n;drawer.querySelector('span').textContent=n===1?TR('1 change not saved'):TR('{n} changes not saved',{n:n});
    return n}
  f.addEventListener('input',count);f.addEventListener('change',count);
  drawer.querySelectorAll('button')[0].addEventListener('click',function(){f.reset();
    f.querySelectorAll('select.dd').forEach(function(s){s.dispatchEvent(new Event('change',{bubbles:true}))});
    f.dispatchEvent(new Event('back'));count()});
  drawer.querySelectorAll('button')[1].addEventListener('click',function(){f.requestSubmit?f.requestSubmit():f.submit()});
  window.addEventListener('beforeunload',function(ev){if(count()&&!f.dataset.sends){ev.preventDefault();ev.returnValue=''}});
  f.addEventListener('submit',function(){f.dataset.sends='1'});
  count()});
})();

// Placeholder buttons ({name} …) insert at the caret.
document.addEventListener('click',function(ev){var b=ev.target.closest('[data-insert]');if(!b)return;
  var t=document.getElementById(b.dataset.target);if(!t)return;var a=t.selectionStart==null?t.value.length:t.selectionStart,
  z=t.selectionEnd==null?a:t.selectionEnd;t.value=t.value.slice(0,a)+b.dataset.insert+t.value.slice(z);t.focus();
  t.selectionStart=t.selectionEnd=a+b.dataset.insert.length;t.dispatchEvent(new Event('input',{bubbles:true}))});

// Ranks: side drawer on the right for editing a rank. It writes directly into the fields of the line, saving uses the
// save bar. Cancel undoes what was changed since opening.
(function(){var sl=document.getElementById('rank-tray');if(!sl)return;var active=null,previous=null;
function field(z,n){return z.querySelector('input[name='+n+']')}
function show(z){['level_name','level_hours'].forEach(function(n){var w=field(z,n).value,el=z.querySelector('[data-shows='+n+']');
  if(!el)return;if(n==='level_hours'){var x=parseFloat(w.replace(',','.'));el.textContent=isNaN(x)?'?':x.toLocaleString(document.documentElement.lang||'de')}else el.textContent=w||TR('(no name)')})}
function launch(z){if(active)active.classList.remove('on');active=z;z.classList.add('on');
  previous={level_name:field(z,'level_name').value,level_hours:field(z,'level_hours').value};
  sl.querySelectorAll('[data-mirror]').forEach(function(i){i.value=field(z,i.dataset.mirror).value});
  sl.querySelector('h2').textContent=previous.level_name;var b=z.querySelector('.emb').innerHTML;
  sl.querySelectorAll('.abz-large').forEach(function(a){a.innerHTML=b});
  sl.querySelector('.people-info').textContent=TR('{people} with this rank. If the hours change, the bot recalculates everyone.',{people:z.dataset.crowd});
  document.querySelectorAll('form[data-rank-index] input[name=index]').forEach(function(i){i.value=z.dataset.rank});
  hbDrawer(sl,true);sl.querySelector('[data-mirror]').focus({preventScroll:true})}
function fold(back){if(!active)return;if(back)Object.keys(previous).forEach(function(n){var f=field(active,n);
  if(f.value!==previous[n]){f.value=previous[n];f.dispatchEvent(new Event('input',{bubbles:true}))}});
  show(active);active.classList.remove('on');var z=active;active=null;hbDrawer(sl,false);z.focus({preventScroll:true})}
sl.addEventListener('input',function(ev){var i=ev.target;if(!active||!i.dataset.mirror)return;var f=field(active,i.dataset.mirror);
  f.value=i.value;f.dispatchEvent(new Event('input',{bubbles:true}));show(active);
  if(i.dataset.mirror==='level_name')sl.querySelector('h2').textContent=i.value});
document.addEventListener('click',function(ev){var t=ev.target,z=t.closest('.rank');
  if(z&&!t.closest('.gap')){launch(z);return}
  var k=t.closest('[data-tray]');if(k){fold(k.dataset.tray==='fold')}});
document.addEventListener('keydown',function(ev){var z=ev.target.closest&&ev.target.closest('.rank');
  if(z&&(ev.key==='Enter'||ev.key===' ')&&ev.target===z){ev.preventDefault();launch(z)}
  if(ev.key==='Escape'&&active)fold(true);
  if(ev.key==='Enter'&&active&&ev.target.closest('#rank-tray')&&ev.target.tagName==='INPUT'){ev.preventDefault();fold(false)}});
var f=document.querySelector('form[data-draft]');if(f)f.addEventListener('back',function(){document.querySelectorAll('.rank').forEach(show)});
})();

// Confirmation dialogs: a button with data-dialog=ID opens, data-dialog-close closes (Esc works by itself).
document.addEventListener('click',function(ev){var b=ev.target.closest('[data-dialog]');
  if(b){var d=document.getElementById(b.dataset.dialog);if(d&&d.showModal){d.showModal();var i=d.querySelector('input:not([type=hidden])');if(i)i.focus()}return}
  var z=ev.target.closest('[data-dialog-close]');if(z)z.closest('dialog').close()});

// Ranking: drag groups between levels (or ⋮), + adds an empty level. The field “levels” holds the result.
(function(){var f=document.querySelector('form.ranking');if(!f)return;var ol=f.querySelector('.levels-list'),field=f.querySelector('input[name=levels]'),drag=null;
var PLUS='<span class=divider></span><span class=plus><svg class="i" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span>';
function levels(){return [].slice.call(ol.querySelectorAll('li.stk[data-level]'))}
function sort(){ol.querySelectorAll('.gap').forEach(function(l){l.remove()});
  levels().forEach(function(st,i){var blank=!st.querySelector('.rchip:not(.fold)');
    if(blank&&!st.classList.contains('new')){st.remove();return}
    if(!blank)st.classList.remove('new');var ph=st.querySelector('.st-empty');if(blank&&!ph)st.querySelector('.st-chips').insertAdjacentHTML('beforeend','<span class=st-empty>'+TR('Drag a group here')+'</span>');
    if(!blank&&ph)ph.remove()});
  levels().forEach(function(st,i){st.querySelector('.st-n').textContent=i+1;
    var l=document.createElement('li');l.className='gap';l.innerHTML='<button type=button class=zone aria-label="'+TR('New level here')+'">'+PLUS+'</button>';st.before(l)});
  var value=JSON.stringify(levels().map(function(st){return [].slice.call(st.querySelectorAll('.rchip[data-key]')).map(function(c){return c.dataset.key})}).filter(function(x){return x.length}));
  if(field.value!==value){field.value=value;field.dispatchEvent(new Event('input',{bubbles:true}))}}
function newLevel(before){var st=document.createElement('li');st.className='kkarte stk new';st.dataset.level='';
  st.innerHTML='<span class=st-n></span><div class=st-chips></div><span class=st-info></span>';before?before.before(st):ol.appendChild(st);return st}
function into(chip,st){var z=st.querySelector('.st-chips'),r=z.querySelector('.rchip.fold,.rchip.fixed');r?r.before(chip):z.appendChild(chip);sort()}
function closeMenu(){var m=ol.querySelector('.levels-menu');if(m)m.remove()}
ol.addEventListener('click',function(ev){var z=ev.target.closest('.gap .zone');
  if(z){newLevel(z.closest('.gap').nextElementSibling);sort();return}
  var mb=ev.target.closest('[data-level_menu]');
  if(mb){ev.stopPropagation();var opened=ol.querySelector('.levels-menu');closeMenu();var chip=mb.closest('.rchip');if(opened&&opened.parentNode===chip)return;
    var st=chip.closest('li.stk'),everyone=levels(),i=everyone.indexOf(st),alone=st.querySelectorAll('.rchip:not(.fold)').length===1,guestHere=!!st.querySelector('.rchip.fixed');
    var m=document.createElement('div');m.className='levels-menu';m.innerHTML='<button type=button data-z=up'+(i<=0?' disabled':'')+'>'+TR('One level up')+'</button>'
      +'<button type=button data-z=down'+(i>=everyone.length-1?' disabled':'')+'>'+TR('One level down')+'</button>'
      +'<button type=button data-z=new-top'+(alone?' disabled':'')+'>'+TR('Own level above')+'</button>'
      +'<button type=button data-z=new-bottom'+(alone||guestHere?' disabled':'')+'>'+TR('Own level below')+'</button>';chip.appendChild(m);return}
  var zb=ev.target.closest('.levels-menu button');
  if(zb){var chip2=zb.closest('.rchip'),st2=chip2.closest('li.stk'),a=levels(),j=a.indexOf(st2),kind=zb.dataset.z;closeMenu();
    if(kind==='up')into(chip2,a[j-1]);else if(kind==='down')into(chip2,a[j+1]);
    else if(kind==='new-top')into(chip2,newLevel(st2));else if(kind==='new-bottom')into(chip2,newLevel(st2.nextElementSibling&&st2.nextElementSibling.nextElementSibling));
    return}});
document.addEventListener('click',function(ev){if(!ev.target.closest('.levels-menu,[data-level_menu]'))closeMenu()});
ol.addEventListener('dragstart',function(ev){var c=ev.target.closest('.rchip[draggable]');if(!c)return;drag=c;c.classList.add('drags');ol.classList.add('drags');
  ev.dataTransfer.effectAllowed='move';ev.dataTransfer.setData('text/plain',c.dataset.key);closeMenu()});
ol.addEventListener('dragend',function(){if(drag)drag.classList.remove('drags');drag=null;ol.classList.remove('drags');ol.querySelectorAll('.above').forEach(function(x){x.classList.remove('above')})});
function target(t){return t.closest('li.stk[data-level],li.gap')}
ol.addEventListener('dragover',function(ev){if(!drag)return;var z=target(ev.target);if(!z)return;ev.preventDefault();
  ol.querySelectorAll('.above').forEach(function(x){if(x!==z)x.classList.remove('above')});z.classList.add('above')});
ol.addEventListener('drop',function(ev){if(!drag)return;var z=target(ev.target);if(!z)return;ev.preventDefault();
  if(z.classList.contains('gap'))into(drag,newLevel(z.nextElementSibling));else into(drag,z)});
f.addEventListener('back',function(){location.reload()});
sort();
})();

// ---- Side drawer on the right (building block for all pages) ----
// For editing something existing. It floats as a card, starts at the height of the first card (data-anchor or the first
// area with data-flip) and is as tall as its content. It comes in with the soft spring and leaves in 180 ms (rule 5).
// From 1320 px on the page moves aside instead of being covered: the cards get narrower with the calm spring, the head
// stays; a card that has to go to another row fades in there instead of flying across (FLIP). Open: data-drawer="ID" on a link (without script it leads to the page with the drawer open), close:
// data-drawer-close.
(function(){
function few(){return matchMedia('(prefers-reduced-motion: reduce)').matches}
function cards(){return [].slice.call(document.querySelectorAll('main [data-flip]>*'))}
function measure(){return cards().map(function(el){return el.getBoundingClientRect()})}
function slide(previous){if(few())return;cards().forEach(function(el,i){var a=previous[i];if(!a)return;
  var b=el.getBoundingClientRect(),dx=a.left-b.left,dy=a.top-b.top,sx=b.width?a.width/b.width:1;
  var moves=Math.abs(dx)>=1||Math.abs(dy)>=1,grows=Math.abs(sx-1)>.08;if(!moves&&!grows)return;
  if(Math.abs(dy)>b.height*.5||Math.abs(dx)>b.width*1.2)
    el.animate([{opacity:0,transform:'scale(.97)'},{opacity:1,transform:'none'}],{duration:260,delay:80,easing:'cubic-bezier(.22,1,.36,1)',fill:'backwards'});
  else el.animate([{transform:'translate('+dx+'px,'+dy+'px)',opacity:moves?.55:.75},{transform:'none',opacity:1}],{duration:320,easing:'cubic-bezier(.22,1,.36,1)'})})}
// From 1320 px the page content gets a margin for the drawer (style.css, G5). It glides there with the calm spring, so
// text rewraps step by step instead of all at once. Only if a card has to change rows the FLIP above takes over.
function blocks(){return [].slice.call(document.querySelectorAll('main>:not(.head):not(.tray):not(.tray-scrim)'))}
function margins(){return blocks().map(function(el){return getComputedStyle(el).marginRight})}
function calmCurve(){return getComputedStyle(document.documentElement).getPropertyValue('--spring-calm').trim()||'cubic-bezier(.22,1,.36,1)'}
function glide(previous,before){if(few())return;
  var jumps=cards().some(function(el,i){var a=previous[i];if(!a)return false;return Math.abs(a.top-el.getBoundingClientRect().top)>a.height*.5});
  if(jumps){slide(previous);return}
  var curve=calmCurve();blocks().forEach(function(el,i){var to=getComputedStyle(el).marginRight;if(!before[i]||before[i]===to)return;
    try{el.animate([{marginRight:before[i]},{marginRight:to}],{duration:454,easing:curve})}
    catch(e){el.animate([{marginRight:before[i]},{marginRight:to}],{duration:320,easing:'cubic-bezier(.22,1,.36,1)'})}})}
function anchor(){return document.querySelector('main [data-anchor]')||document.querySelector('main [data-flip]')}
function put(){var a=anchor(),top=Math.max(12,a?Math.round(a.getBoundingClientRect().top):12);
  document.documentElement.style.setProperty('--drawer-top',top+'px')}
function openOnes(){return document.querySelector('.tray:not([hidden]):not(.out)')}
// Who opened the drawer: on closing (×, Cancel, Esc, click beside it) the focus goes back there. If the page came with
// the drawer open, the link that opens it takes that place.
var opener=null;
function back(sl){var o=opener&&document.contains(opener)?opener:document.querySelector('[data-drawer="'+sl.id+'"]');opener=null;
  if(o&&!o.closest('[hidden]'))o.focus({preventScroll:true})}
// open: true opens, false closes. Also used by the ranks (window.hbDrawer).
function drawer(sl,unfold){if(!sl)return;var war=!!openOnes(),previous=measure();
  if(unfold){[].forEach.call(document.querySelectorAll('.tray:not([hidden])'),function(x){if(x!==sl)shut(x,true)});
    sl.classList.remove('out');sl.hidden=false;if(!war&&!few()){sl.classList.add('join');sl.addEventListener('animationend',function(){sl.classList.remove('join')},{once:true})}}
  else{var was=!sl.hidden;shut(sl,false);if(was&&sl.id!=='rank-tray')back(sl)}
  var now=!!openOnes();if(now!==war){var before=margins();document.body.classList.toggle('with-drawer',now);glide(previous,before)}put()}
function shut(sl,instant){if(sl.hidden)return;
  if(instant||few()){sl.hidden=true;return}
  sl.classList.add('out');setTimeout(function(){if(sl.classList.contains('out')){sl.hidden=true;sl.classList.remove('out')}},190)}
window.hbDrawer=drawer;
document.addEventListener('click',function(ev){var a=ev.target.closest('[data-drawer]');
  if(a){var sl=document.getElementById(a.dataset.drawer);if(!sl)return;ev.preventDefault();opener=a;
    document.querySelectorAll('details.menu[open]').forEach(function(d){d.removeAttribute('open')});drawer(sl,true);
    document.querySelectorAll('[data-drawer-card]').forEach(function(k){k.classList.toggle('on',k.dataset.drawerCard===a.dataset.drawer)});
    var f=sl.querySelector('input:not([type=hidden]),select,textarea,button');if(f&&!f.closest('.sk-head'))f.focus({preventScroll:true});return}
  var z=ev.target.closest('[data-drawer-close]');if(z){ev.preventDefault();var s=z.closest('.tray');drawer(s,false);
    document.querySelectorAll('[data-drawer-card].on').forEach(function(k){k.classList.remove('on')});
    if(s&&s.dataset.withoutScript&&history.replaceState)history.replaceState(null,'',location.pathname+location.search.replace(/([?&])open=[^&]*&?/,'$1').replace(/[?&]$/,''))}});
document.addEventListener('keydown',function(ev){if(ev.key!=='Escape'||ev.defaultPrevented)return;var s=openOnes();
  if(!s||s.id==='rank-tray'||document.querySelector('.dd-k.opened,.hp-k.opened,dialog[open]'))return;
  drawer(s,false);document.querySelectorAll('[data-drawer-card].on').forEach(function(k){k.classList.remove('on')})});
// Below 1320 px the drawer lies above the page: a dark layer behind it, a click there closes it like Cancel. The layer
// sits right before the drawers (same stacking context, main), otherwise it would cover them.
var first=document.querySelector('.tray');if(first){var scrim=document.createElement('div');scrim.className='tray-scrim';
  first.parentNode.insertBefore(scrim,first);
  scrim.addEventListener('click',function(){var s=openOnes(),c=s&&s.querySelector('[data-drawer-close],[data-tray=fold]');if(c)c.click()})}
// Below 1320 px the drawer covers the page (modal): screen readers hear a dialog, and Tab stays inside it until it is
// closed. From 1320 px on it sits beside the content (a side region), so Tab may leave it.
var NARROW=matchMedia('(max-width:1319px)');
function modal(){[].forEach.call(document.querySelectorAll('.tray'),function(t){
  t.setAttribute('role',NARROW.matches?'dialog':'complementary');
  if(NARROW.matches)t.setAttribute('aria-modal','true');else t.removeAttribute('aria-modal')})}
modal();if(NARROW.addEventListener)NARROW.addEventListener('change',modal);
function reachable(s){return [].filter.call(s.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[tabindex]:not([tabindex="-1"])'),
  // not the native select behind a dropdown button (tabindex -1, aria-hidden): Tab never lands there
  function(x){return !x.disabled&&x.getClientRects().length&&!x.closest('[hidden],[aria-hidden=true]')&&x.getAttribute('tabindex')!=='-1'})}
// A modal dialog above the drawer (changelog, a password shown once) keeps the focus itself.
document.addEventListener('keydown',function(ev){if(ev.key!=='Tab'||!NARROW.matches||document.querySelector('dialog[open]'))return;var s=openOnes();if(!s)return;
  var all=reachable(s);if(!all.length)return;var a=all[0],z=all[all.length-1],here=document.activeElement;
  if(!s.contains(here)){ev.preventDefault();(ev.shiftKey?z:a).focus();return}
  if(ev.shiftKey&&here===a){ev.preventDefault();z.focus()}else if(!ev.shiftKey&&here===z){ev.preventDefault();a.focus()}});
addEventListener('scroll',function(){if(openOnes())put()},{passive:true});
addEventListener('resize',put);
// If the page came with the drawer already open (link without script or after an error), it moves aside right away.
var s=openOnes();if(s){s.dataset.withoutScript='1';document.body.classList.add('with-drawer');put();
  document.querySelectorAll('[data-drawer-card="'+s.id+'"]').forEach(function(k){k.classList.add('on')})}
})();

// A page opens: its cards come in one after another, 30 ms apart and 300 ms at most, with the calm spring (rule 5). Only
// when the address changes: not on the automatic reload every 30 s and not after saving, where the page stays the same.
(function(){var here=location.pathname,last='';
try{last=sessionStorage.getItem('hb-page')||'';sessionStorage.setItem('hb-page',here)}catch(e){return}
if(last===here||!document.body.animate||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
var curve=getComputedStyle(document.documentElement).getPropertyValue('--spring-calm').trim()||'cubic-bezier(.22,1,.36,1)';
[].slice.call(document.querySelectorAll('main .kpis>*,main .panel:not(.kpi)')).filter(function(el){
  return !el.closest('.tray')&&!el.parentElement.closest('.panel')}).forEach(function(el,i){
  try{el.animate([{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'none'}],{duration:454,easing:curve,delay:Math.min(i*30,300),fill:'backwards'})}catch(e){}})})();
// Messages (style.css “Message”): time by the length of the text (5 to 12 s), the CSS runs the bar and moves it out
// (paused while pointer or focus is on it), this removes it afterwards. × closes it at once. Errors stay until then.
function armToast(d){var b=d.querySelector('.toast-b'),n=(b||d).textContent.length;
  d.style.setProperty('--toast-d',Math.max(5000,Math.min(12000,3000+n*50))+'ms');placeToast(d);
  d.addEventListener('animationend',function(ev){if(ev.target===d&&(ev.animationName==='toast-out'||ev.animationName==='toast-gone'))d.remove()});
  var x=d.querySelector('.toast-x');if(x)x.addEventListener('click',function(){d.classList.add('closing')})}
// Bottom right, but not over an open drawer (its buttons are at the bottom right) or a notice band
// and on a phone not over the save bar.
function placeToast(d){if(innerWidth<=600){d.style.removeProperty('right');d.style.removeProperty('bottom');
    var bar=document.querySelector('.save_bar:not([hidden])');if(bar)d.style.bottom=(innerHeight-bar.getBoundingClientRect().top+8)+'px';return}
  var right=24,bottom=24;
  document.querySelectorAll('.tray:not([hidden]),.side_panel').forEach(function(t){var r=t.getBoundingClientRect();
    if(r.width&&r.height)right=Math.max(right,innerWidth-r.left+12)});
  document.querySelectorAll('.warning_band').forEach(function(b){var r=b.getBoundingClientRect();
    if(r.width&&r.right>innerWidth-right-400)bottom=Math.max(bottom,innerHeight-r.top+8)});
  d.style.right=right+'px';d.style.bottom=bottom+'px'}
document.querySelectorAll('.toast').forEach(armToast);
addEventListener('resize',function(){document.querySelectorAll('.toast').forEach(placeToast)});
// the save bar comes and goes with the first change
document.addEventListener('input',function(){setTimeout(function(){document.querySelectorAll('.toast').forEach(placeToast)})});

// Dialogs with data-instant open on load (e.g. the password of a new account, shown once).
document.querySelectorAll('dialog[data-instant]').forEach(function(d){if(d.showModal)d.showModal()});

// Fields that only apply to one choice (data-at="panel script") are only shown then. The choice is in a field with
// data-controls in the same form.
document.querySelectorAll('select[data-controls]').forEach(function(s){var f=s.form;if(!f)return;
  function show(){f.querySelectorAll('[data-at]').forEach(function(x){x.hidden=x.dataset.at.split(' ').indexOf(s.value)<0})}
  s.addEventListener('change',show);show()});

// Tooltip for buttons that only show an icon: the aria-label, at once with the keyboard. With the mouse the first one
// waits 500 ms; while moving on from button to button the next ones come at once, after 300 ms without a tooltip the
// waiting starts again (warm-up, so passing over does not flicker and searching does not wait every time). Above the button, below when there is no room, never outside the window. Screen readers already read the
// label, so the tooltip is hidden from them. Touch has no hover: there the label must not be the only explanation.
// Only where the icon leaves open what happens or to what (× on a chip, sign out, light/dark, + between ranks). None
// where the icon and its place say it all: ⋮ and other buttons that only open a menu, closing a dialog or drawer.
// Switches name the thing (aria-label “AFK mover”, read with its state), the tooltip says what a click does (data-tip).
(function(){
var tip=null,timer=0,owner=null,gone=0,   // gone: when the last tooltip went away
    NO_TIP='details.menu>summary,[data-level_menu],[data-drawer-close],[data-a=fold],.menu-link,.no-tip';
function folded(el){return document.documentElement.classList.contains('folded')&&el.closest&&el.closest('.side [data-tip]')}
function iconOnly(el){var f=folded(el);if(f)return f;var t=el.closest&&el.closest('button[aria-label],a[aria-label],summary[aria-label]');
  if(!t||t.closest('.dd-list')||t.matches(NO_TIP))return null;
  var text=t.textContent.trim();return !text||/^[^\p{L}\p{N}]$/u.test(text)?t:null}     // no text, or just a sign like ×
function hide(){clearTimeout(timer);owner=null;if(tip){tip.remove();tip=null;gone=Date.now()}}
function show(el){hide();owner=el;var label=el.getAttribute('data-tip')||el.getAttribute('aria-label');if(!label)return;
  if(el.title){el.dataset.title=el.title;el.removeAttribute('title')}      // no second tooltip from the browser
  tip=document.createElement('div');tip.className='tooltip';tip.setAttribute('aria-hidden','true');tip.textContent=label;
  document.body.appendChild(tip);var r=el.getBoundingClientRect(),w=tip.offsetWidth,h=tip.offsetHeight,gap=6,edge=8;
  var top=r.top-gap-h<edge?r.bottom+gap:r.top-gap-h,left=Math.max(edge,Math.min(innerWidth-w-edge,r.left+r.width/2-w/2));
  if(folded(el)){var m=el.closest('.side').getBoundingClientRect();left=m.right+8;top=Math.max(edge,r.top+r.height/2-h/2)}   // folded menu: beside it
  tip.style.top=top+'px';tip.style.left=left+'px'}
document.addEventListener('pointerover',function(ev){if(ev.pointerType!=='mouse')return;var el=iconOnly(ev.target);
  if(el===owner)return;hide();if(!el)return;if(Date.now()-gone<300){show(el);return}
  owner=el;timer=setTimeout(function(){if(owner===el)show(el)},500)});
document.addEventListener('pointerout',function(ev){if(owner&&!owner.contains(ev.relatedTarget))hide()});
document.addEventListener('focusin',function(ev){var el=iconOnly(ev.target);if(el&&el.matches(':focus-visible'))show(el);else hide()});
document.addEventListener('focusout',hide);
document.addEventListener('pointerdown',hide);
document.addEventListener('keydown',function(ev){if(ev.key==='Escape')hide()});
addEventListener('scroll',hide,true);
})();

