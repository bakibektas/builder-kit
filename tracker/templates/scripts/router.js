/* ABOUTME: The kit hub's search box and the router between the home view and one project.
   ABOUTME: Shows search results and opens the entry, project and tab an address names. */
(function(){
var home=document.getElementById("home"),pv=document.getElementById("pview"),baseTitle=document.title,cur=null,ac=null,hk={sel:{},cur:{}};
window.kitTab=function(g,n){if(hk.sel[g])hk.sel[g](n,false,true)};
window.kitSetTitle=function(t){baseTitle=t;var tp=cur===null?null:tpl(cur);document.title=tp?(tp.getAttribute("data-name")||kitT("project"))+" · "+t:t};
function setHash(h){try{if((location.hash||"").slice(1)!==h)history.replaceState(null,"","#"+h)}catch(x){}remember(h)}
/* The hub reopens on the view it was left on: kept in this browser, and through the service in hub-settings.md so a
   new browser or a freshly built page opens there too. A search result's address is a moment, not a view. */
var keepTimer=0;
function remember(h){h=String(h||"home");if(/\/find\//.test(h)||!/^(home|settings(\/[a-z]{1,20})?|project\/[A-Za-z0-9._-]{1,120}(\/[A-Za-z0-9._-]{1,120}){0,3})$/.test(h))return;
kitLs("kit-view-last",h);var svc=window.kitService;if(!svc||!svc.live)return;clearTimeout(keepTimer);
keepTimer=setTimeout(function(){svc.project({kind:"hub",values:[["Dashboard","Last view",h]]})},2000)}
function slug(s){return String(s||"").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,60)||"plan"}
window.kitInit(home,null,{sel:{},cur:{}});
function tpl(key){var ts=document.querySelectorAll("template[data-project]");
for(var i=0;i<ts.length;i++)if(ts[i].getAttribute("data-project")===key)return ts[i];return null}
var qbox=document.getElementById("kit-q"),res=document.getElementById("kit-results"),idx=null,timer=0,lastHit=null;
var KIT_LABEL={decision:kitT("kind decision"),question:kitT("kind question"),lesson:kitT("kind lesson"),task:kitT("kind task"),research:kitT("kind research"),journal:kitT("kind journal")};
function index(){if(idx)return idx;idx=kitPrep(kitJSON("kit-index")||{p:[],r:[]});return idx}
function scope(){if(cur===null)return -1;var p=index().p;for(var i=0;i<p.length;i++)if(p[i][0]===cur)return i;return p.length}
function setScope(){qbox.placeholder=kitT(cur===null?"search all projects":"search this project");if(qbox.value.trim()&&!res.hidden)search()}
var el=kitEl;
/* Record text reaches the page only through textContent and text nodes, never as markup. */
function search(){var q=qbox.value;res.textContent="";if(!q.trim()){res.hidden=true;return}
var ix=index(),out=kitSearch(ix,q,scope(),100),i,j;
res.appendChild(el("p","kcount",!out.n?kitT("no matches"):out.n>out.items.length?kitT("results newest",{n:kitNum(out.n),shown:kitNum(out.items.length)}):kitT(out.n===1?"result one":"results",{n:kitNum(out.n)})));
var ol=el("ol");
for(i=0;i<out.items.length;i++){var it=out.items[i],a=el("a"),meta=el("span","kmeta"),snip=el("div","ksnip");
a.setAttribute("href","#project/"+ix.p[it.p][0]+"/"+it.h);
meta.appendChild(el("span","ktype",KIT_LABEL[it.t]||it.t));meta.appendChild(el("bdi","kproj",ix.p[it.p][1]));snip.dir="auto";var pl=ix.p[it.p][2];if(pl){snip.lang=pl;meta.lastChild.lang=pl}
if(it.d)meta.appendChild(el("span","kdate",kitDay(it.d,true)));if(it.i){var kid=el("bdi","kid",it.i);kid.setAttribute("translate","no");meta.appendChild(kid)}
for(j=0;j<it.s.length;j++)snip.appendChild(it.s[j][1]?el("mark",null,it.s[j][0]):document.createTextNode(it.s[j][0]));
a.appendChild(meta);a.appendChild(snip);var li=el("li");li.appendChild(a);ol.appendChild(li)}
res.appendChild(ol);res.hidden=false}
qbox.addEventListener("input",function(){clearTimeout(timer);timer=setTimeout(search,120)});
qbox.addEventListener("focus",function(){index();if(qbox.value.trim()&&res.hidden)search()});
qbox.addEventListener("keydown",function(ev){if(ev.key==="Escape"){qbox.value="";search();qbox.blur()}
else if(ev.key==="Enter"){clearTimeout(timer);search()}});
document.addEventListener("keydown",function(ev){var t=ev.target,tag=t&&t.tagName;
if(ev.key==="/"&&!ev.ctrlKey&&!ev.metaKey&&!ev.altKey&&tag!=="INPUT"&&tag!=="TEXTAREA"&&tag!=="SELECT"&&!(t&&t.isContentEditable)&&true){ev.preventDefault();qbox.focus();qbox.select()}});
res.addEventListener("click",function(ev){var a=ev.target.closest?ev.target.closest("a"):null;if(!a)return;res.hidden=true;
if(a.getAttribute("href")===location.hash){ev.preventDefault();route()}});
/* Open the card a search result names: pick its grouping, open its tabs and folded sections, then show it. */
function findEntry(aid){if(!/^e[0-9a-f]{10}$/.test(aid))return;var all=pv.querySelectorAll('[data-entry="'+aid+'"]'),n=null,i;
for(i=0;i<all.length;i++){var gm=all[i].closest("[data-gm]");if(!gm||!gm.hidden){n=all[i];break}}
if(!n)n=all[0];if(!n)return;
var gm2=n.closest("[data-gm]");if(gm2&&gm2.hidden){var gb=pv.querySelector('[data-dgctl] button[data-g="'+gm2.getAttribute("data-gm")+'"]');if(gb)gb.click()}
var chain=[];for(var x=n.parentElement;x&&x!==pv;x=x.parentElement){if(x.getAttribute("role")==="tabpanel")chain.push(x);if(x.tagName==="DETAILS")x.open=true}
for(i=chain.length-1;i>=0;i--){var g=chain[i].parentElement,gid=g&&g.getAttribute("data-tabgroup");if(gid&&hk.sel[gid])hk.sel[gid](chain[i].getAttribute("data-panel"),false,false)}
if(n.classList.contains("xr")&&window.kitToggleRow)window.kitToggleRow(n,true);
if(n.hidden){var f=n.closest("[data-filter]");if(f&&f.kitReveal)f.kitReveal(n)}
if(n.tagName==="DETAILS")n.open=true;if(lastHit)lastHit.classList.remove("hit");n.classList.add("hit");lastHit=n;if(n.scrollIntoView)n.scrollIntoView({block:"center"})}
function showHome(){if(ac){ac.abort();ac=null}pv.textContent="";pv.removeAttribute("data-pkey");pv.hidden=true;home.hidden=false;cur=null;document.title=baseTitle;setScope();
if(window.kitSettings)window.kitSettings.hide();if(window.kitHome)window.kitHome.draw()}
/* Settings is a page of its own: home and the project view step aside while it shows. row is the id after the
   page name, from an older link that opened one instruction. */
function showSettings(sec,row){if(!window.kitSettings)return;if(ac){ac.abort();ac=null}pv.textContent="";pv.removeAttribute("data-pkey");pv.hidden=true;home.hidden=true;cur=null;
document.title=kitT("settings")+" · "+baseTitle;setScope();
/* An older address for User personalization opens Instructions, where that group sits, so a saved link still lands on it. */
var focusYou=sec==="you";if(focusYou){sec="instructions";row="";try{history.replaceState(null,"","#settings/instructions")}catch(x){}}
/* Redirect saved instruction links for skills and hooks to the page that can open their row. */
if(row&&window.kitRowPage){var homePage=kitRowPage(row);if(homePage!=="instructions"&&(sec==="instructions"||!sec)){sec=homePage;try{history.replaceState(null,"","#settings/"+sec)}catch(x){}}}
if(row&&window.kitOpenRow)window.kitOpenRow(row);
window.kitSettings.show(sec||"appearance",true);window.scrollTo(0,0);
if(focusYou){var g=document.getElementById("sp-you");if(g&&g.scrollIntoView)g.scrollIntoView({block:"start"})}
else if(row){var opened=document.querySelector(".sp-inst.sp-open");if(opened&&opened.scrollIntoView)opened.scrollIntoView({block:"center"})}
remember("settings"+(sec?"/"+sec:""))}
function openProject(key){if(window.kitSettings)window.kitSettings.hide();if(cur===key){pv.hidden=false;home.hidden=true;return true}var t=tpl(key);if(!t)return false;
if(ac)ac.abort();ac=window.AbortController?new AbortController():null;
pv.textContent="";pv.appendChild(document.importNode(t.content,true));home.hidden=true;pv.hidden=false;cur=key;lastHit=null;setScope();kitLs("kit-last",key);
document.title=(t.getAttribute("data-name")||kitT("project"))+" · "+baseTitle;
var base="project/"+key+"/";
hk={sel:{},cur:{},onTab:function(g,n){
if(g==="proj")setHash(base+(n==="research"&&hk.rvCur?"research/"+hk.rvCur:(n==="decisions"&&hk.cur.dec==="trail"?"trail":n)));
else if(g==="dec")setHash(base+(n==="trail"?"trail":"decisions"))},
onResearchBack:function(){setHash(base+"research")}};
/* An opened plan is part of the address, so a reload or the next visit opens it again. */
pv.addEventListener("toggle",function(ev){var d=ev.target;if(!d.matches||!d.matches("details.plan")||hk.cur.proj!=="plans")return;
if(d.open)setHash(base+"plans/"+slug(d.getAttribute("data-plan")));else if((location.hash||"").indexOf(base+"plans/"+slug(d.getAttribute("data-plan")))>=0)setHash(base+"plans")},ac?{capture:true,signal:ac.signal}:true);
pv.setAttribute("data-pkey",key);window.kitInit(pv,ac?ac.signal:null,hk);if(window.kitHome)window.kitHome.project(pv,key);
if(window.kitProjectView)window.kitProjectView(pv,key,hk);window.scrollTo(0,0);return true}
function route(){var h=(location.hash||"").slice(1);try{h=decodeURIComponent(h)}catch(x){}
var p=h.split("/");
if(p[0]==="settings"){showSettings(p[1]||"",p.slice(2).join("/"));return}
if(p[0]==="project"&&p[1]){if(!openProject(p[1])){showHome();return}
var m=p[2]||"",s=hk.sel;
/* Tasks live inside their plans: an older link to the tasks opens the plans. */
if(m==="tasks")m="plans";
if(m==="find"){findEntry(p[3]||"");return}
if(m==="trail"){if(s.proj)s.proj("decisions",false,false);if(s.dec)s.dec("trail",false,false);return}
if(m==="decisions"){if(s.proj)s.proj("decisions",false,false);if(s.dec&&p.length===3)s.dec("list",false,false);return}
if(m&&s.proj)s.proj(m,false,false);
if(m==="research"&&hk.showView)hk.showView(p.length>3?p.slice(3).join("/"):null);
if(m==="plans"&&p[3]){var ds=pv.querySelectorAll("details.plan");for(var i=0;i<ds.length;i++)if(slug(ds[i].getAttribute("data-plan"))===p[3]){ds[i].open=true;if(ds[i].scrollIntoView)ds[i].scrollIntoView({block:"start"});break}}
remember(h);return}
showHome();remember("home")}
window.addEventListener("hashchange",route);
/* The live refresh merged fresh records into the page: the search index is read again at the next search, and the views
   work out their times, filters, sums and new question cards again. */
document.addEventListener("kit-live",function(ev){idx=null;var added=(ev.detail&&ev.detail.added)||[];window.kitRefresh(home,added);if(cur!==null)window.kitRefresh(pv,added)});
/* Settings loads after this script; it calls back once it can show a #settings address. */
window.kitRouteSettings=function(){var h=(location.hash||"").slice(1);if(/^settings/.test(h))route()};
/* Without an address, the hub opens where it was left; a view that no longer exists opens home. */
if(!location.hash){var last=kitLs("kit-view-last")||(window.kitHome&&window.kitHome.view)||"";if(last&&last!=="home")try{history.replaceState(null,"","#"+last)}catch(x){}}
route();
/* The scroll position of the view on screen comes back with it after a reload. */
(function(){var key="kit-scroll",t=0;try{var o=JSON.parse(kitLs(key)||"null");if(o&&o.h===location.hash)setTimeout(function(){window.scrollTo(0,o.y)},60)}catch(x){}
window.addEventListener("scroll",function(){clearTimeout(t);t=setTimeout(function(){kitLs(key,JSON.stringify({h:location.hash,y:Math.round(window.scrollY)}))},300)},{passive:true})})();
})();
