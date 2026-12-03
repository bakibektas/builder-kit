/* ABOUTME: The kit hub's link to its local service, through which every change is saved and changes on disk arrive.
   ABOUTME: Sends changes one after another and brings news from disk into the page in place, never reloading it. */
/* A saved file sends no requests. The live page includes each file's hash to guard against stale writes. */
/* kitMerge(base, next, live, o) brings live up to date with what changed between base, the render live was built from,
   and next, a fresh render of the same view. Only what differs between base and next is applied, so what a script or
   the person changed on screen stays: open sections, chosen tabs, sort order, hidden rows, typed text.
   o.held lists the parts that hold an edit: they are left alone and listed in r.defer and r.keep. o.skip(node) marks
   nodes never touched, o.atomic(node) nodes replaced whole when they changed, o.take inserts next's own nodes (with
   their listeners) instead of copies, and o.ids false stops ids from identifying nodes. The result r says whether
   anything changed, which nodes were added and whether new content needs a reload to work. */
var kitMerge=(function(){
/* Attributes that name what a node shows, so the node is found again wherever it moved. */
var IDS=["data-key","data-akey","data-entry","data-plan","data-project","data-tab","data-panel","data-tabgroup","data-fig","data-slug","data-gm","data-infofor","data-cat"];
/* Parts a script wires up when a view opens; arriving in new content they need a reload, where the scripts run again. */
var WIRED="[data-tabgroup],[data-filter],[data-lfilter],[data-afilter],[data-dgctl],table[data-sortable],#trailbox,#ptable,.rview";
var PROPS=["value","checked","selected"];
function kids(p){var a=[];for(var c=p.firstChild;c;c=c.nextSibling)a.push(c);return a}
function key(n,o){if(n.nodeType!==1)return"";if(o.ids!==false&&n.id)return"#"+n.id;
for(var i=0;i<IDS.length;i++){var v=n.getAttribute(IDS[i]);if(v)return n.tagName+"["+IDS[i]+"="+v+"]"}return""}
function keys(ns,o){var seen={},out=[];for(var i=0;i<ns.length;i++){var k=key(ns[i],o);if(k){seen["@"+k]=(seen["@"+k]||0)+1;if(seen["@"+k]>1)k+="~"+seen["@"+k]}out.push(k)}return out}
function sig(n,strict){return n.nodeType!==1?"#"+n.nodeType:n.tagName+(strict?"."+(n.getAttribute("class")||"").split(" ")[0]:"")}
/* m[i] is the index in ys of xs[i], or -1. Keyed nodes pair by key wherever they stand; the others pair in order, by tag
   and first class, then by tag alone, so a node a script inserted among them is passed over. */
function match(xs,kx,ys,ky){var m=[],used=[],at={},i,j,p,pass;
for(i=0;i<ys.length;i++)if(ky[i])at["@"+ky[i]]=i;
for(i=0;i<xs.length;i++){m[i]=-1;if(kx[i]&&at.hasOwnProperty("@"+kx[i])){m[i]=at["@"+kx[i]];used[m[i]]=1}}
for(pass=0;pass<2;pass++)for(i=0,j=0;i<xs.length;i++){if(kx[i]||m[i]>=0)continue;var s=sig(xs[i],!pass);
for(p=j;p<ys.length;p++)if(!used[p]&&!ky[p]&&sig(ys[p],!pass)===s){m[i]=p;used[p]=1;j=p+1;break}}
return m}
function same(a,b){if(a.nodeType!==b.nodeType||a.nodeName!==b.nodeName)return false;
if(a.nodeType===3||a.nodeType===8)return a.data===b.data;
if(a.nodeType===1){var at=a.attributes,i;if(at.length!==b.attributes.length)return false;
for(i=0;i<at.length;i++)if(b.getAttribute(at[i].name)!==at[i].value)return false;
for(i=0;i<PROPS.length;i++)if(a[PROPS[i]]!==b[PROPS[i]])return false;
if(a.tagName==="TEMPLATE"&&!same(a.content,b.content))return false}
for(var x=a.firstChild,y=b.firstChild;x||y;x=x.nextSibling,y=y.nextSibling)if(!x||!y||!same(x,y))return false;return true}
function isHeld(o,n){return!!o.held&&o.held.indexOf(n)>=0}
function holds(o,n){var h=o.held||[];for(var i=0;i<h.length;i++)if(n===h[i]||(n.contains&&n.contains(h[i])))return true;return false}
function bring(n,l,o){return o.take?n:(l.ownerDocument||l).importNode(n,true)}
function follows(a,b){for(var x=a.nextSibling;x;x=x.nextSibling)if(x===b)return true;return false}
/* A class list is merged word by word, so a word a script added (a search hit, an open row) stays. */
function attrs(b,n,l){var ch=false,seen={},list=[].slice.call(b.attributes).concat([].slice.call(n.attributes));
for(var i=0;i<list.length;i++){var a=list[i].name;if(seen["@"+a])continue;seen["@"+a]=1;var vb=b.getAttribute(a),vn=n.getAttribute(a);if(vb===vn)continue;ch=true;
if(a==="class"&&vb!==null&&vn!==null){var tb=vb.split(/\s+/),tn=vn.split(/\s+/),out=(l.getAttribute("class")||"").split(/\s+/).filter(function(t){return t&&(tn.indexOf(t)>=0||tb.indexOf(t)<0)});
for(var k=0;k<tn.length;k++)if(tn[k]&&out.indexOf(tn[k])<0)out.push(tn[k]);l.setAttribute("class",out.join(" "))}
else if(vn===null)l.removeAttribute(a);else l.setAttribute(a,vn)}return ch}
/* A field keeps what the person entered: its value follows the file only while it still shows the old one. */
function props(b,n,l,r){for(var i=0;i<PROPS.length;i++){var p=PROPS[i];if(b[p]!==n[p]&&l[p]!==undefined&&l[p]===b[p]){l[p]=n[p];r.changed=true}}}
function node(b,n,l,o,r){
if(b.nodeType!==1){if(b.data!==n.data&&l.data!==n.data){l.data=n.data;r.changed=true}return l}
if(isHeld(o,l)){if(!same(b,n))r.defer.push([b,n]);return l}
if(o.skip&&o.skip(b))return l;
if(b.tagName==="TEMPLATE"||(o.atomic&&o.atomic(b))){if(same(b,n)||same(l,n))return l;if(holds(o,l)){r.defer.push([b,n]);return l}
var c=bring(n,l,o);l.parentNode.replaceChild(c,l);r.added.push(c);r.changed=true;return c}
if(attrs(b,n,l))r.changed=true;props(b,n,l,r);mergeKids(b,n,l,o,r);return l}
function mergeKids(B,N,L,o,r){var bs=kids(B),ns=kids(N),ls=kids(L),kb=keys(bs,o),bn=match(bs,kb,ns,keys(ns,o)),bl=match(bs,kb,ls,keys(ls,o)),
nb=[],nl=[],taken=[],seq=[],i,j,k;
for(i=0;i<bs.length;i++)if(bn[i]>=0)nb[bn[i]]=i;
for(i=0;i<bs.length;i++){var l=bl[i]>=0?ls[bl[i]]:null,n=bn[i]>=0?ns[bn[i]]:null;if(!l)continue;
if(!n){if(holds(o,l)){for(k=i-1;k>=0&&bn[k]<0;k--);r.keep.push([bs[i],N,k>=0?ns[bn[k]]:null])}else{L.removeChild(l);r.changed=true}continue}
seq.push(bl[i]);nl[bn[i]]=node(bs[i],n,l,o,r);taken.push(nl[bn[i]])}
for(j=0;j<ns.length;j++){if(nb[j]!=null)continue;var at=null;
for(k=j-1;k>=0;k--)if(nl[k]&&nl[k].parentNode===L){at=nl[k].nextSibling;break}
if(k<0)for(k=j+1;k<ns.length;k++)if(nl[k]&&nl[k].parentNode===L){at=nl[k];break}
/* What an earlier merge already inserted, while a part waited for an edit to end, is not inserted twice. */
if(at&&taken.indexOf(at)<0&&same(at,ns[j])){nl[j]=at;taken.push(at);continue}
var c=bring(ns[j],L,o);L.insertBefore(c,at);nl[j]=c;taken.push(c);r.added.push(c);r.changed=true;
if(!o.take&&c.nodeType===1&&(c.matches(WIRED)||c.querySelector(WIRED)))r.reload=true}
/* The service's order is taken only while these nodes stand in the order the page received them: a table the person
   sorted keeps their sort. A node holding an edit is never moved, since moving it would take the focus away. */
for(i=1;i<seq.length;i++)if(seq[i]<seq[i-1])return;
var prev=null;for(j=0;j<ns.length;j++){var x=nl[j];if(!x||x.parentNode!==L)continue;
if(prev&&!follows(prev,x)&&!holds(o,x)){L.insertBefore(x,prev.nextSibling);r.changed=true}prev=x}}
function merge(base,next,live,o,r){r=r||{changed:false,added:[],reload:false,defer:[],keep:[]};mergeKids(base,next,live,o||{},r);return r}
/* After a merge, next becomes the base of the one that follows. A part left alone for an edit keeps its old content
   there, so the following merge still finds the change and applies it once the edit has ended. */
merge.patch=function(r){var i,k;for(i=0;i<r.keep.length;i++){k=r.keep[i];k[1].insertBefore(k[0].cloneNode(true),k[2]?k[2].nextSibling:k[1].firstChild)}
for(i=0;i<r.defer.length;i++){k=r.defer[i];if(k[1].parentNode)k[1].parentNode.replaceChild(k[0].cloneNode(true),k[1])}};
return merge})();
(function(){
var live=!!document.querySelector('meta[name="kit-service"]'),st=kitJSON("kit-settings-data")||{},fresh=false;
function api(method,path,body){return fetch(path,{method:method,headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined,cache:"no-store"})
.then(function(r){return r.json().then(function(j){return{ok:r.ok,status:r.status,body:j}})},function(){return{ok:false,status:0,body:{key:"service not running"}}})}
function load(){if(!live)return Promise.resolve({ok:false,status:0,body:{}});return api("GET","/api/state").then(function(r){if(r.ok){st=r.body;fresh=true}return r})}
/* Changes go one after another, so each names the file versions the one before it left; two clicks in quick
   succession would otherwise name the same version and the second would be refused. */
var queue=Promise.resolve(),ver=null;
function send(c){return(fresh?Promise.resolve({ok:true}):load()).then(function(){return api("POST","/api/change",{change:c,base:st.hashes||{}})})
.then(function(r){if(r.ok){st=r.body.state;if(r.body.version)ver=r.body.version}else if(r.status===409)return load().then(function(){return r});return r})}
function change(c){var p=queue.then(function(){return send(c)});queue=p.then(function(){},function(){});return p}
/* An answer, a utility task or a view preference only adds to a file or sets one value, and the service checks the
   record itself, so a file that changed meanwhile is read again and the change tried once more. */
function project(c){return change(c).then(function(r){return r.status===409&&r.body&&r.body.file?load().then(function(){return change(c)}):r})}
function err(b){b=b||{};return b.key?kitT(b.key,b.args||{}):(b.error||kitT("not saved"))}
/* While the page is visible it asks the service every few seconds whether a file it shows changed, and on returning
   to the tab. On news it fetches the fresh page once (the settings fetch the fresh state instead) and merges it into
   what is on screen; the page never reloads by itself. */
var EVERY=4000,timer=0,busy=false,pendPage=false,pendSettings=null,stalePage=false,latest=null,notice=null;
/* The page as the service served it, before any script ran: each update is measured against it. */
var base=live?document.documentElement.cloneNode(true):null;
function typing(a){return !!a&&(a.isContentEditable||a.tagName==="TEXTAREA"||a.tagName==="SELECT"||(a.tagName==="INPUT"&&!/^(button|submit|reset|checkbox|radio|range|color|file|image)$/i.test(a.type||"")))}
/* An edit is a field with the focus, a text area holding unsaved words, or an open dialog or confirmation. The part
   around it (its row, card or section) waits; the rest of the page still updates. */
var PART="tr,li,details,dialog,[role=dialog],[data-kit-ask],[data-answer-draft],.sp-row,.sp-inst,.krow";
function held(){var out=[],a=document.activeElement,i;if(typing(a))out.push(a.closest&&a.closest(PART)||a);
var ts=document.querySelectorAll("textarea");for(i=0;i<ts.length;i++){var t=ts[i];if(t.kitSeen!=null&&t.value!==t.kitSeen&&t.getClientRects().length)out.push(t.closest(PART)||t)}
var ds=document.querySelectorAll("[data-kit-ask]:not([hidden]),[role=dialog]:not([hidden]),dialog[open],.sp-ov:not([hidden])");for(i=0;i<ds.length;i++)out.push(ds[i]);return out}
function settingsOn(){var s=document.getElementById("kit-settings");return!!(s&&!s.hidden&&window.kitSettings)}
function child(root,tag){for(var c=root.firstElementChild;c;c=c.nextElementSibling)if(c.tagName===tag)return c;return null}
function textOf(root,sel){var e=root.querySelector(sel);return e?e.textContent:""}
function code(root){var ss=root.querySelectorAll("script"),t="";for(var i=0;i<ss.length;i++)if(!ss[i].getAttribute("type"))t+=ss[i].textContent;return t}
/* A kit update brings other scripts, styles or interface words, which only a reload can start. */
function newKit(a,b){return code(a)!==code(b)||textOf(a,"#kit-style")!==textOf(b,"#kit-style")||textOf(a,"#kit-ui")!==textOf(b,"#kit-ui")
||(a.querySelector('meta[name="generator"]')||{getAttribute:String}).getAttribute("content")!==(b.querySelector('meta[name="generator"]')||{getAttribute:String}).getAttribute("content")}
function offer(){if(notice){notice.hidden=false;return}notice=document.createElement("button");notice.type="button";notice.className="kit-newver";
notice.textContent=kitT("new version reload");notice.addEventListener("click",function(){location.reload()});document.body.appendChild(notice)}
function tpl(root,k){var ts=root.querySelectorAll("template[data-project]");for(var i=0;i<ts.length;i++)if(ts[i].getAttribute("data-project")===k)return ts[i];return null}
function skip(n){return n.tagName==="META"||n.tagName==="NOSCRIPT"||(n.tagName==="SCRIPT"&&n.getAttribute("type")!=="application/json")}
var ROOT=["lang","dir","data-density","data-motion","data-mode"];
function apply(html){var next=new DOMParser().parseFromString(html,"text/html").documentElement,de=document.documentElement;latest=html;
if(newKit(base,next)){offer();pendPage=false;return}
ROOT.forEach(function(a){var vb=base.getAttribute(a),vn=next.getAttribute(a);if(vb===vn)return;if(vn===null)de.removeAttribute(a);else de.setAttribute(a,vn);
if(a==="data-mode"){if(vn==="light"||vn==="dark")de.setAttribute("data-theme",vn);else de.removeAttribute("data-theme")}});
var o={held:held(),skip:skip},r=kitMerge(child(base,"HEAD"),child(next,"HEAD"),document.head,o);kitMerge(child(base,"BODY"),child(next,"BODY"),document.body,o,r);
/* The open project shows a copy of its template, so the template's change is merged into that copy. */
var pv=document.getElementById("pview"),k=pv&&!pv.hidden&&pv.getAttribute("data-pkey"),bt=k&&tpl(base,k),nt=k&&tpl(next,k);
if(bt&&nt)kitMerge(bt.content,nt.content,pv,o,r);
kitMerge.patch(r);base=next;pendPage=r.defer.length+r.keep.length>0;fresh=false;
if(r.reload)offer();
if(r.changed)document.dispatchEvent(new CustomEvent("kit-live",{detail:{added:r.added}}))}
function page(){stalePage=false;return fetch("/",{cache:"no-store"}).then(function(x){if(!x.ok)throw new Error(String(x.status));return x.text()}).then(apply)}
function settings(){var old=pendSettings||st;return load().then(function(r){if(!r.ok)throw new Error(String(r.status));stalePage=true;
var m=window.kitSettings.refresh(old,st,{held:held()});pendSettings=m&&m.defer.length+m.keep.length?old:null})}
function refresh(){if(busy)return Promise.resolve(false);busy=true;
return(settingsOn()?settings():page()).then(function(){busy=false;return true},function(){busy=false;return false})}
/* A part left alone for an edit takes the change once the edit ends, from what was fetched already. */
function retry(){if(busy)return;if(settingsOn()){if(pendSettings){var m=window.kitSettings.refresh(pendSettings,st,{held:held()});if(m&&!m.defer.length&&!m.keep.length)pendSettings=null}}
else if(stalePage)refresh();else if(pendPage&&latest)apply(latest)}
/* front says the page has just come back to the front: the service then looks again at once at project folders it
   could not read, as after the person allows the hub in macOS's privacy settings. */
function check(front){clearTimeout(timer);timer=0;if(!live||document.visibilityState==="hidden")return Promise.resolve();
return api("GET","/api/changes"+(front===true?"?front=1":"")).then(function(r){var v=r.ok&&r.body&&r.body.version;
if(v&&ver===null)ver=v;else if(v&&v!==ver)return refresh().then(function(ok){if(ok)ver=v});else retry()})
.then(function(){if(document.visibilityState!=="hidden")timer=setTimeout(check,EVERY)})}
if(live){
document.addEventListener("focusin",function(ev){var t=ev.target;if(t&&t.tagName==="TEXTAREA"&&t.kitSeen==null)t.kitSeen=t.value},true);
var soon=function(){if(pendPage||pendSettings||stalePage)setTimeout(retry,300)};
document.addEventListener("focusout",soon,true);document.addEventListener("click",soon,true);
window.addEventListener("hashchange",function(){if(stalePage)setTimeout(retry,0)});
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible")check(true);else{clearTimeout(timer);timer=0}});
/* A window only partly covered by System Settings stays visible, so taking the focus back counts as coming to the front. */
window.addEventListener("focus",function(){check(true)});
check()}
window.kitService={live:live,api:api,load:load,change:change,project:project,err:err,check:check,held:held,state:function(){return st},fresh:function(){return fresh}};
var note=document.getElementById("kit-fileonly");if(note)note.hidden=live})();
