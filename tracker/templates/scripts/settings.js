/* ABOUTME: The kit hub's settings panel and a project's own page.
   ABOUTME: Applies view preferences and themes at once, saves kit settings, answers and utility tasks. */
/*prefs-core*/
/* The settings that only change how the page looks (hub_service.VIEW_PREFERENCES). */
var KIT_VIEW=["Appearance|Theme","Appearance|Mode","Appearance|Accent","Appearance|Font size","Appearance|Density","Appearance|Reduced motion",
"Appearance|Product name","Appearance|Logo","Appearance|Show logo","Dashboard|Default view","Dashboard|Time window","Dashboard|Columns","Dashboard|Sort","Dashboard|Show inactive"];
/* Where a hub-settings.md value goes: through the service when there is one; without it a view preference stays in
   this browser and any other setting becomes text to paste. A view preference never becomes text. */
function kitPrefRoute(sec,lab,live){return live?"service":KIT_VIEW.indexOf(sec+"|"+lab)>=0?"browser":"text"}
/* The text to paste holds one line per setting, with its latest value: a second change replaces the first. */
function kitQueueAdd(queue,key,text){queue[key]=text;return queue}
function kitPasteText(queue,header){var ks=Object.keys(queue);return ks.length?header+"\n\n- "+ks.map(function(k){return queue[k]}).join("\n- "):""}
/*/prefs-core*/
/* Settings: categories on the left, the chosen category on the right. A view preference changes the page at once and
   is kept in hub-settings.md through the service, or in this browser without it; it never becomes text for an
   assistant. A kit setting is saved through the service; without it, it becomes one line of text to paste into the
   assistant's chat, the latest value for each setting. */
(function(){
var ov=document.getElementById("kit-settings"),gear=document.getElementById("kit-gear"),svc=window.kitService,st=svc.state();
var live=svc.live,el=kitEl,curRow=null,cat="appearance",queue={},root=document.documentElement;
var CATS=[["appearance","cat appearance"],["language","cat language"],["dashboard","cat dashboard"],["you","cat you"],["assistants","cat assistants"],["instructions","cat instructions"],["decisions","cat decisions"],["projects","cat projects"],["data","cat data"],["setup","cat setup"],["about","cat about"]];
var COLS=["now","waiting","tasks","decisions","lessons","tokens","last active","assistants"];
function S(){return st.settings||{"Appearance":{},"Dashboard":{},"Data and privacy":{},themes:{}}}
function sync(){st=svc.state()}
function tilde(p){p=String(p||"");var h=String(st.home||"");return h&&p.indexOf(h)===0?"~"+p.slice(h.length).replace(/\\/g,"/"):p}
function hostFiles(){var a=[];for(var i=0;i<(st.hosts||[]).length;i++)a.push(tilde(st.hosts[i].file));return a.join(", ")}
function hubFile(){return tilde((st.paths||{}).hub||"~/.builder/hub-settings.md")}
function colName(c){return kitT("col "+c)}
/* A file name, path or command shows as written: a browser's page translation must not change it. */
function lit(tag,cls,text){var n=el(tag,cls,text);n.setAttribute("translate","no");return n}

/* View preferences kept in this browser, laid over the settings the page was built with when there is no service. */
function overlay(){try{return JSON.parse(kitLs("kit-view")||"{}")||{}}catch(x){return{}}}
function keepView(sec,lab,val){var o=overlay();o[sec]=o[sec]||{};o[sec][lab]=val;kitLs("kit-view",JSON.stringify(o))}
function isView(sec,lab){return KIT_VIEW.indexOf(sec+"|"+lab)>=0}

var sp,page,nav,conn,out,outText,msgEl;
function build(){ov.textContent="";sp=el("div","sp");sp.setAttribute("role","dialog");sp.setAttribute("aria-modal","true");sp.setAttribute("aria-labelledby","sp-title");
var head=el("div","sp-head"),back=el("button","sp-back",kitT("back"));back.type="button";back.addEventListener("click",function(){sp.classList.remove("paged")});
var h=el("h2",null,kitT("settings"));h.id="sp-title";conn=el("span","sp-conn"+(live?" on":""),kitT(live?"saving to files":"saving view only"));
var close=el("button",null,kitT("close"));close.type="button";close.addEventListener("click",hide);head.appendChild(back);head.appendChild(h);head.appendChild(conn);head.appendChild(close);
var bodyEl=el("div","sp-body");nav=el("nav","sp-nav");nav.setAttribute("aria-label",kitT("settings categories"));
for(var i=0;i<CATS.length;i++)(function(c){var b=el("button",null,kitT(c[1]));b.type="button";b.setAttribute("data-cat",c[0]);b.addEventListener("click",function(){show(c[0],true)});nav.appendChild(b)})(CATS[i]);
page=el("section","sp-page");page.tabIndex=-1;
/* The row the user last touched is where a save reports "Saved" or what went wrong. */
function mark(ev){curRow=ev.target.closest?ev.target.closest(".sp-row,.sp-inst"):null}page.addEventListener("click",mark,true);page.addEventListener("change",mark,true);bodyEl.appendChild(nav);bodyEl.appendChild(page);
spNotice=el("div","sp-notice");spNotice.hidden=true;out=outBox();sp.appendChild(head);sp.appendChild(spNotice);sp.appendChild(bodyEl);sp.appendChild(out);ov.appendChild(sp)}
/* The box of text to paste, for kit settings changed without the service: one line per setting, its latest value. */
function outBox(){var o=el("div","sp-out");o.hidden=true;o.appendChild(el("p",null,kitT("not saved yet copy")));
var ta=el("textarea");ta.readOnly=true;ta.setAttribute("aria-label",kitT("changes to paste"));o.appendChild(ta);
var acts=el("div","sp-actions"),copy=el("button",null,kitT("copy text")),clear=el("button",null,kitT("clear"));copy.type=clear.type="button";
copy.addEventListener("click",function(){ta.select();try{navigator.clipboard.writeText(ta.value).then(function(){say(kitT("copied paste settings"),"ok")},function(){document.execCommand("copy")})}catch(x){document.execCommand("copy")}});
clear.addEventListener("click",function(){queue={};refreshOut()});acts.appendChild(copy);acts.appendChild(clear);o.appendChild(acts);o.ta=ta;return o}
var outs=[];function refreshOut(){var t=kitPasteText(queue,kitT("paste header"));
for(var i=0;i<outs.length;i++){outs[i].ta.value=t;outs[i].hidden=!t}}
function open(){if(!sp){build();outs.push(out)}sp.classList.remove("paged");ov.hidden=false;document.body.classList.add("kh-noscroll");show(cat,false);var b=nav.querySelector('[aria-current="page"]');if(b)b.focus();
placeNotices();if(live)svc.load().then(function(r){if(r.ok){sync();show(cat,false);placeNotices()}})}
function hide(){ov.hidden=true;document.body.classList.remove("kh-noscroll");gear.focus()}
gear.addEventListener("click",open);
/* The accent swatch shows the accent of the mode on screen, so the page is drawn again when the system mode changes. */
if(window.matchMedia){var mq=matchMedia("(prefers-color-scheme: dark)");if(mq.addEventListener)mq.addEventListener("change",function(){if(!ov.hidden&&cat==="appearance")show(cat,false)})}
ov.addEventListener("click",function(ev){if(ev.target===ov)hide()});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&!ov.hidden){ev.preventDefault();hide()}});
function say(t,cls){if(msgEl){msgEl.textContent=t;msgEl.className="sp-msg"+(cls?" "+cls:"")}}
function rowSay(where,t,cls){if(!where)return;var m=where.querySelector(".sp-st");if(!m){m=el("span","sp-st");m.setAttribute("aria-live","polite");var l=where.querySelector(".sp-row>label,.sp-row>.sp-lab,.sp-ititle,label");if(l)l.appendChild(m);else where.appendChild(m)}
m.textContent=t;m.className="sp-st"+(cls?" "+cls:"")}
function qkey(c){var k=c.kind;if(k==="hub")return"hub:"+c.values.map(function(v){return v[0]+"|"+v[1]}).join(",");if(k==="you")return"you:"+c.field;
if(k==="assistant")return"assistant:"+c.host+":"+c.field;if(k==="item")return"item:"+c.host+":"+c.key;if(k==="kit")return"kit:"+c.file+":"+c.key;
if(k==="plan-choice")return"choice:"+c.id;if(k==="setup")return"setup:"+c.action;if(k==="project")return"project:"+c.folder;if(k==="project-language")return"plang:"+c.project;return k}
/* One kit setting: saved through the service at once, or its line in the text to paste replaced by this one. where is
   the row that reports the result. */
function send(change,text,done,where){where=where||curRow;
if(!live){kitQueueAdd(queue,qkey(change),text);refreshOut();rowSay(where,kitT("added below"));if(done)done(true);return}
rowSay(where,kitT("saving"));svc.change(change).then(function(r){sync();
if(r.ok){rowSay(where,kitT("saved"),"ok");say("");if(done)done(true);return}
rowSay(where,kitT("not saved"),"err");say(svc.err(r.body),"err");if(!msgEl||!msgEl.isConnected)rowSay(where,svc.err(r.body),"err");if(done)done(false)})}
/* A view preference: shown at once by the caller, then kept. */
function hub(sec,lab,val){S()[sec][lab]=val;var where=curRow;
/* The panel's state is replaced after each save, so the page is drawn again from it here, with this value set. */
if(sec==="Appearance")applyLook();
var route=kitPrefRoute(sec,lab,live);
if(route==="text"||(route==="service"&&!isView(sec,lab))){send({kind:"hub",values:[[sec,lab,val]]},kitT("paste hub",{file:hubFile(),section:sec,label:lab,value:val}));return}
keepView(sec,lab,val);
if(route==="browser"){rowSay(where,kitT("saved in browser"),"ok");return}
/* A view preference sets one value, so a file another program changed meanwhile is read again and the value set on it. */
rowSay(where,kitT("saving"));svc.project({kind:"hub",values:[[sec,lab,val]]}).then(function(r){sync();rowSay(where,r.ok?kitT("saved"):kitT("not saved"),r.ok?"ok":"err");if(!r.ok)say(svc.err(r.body),"err")})}
function row(label,ctl,help){var r=el("div","sp-row"),l=el("label",null,label),tg=ctl.id?ctl:ctl.querySelector?ctl.querySelector("select,input"):null;if(tg&&tg.id)l.htmlFor=tg.id;r.appendChild(l);var w=el("div");w.appendChild(ctl);if(help)w.appendChild(el("div","sp-help",help));r.appendChild(w);return r}
var uid=0;function nid(){return"sp-f"+(++uid)}
function seg(vals,cur,fn,label){var g=el("div","seg");g.setAttribute("role","group");g.setAttribute("aria-label",label);
for(var i=0;i<vals.length;i++)(function(v){var b=el("button",null,v[1]);b.type="button";b.setAttribute("aria-pressed",v[0]===cur?"true":"false");
b.addEventListener("click",function(){var bs=g.querySelectorAll("button");for(var k=0;k<bs.length;k++)bs[k].setAttribute("aria-pressed",bs[k]===b?"true":"false");fn(v[0])});g.appendChild(b)})(vals[i]);return g}
function select(vals,cur,fn){var s=el("select");s.id=nid();for(var i=0;i<vals.length;i++){var o=el("option",null,vals[i][1]);o.value=vals[i][0];if(vals[i][2])o.lang=vals[i][2];if(vals[i][0]===cur)o.selected=true;s.appendChild(o)}s.addEventListener("change",function(){fn(s.value)});return s}
function input(val,type){var i=el("input");i.type=type||"text";i.id=nid();i.value=val==null?"":val;return i}
/* The 21 packs, each listed by its own name and marked with its own language so it is read and spoken correctly. */
function packList(){var ps=(window.KIT_UI&&KIT_UI.packs)||[["en","English"]],a=[];for(var i=0;i<ps.length;i++)a.push([ps[i][0],ps[i][1],ps[i][0]]);return a}
function packName(code){var ps=packList();for(var i=0;i<ps.length;i++)if(ps[i][0]===code)return ps[i][1];return code}
/* A model is picked from a list; Other opens a text field for a name the list does not hold. */
var FAMILIES={claude:["opus","sonnet","haiku"]};
function modelPick(host,role,cur,fn){var w=el("div"),def=role==="Orchestrator"?"host default":"auto",opts=(role==="Orchestrator"?["host default","auto"]:["auto"]).concat(FAMILIES[host]||[]),s=el("select"),o,known=!cur||opts.indexOf(cur)>=0;s.id=nid();
for(var i=0;i<opts.length;i++){o=el("option",null,opts[i]==="host default"?kitT("model host default"):opts[i]==="auto"?kitT("model auto"):opts[i]);o.value=opts[i];if(opts[i]===(cur||def))o.selected=true;s.appendChild(o)}
o=el("option",null,kitT("other model"));o.value="";if(!known)o.selected=true;s.appendChild(o);
var t=input(known?"":cur);t.className="sp-other";t.hidden=known;t.setAttribute("aria-label",kitT("model name",{role:kitT("role "+role.toLowerCase())}));
s.addEventListener("change",function(){t.hidden=s.value!=="";if(s.value)fn(s.value);else t.focus()});
t.addEventListener("change",function(){if(t.value.trim())fn(t.value.trim())});w.appendChild(s);w.appendChild(t);return w}
function button(t,fn,cls){var b=el("button",cls||null,t);b.type="button";b.addEventListener("click",fn);return b}
/* Appearance shows at once on this page. Every theme's tokens and logo are in the page (hub_service.page_theme), so
   choosing one replaces the theme's style sheet; the accent and the text size are a small sheet of their own. */
var TH=kitJSON("kit-themes")||{themes:{},current:"default",brand_logo:""};
var DARK_SEL=["@media (prefers-color-scheme:dark){:root:not([data-theme=\"light\"]){","}}",":root[data-theme=\"dark\"]{","}"];
/* A token value as hub_theme.value_ok allows it, so a typed value can never leave its rule. */
function tokenOk(v){v=String(v||"");return/^[A-Za-z0-9 #%.,()'"+\-*\/_]{1,400}$/.test(v)&&!/url\(|expression|\/\*/i.test(v)&&!(v.split('"').length%2===0)&&!(v.split("'").length%2===0)}
/* The sheet hub_theme.css(overlay=True) writes: a value for both modes is repeated under the dark selectors, and a
   value for one mode applies only in that mode. */
function overlayCss(all,light,dark){function d(o){var a=[];for(var k in o)if(/^--kh-[a-z0-9-]+$/.test(k)&&tokenOk(o[k]))a.push(k+":"+o[k]);return a.join(";")}
var A=d(all),L=d(light),D=d(dark),out="";if(A)out+=":root{"+A+"}"+DARK_SEL[0]+A+DARK_SEL[1]+DARK_SEL[2]+A+DARK_SEL[3];
if(L)out+="@media not (prefers-color-scheme:dark){:root:not([data-theme=\"dark\"]){"+L+"}}:root[data-theme=\"light\"]{"+L+"}";
if(D)out+=DARK_SEL[0]+D+DARK_SEL[1]+DARK_SEL[2]+D+DARK_SEL[3];return out}
function lookCss(ap){var o={};if(/^#[0-9a-fA-F]{6}$/.test(ap["Accent"]||"")){o["--kh-accent"]=ap["Accent"];o["--kh-focus-color"]=ap["Accent"]}
if(/^\d{2}$/.test(ap["Font size"]||""))o["--kh-size-base"]=ap["Font size"]+"px";return overlayCss(o,{},{})}
function tokensCss(){var t=S()["Token overrides"]||{};return overlayCss(t.all||{},t.light||{},t.dark||{})}
function themeName(){var t=S()["Appearance"]["Theme"];if(t==="quiet")t="default";return TH.themes[t]?t:"default"}
function logoMarkup(){var ap=S()["Appearance"];if(ap["Logo"]==="brand"&&TH.brand_logo)return TH.brand_logo;var t=TH.themes[themeName()];return t?t.logo:""}
/* A logo is markup the tracker already cleaned (hub_theme.sanitize_svg), or an image holding a PNG. It is parsed as
   an SVG document and copied in, never written as HTML. */
function setLogo(box,markup){box.textContent="";if(!markup)return false;
if(/^<img /.test(markup)){var m=/src="(data:image\/png;base64,[A-Za-z0-9+\/=]+)"/.exec(markup);if(!m)return false;var im=document.createElement("img");im.alt="";im.src=m[1];box.appendChild(im);return true}
var doc=null;try{doc=new DOMParser().parseFromString(markup,"image/svg+xml")}catch(x){return false}
var svg=doc&&doc.documentElement;if(!svg||svg.nodeName!=="svg")return false;box.appendChild(document.importNode(svg,true));return true}
function productName(){var n=S()["Appearance"]["Product name"];return n&&n!=="Kit hub"?n:kitT("kit hub")}
function applyBrand(){var ap=S()["Appearance"],box=document.getElementById("kit-logo"),name=document.getElementById("kit-product");if(!box)return;
var shown=ap["Show logo"]!=="no"&&setLogo(box,logoMarkup());box.hidden=!shown;box.parentNode.classList.toggle("has-logo",!!shown);
if(name)name.textContent=productName();if(window.kitSetTitle)window.kitSetTitle(productName())}
function applyLook(){var ap=S()["Appearance"],t=TH.themes[themeName()];
document.getElementById("kit-theme").textContent=t?t.css:"";document.getElementById("kit-look").textContent=lookCss(ap);document.getElementById("kit-tokens").textContent=tokensCss();
if(ap["Mode"]==="light"||ap["Mode"]==="dark")root.setAttribute("data-theme",ap["Mode"]);else root.removeAttribute("data-theme");
root.setAttribute("data-density",ap["Density"]);root.setAttribute("data-motion",ap["Reduced motion"]);applyBrand();if(window.kitHome)window.kitHome.draw()}
function applyDash(){var d=S()["Dashboard"],K=window.kitHome;if(!K)return;K.setDefault(d["Time window"]);K.setWindow(d["Time window"]);
K.setColumns(String(d["Columns"]||"").split(",").map(function(x){return x.trim()}));K.setShow(d["Show inactive"]==="yes"?"all":"active");K.sort(d["Sort"])}
function firstSentence(t){t=String(t||"").replace(/\*\*/g,"").replace(/`/g,"").replace(/\s+/g," ").trim();var m=/^.*?[.!?:](?=\s|$)/.exec(t);
var f=m?m[0]:t;return f.length>140?f.slice(0,139)+"…":f}
/* The accent on screen: the theme's own for the mode shown when Accent follows the theme. */
function themeAccent(){var v=getComputedStyle(root).getPropertyValue("--kh-accent").trim();return/^#[0-9a-fA-F]{6}$/.test(v)?v:"#1b5fcc"}
/* A setting that is on or off, drawn as a switch. */
function toggle(on,fn){var c=el("input","kh-switch");c.type="checkbox";c.id=nid();c.checked=!!on;c.addEventListener("change",function(){fn(c.checked)});return c}
function noHosts(p,key){if((st.hosts||[]).length)return false;p.appendChild(el("p","sp-help",kitT(key||"no global file")));return true}
/* The same time window control as by the figures, for the default the hub opens with. */
function windowPick(cur,fn){var box=el("div","wctl on");box.setAttribute("role","group");box.setAttribute("aria-label",kitT("time window"));
var g=el("span","seg");box.appendChild(g);
[7,30,90].forEach(function(n){var b=el("button",null,kitWinLabel(n));b.type="button";b.setAttribute("data-win",String(n));g.appendChild(b)});
var l=el("label","wnum"),i=el("input");i.type="number";i.min="1";i.max="3650";i.step="1";i.setAttribute("data-wnum","");i.setAttribute("aria-label",kitT("number of days"));i.id=nid();
l.appendChild(i);l.appendChild(el("span",null,kitT("days unit")));box.appendChild(l);var all=el("button",null,kitT("all time button"));all.type="button";all.setAttribute("data-win","all");g.appendChild(all);
var w=kitWinParse(cur)||30;kitWinCtl(box,function(){return w},function(n){if(n){w=n;fn(String(n))}});return box}
/* ---- kit texts, differences, integrity notices and the Kit setup page */
var KINDS=["core","roles","skills","protocol","hooks","language"],HOSTS={claude:"Claude Code",codex:"Codex",antigravity:"Antigravity CLI"};
function hostLabel(k){var hs=st.hosts||[];for(var i=0;i<hs.length;i++)if(hs[i].key===k)return hs[i].label;return HOSTS[k]||k}
/* Lines only in a, lines only in b and lines in both, in order: [[" "|"-"|"+", line]]. The common start and end are cut
   first, so a long file with one changed paragraph stays cheap; a middle too large to compare shows whole. */
function diffLines(a,b){a=String(a==null?"":a).replace(/\r\n/g,"\n").split("\n");b=String(b==null?"":b).replace(/\r\n/g,"\n").split("\n");
var s=0,i,j,out=[];while(s<a.length&&s<b.length&&a[s]===b[s])s++;var ea=a.length,eb=b.length;while(ea>s&&eb>s&&a[ea-1]===b[eb-1]){ea--;eb--}
for(i=0;i<s;i++)out.push([" ",a[i]]);var A=a.slice(s,ea),B=b.slice(s,eb),n=A.length,m=B.length;
if(n*m>1500000){for(i=0;i<n;i++)out.push(["-",A[i]]);for(j=0;j<m;j++)out.push(["+",B[j]])}
else{var L=[];for(i=0;i<=n;i++)L.push(new Int32Array(m+1));
for(i=n-1;i>=0;i--)for(j=m-1;j>=0;j--)L[i][j]=A[i]===B[j]?L[i+1][j+1]+1:Math.max(L[i+1][j],L[i][j+1]);
i=0;j=0;while(i<n&&j<m){if(A[i]===B[j]){out.push([" ",A[i]]);i++;j++}else if(L[i+1][j]>=L[i][j+1]){out.push(["-",A[i]]);i++}else{out.push(["+",B[j]]);j++}}
while(i<n)out.push(["-",A[i++]]);while(j<m)out.push(["+",B[j++]])}
for(i=ea;i<a.length;i++)out.push([" ",a[i]]);return out}
/* A unified difference as the installer writes it, read back into the same rows. */
function unifiedRows(t){return String(t||"").replace(/\r\n/g,"\n").split("\n").filter(function(l,i,all){return l||i<all.length-1}).map(function(l){
var c=l.charAt(0);return/^(---|\+\+\+) /.test(l)?null:c==="@"?["@",l]:c==="+"?["+",l.slice(1)]:c==="-"?["-",l.slice(1)]:[" ",c===" "?l.slice(1):l]}).filter(function(r){return r})}
/* The rows of a difference, three lines of context around each change; from and to name the two sides. */
function diffBox(rows,from,to){var box=el("div","kdiff"),leg=el("p","kdiff-leg");
var a=el("span","kd-key kd-del"),b=el("span","kd-key kd-add");a.appendChild(el("b",null,"-"));a.appendChild(document.createTextNode(" "+from));
b.appendChild(el("b",null,"+"));b.appendChild(document.createTextNode(" "+to));leg.appendChild(a);leg.appendChild(b);box.appendChild(leg);
var keep={},i,k,any=false;for(i=0;i<rows.length;i++)if(rows[i][0]!==" "){any=true;for(k=i-3;k<=i+3;k++)keep[k]=1}
if(!any){box.appendChild(el("p","sp-help",kitT("diff same")));return box}
var lines=el("div","kd-lines"),gap=0;lines.setAttribute("translate","no");
function flush(){if(gap){lines.appendChild(el("div","kd-gap",kitT("unchanged lines",{n:kitNum(gap)})));gap=0}}
for(i=0;i<rows.length;i++){if(!keep[i]){gap++;continue}flush();var r=rows[i],d=el("div","kd"+(r[0]==="+"?" kd-add":r[0]==="-"?" kd-del":r[0]==="@"?" kd-hunk":""));
d.appendChild(el("span","kd-sign",r[0]==="+"||r[0]==="-"?r[0]:""));var t=el("span","kd-text",r[1]||" ");t.dir="auto";d.appendChild(t);lines.appendChild(d)}
flush();box.appendChild(lines);return box}
/* A toggle that shows a difference built on demand, so a long file is compared only when someone asks. */
function diffToggle(make){var w=el("div","kd-wrap"),b=button(kitT("show difference"),function(){if(box){box.remove();box=null;b.textContent=kitT("show difference");b.setAttribute("aria-expanded","false");return}
box=make();w.appendChild(box);b.textContent=kitT("hide difference");b.setAttribute("aria-expanded","true")},"ghost"),box=null;b.setAttribute("aria-expanded","false");w.appendChild(b);return w}
/* A long text the state stores once for every assistant that has it (hub_service.state). */
function textOf(it){return it.tref?((st.texts||{})[it.tref]||""):it.text||""}
function itemTitle(it){return it.tkey?kitT(it.tkey,it.targs||{}):it.title||it.name}
function itemSummary(it){return it.summary_key?kitT(it.summary_key):it.summary||""}
/* One kit text in the Instructions list: its title, rail, mark, summary and an editor that saves, cancels or resets. */
function instRow(e,h){var it=e.it,core=e.src==="core",li=el("li","sp-inst"+(it.status!=="default"?" "+it.status:"")),head=el("div","sp-ihead");
var title=el("span","sp-ititle",core?(it.item?kitT("instr "+it.item):firstSentence(it.text||it.default)):itemTitle(it));if(core?!it.item:!it.tkey)title.dir="auto";head.appendChild(title);
if(it.rail){var rm=el("span","sp-railmark",kitT("rail mark"));rm.title=kitT("rail "+it.rail);head.appendChild(rm)}
var MARK={changed:kitT("badge changed"),added:kitT("badge added"),removed:kitT("badge removed")};if(MARK[it.status])head.appendChild(el("span","sp-badge "+it.status,MARK[it.status]));
var ed=el("div","sp-ibody");ed.hidden=true;
var eb=button(kitT(it.status==="removed"?"put back":"edit"),function(){if(it.status==="removed"){go(true,false);return}ed.hidden=!ed.hidden;eb.setAttribute("aria-expanded",ed.hidden?"false":"true");if(!ed.hidden)ta.focus()},"sp-edit");
eb.setAttribute("aria-expanded","false");if(!it.too_long)head.appendChild(eb);li.appendChild(head);
var sum=el("p","sp-isum",core?(it.item?kitT("instr "+it.item+" summary"):kitT("own instruction")):itemSummary(it));if(!core&&!it.summary_key)sum.dir="auto";li.appendChild(sum);
if(it.too_long)li.appendChild(el("p","sp-help",kitT("kit text too long",{file:tilde(it.path)})));
if(!core&&!it.key)li.appendChild(lit("p","sp-ipath",tilde(it.path)));
var ta=el("textarea");ta.value=textOf(it)||it.default;ta.dir="auto";ta.rows=Math.min(18,Math.max(5,(ta.value.match(/\n/g)||[]).length+1));
if(it.kind==="hooks"){ta.className="kcode";ta.dir="ltr";ta.spellcheck=false}ta.setAttribute("aria-label",kitT("instruction text"));ed.appendChild(ta);
/* Changed text compares with the kit's own; while editing, the comparison is with what is in the box now. */
if(it.default&&it.status!=="removed")ed.appendChild(diffToggle(function(){return diffBox(diffLines(it.default,ta.value),kitT("diff kit"),kitT("diff yours"))}));
var acts=el("div","sp-actions"),conf=el("div","sp-confirm");conf.hidden=true;
function go(reset,ok){if(it.rail&&!ok){conf.textContent="";conf.appendChild(el("span",null,kitT("rail confirm",{rail:kitT("rail "+it.rail)})+" "));
conf.appendChild(button(kitT("save anyway"),function(){conf.hidden=true;go(reset,true)}));conf.appendChild(document.createTextNode(" "));conf.appendChild(button(kitT("cancel"),function(){conf.hidden=true}));conf.hidden=false;return}
var first=String(textOf(it)||it.default||"").split("\n")[0].slice(0,80),txt=reset?it.default:ta.value;curRow=li;
var change=core?{kind:"item",host:h.key,key:it.key,text:ta.value,reset:!!reset,confirm:!!ok}:{kind:"kit",file:it.file,key:it.key,text:ta.value,reset:!!reset,confirm:!!ok};
var paste=core?kitT(it.status==="removed"?"paste put back":reset?"paste reset":"paste replace",{file:tilde(h.file),first:first})
:kitT(it.status==="removed"?"paste kit put back":reset?"paste kit reset":"paste kit replace",{file:tilde(it.path),first:first});
send(change,paste+"\n\n"+(txt||"")+"\n",function(saved){if(saved&&live)show("instructions",false)},li)}
acts.appendChild(button(kitT("save"),function(){go(false,false)},"primary"));
acts.appendChild(button(kitT("cancel"),function(){ta.value=textOf(it)||it.default;ed.hidden=true;eb.setAttribute("aria-expanded","false")}));
if(it.default&&it.status==="changed")acts.appendChild(button(kitT("reset to kit"),function(){ta.value=it.default;go(true,false)}));
ed.appendChild(acts);li.appendChild(conf);li.appendChild(ed);return li}
/* The integrity notice: kit texts changed outside the hub and the kit's routines, each with a Review button. Empty
   until change tracking (the manifest) exists, so a fresh install shows nothing. */
/* In the settings panel the notice folds to its title line, so the settings keep their room. */
function noticeBox(folded){var I=st.integrity||{},its=I.items||[];if(!its.length)return null;var one=its.length===1,title=kitT(one?"integrity title one":"integrity title",{n:kitNum(its.length)});
var box=el(folded?"details":"section","kh-note knotice");box.setAttribute("aria-label",kitT("integrity label"));
box.appendChild(el(folded?"summary":"p","knotice-title",title));
box.appendChild(el("p","knotice-help",kitT("integrity help")));var ul=el("ul","knotice-list");
its.forEach(function(it){var li=el("li"),w=el("div","kn-what");w.appendChild(el("span","kn-title",it.title||it.file.split(/[\\\/]/).pop()));
w.appendChild(el("span","sp-badge changed",kitT("change "+it.change)));li.appendChild(w);
var meta=el("div","kn-meta");meta.appendChild(lit("span","kn-file",tilde(it.file)));meta.appendChild(el("span",null,hostLabel(it.host)));
if(it.when)meta.appendChild(el("span",null,kitT("noticed when",{when:kitDay(it.when,true)})));li.appendChild(meta);
li.appendChild(button(kitT("review change"),function(){repair(it)}));ul.appendChild(li)});box.appendChild(ul);return box}
function placeNotices(){var home=document.getElementById("home");if(home){var old=home.querySelector(".knotice");if(old)old.remove();var n=noticeBox();if(n)home.insertBefore(n,home.firstChild)}
if(spNotice){spNotice.textContent="";var m=noticeBox(true);spNotice.hidden=!m;if(m)spNotice.appendChild(m)}}
var spNotice=null;
/* The repair dialog for one change: the difference, then the owner's three choices. Nothing is repaired without one. */
var rov=null;function repair(it){if(!rov){rov=el("div","sp-ov");rov.id="kit-repair";document.body.appendChild(rov);
rov.addEventListener("click",function(ev){if(ev.target===rov)closeR()});document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&rov&&!rov.hidden){ev.preventDefault();ev.stopImmediatePropagation();closeR()}},true)}
var back=document.activeElement;function closeR(){rov.hidden=true;if(ov.hidden&&pov.hidden)document.body.classList.remove("kh-noscroll");if(back&&back.focus)back.focus()}
rov.textContent="";var box=el("div","sp psp krepair");box.setAttribute("role","dialog");box.setAttribute("aria-modal","true");box.setAttribute("aria-labelledby","kr-title");
var head=el("div","sp-head"),h=el("h2",null,kitT("repair title"));h.id="kr-title";head.appendChild(h);head.appendChild(el("span","sp-conn",hostLabel(it.host)));
head.appendChild(button(kitT("close"),closeR));box.appendChild(head);var pg=el("section","sp-page");box.appendChild(pg);
var f=el("p","sp-files");f.appendChild(lit("span",null,tilde(it.file)));pg.appendChild(f);
pg.appendChild(el("p","sp-help",kitT("change "+it.change)+(it.when?". "+kitT("noticed when",{when:kitDay(it.when,true)}):"")));
var against=it.approved!=null?"approved":"kit",diffAt=el("div");
if(it.approved!=null&&it.kit!=null)pg.appendChild(row(kitT("compare with"),seg([["approved",kitT("diff approved")],["kit",kitT("diff kit")]],against,function(v){against=v;draw()},kitT("compare with"))));
function draw(){diffAt.textContent="";if(it.current==null){diffAt.appendChild(el("p","sp-help",kitT("text missing")));return}
var base=against==="approved"?it.approved:it.kit;if(base==null)return;diffAt.appendChild(diffBox(diffLines(base,it.current),kitT(against==="approved"?"diff approved":"diff kit"),kitT("diff current")))}
draw();pg.appendChild(diffAt);
var msg=el("p","sp-msg");msg.setAttribute("aria-live","polite");
[["accept",true],["approved",it.approved!=null],["kit",it.kit!=null]].forEach(function(c){var r=el("div","kr-choice"),b=button(kitT("repair "+c[0]),function(){var file=tilde(it.file);
if(!live){kitQueueAdd(queue,"repair:"+it.id,kitT("paste repair "+c[0],{file:file}));refreshOut();msg.textContent=kitT("added below");msg.className="sp-msg";return}
msg.textContent=kitT("saving");svc.change({kind:"repair",item:it.id,action:c[0]}).then(function(res){sync();msg.textContent=res.ok?kitT("saved"):svc.err(res.body);msg.className="sp-msg"+(res.ok?" ok":" err");if(res.ok)placeNotices()})},c[0]==="accept"?"primary":null);
b.disabled=!c[1];r.appendChild(b);r.appendChild(el("p","sp-help",kitT("repair "+c[0]+" help")));pg.appendChild(r)});
pg.appendChild(msg);var o=outBox();outs.push(o);box.appendChild(o);refreshOut();
rov.appendChild(box);rov.hidden=false;document.body.classList.add("kh-noscroll");var fb=box.querySelector(".kr-choice button:not([disabled])");if(fb)fb.focus()}
/* The plan: conflicts first, each with the owner's choice, then every other action with its target, reason and
   difference. Apply stays off while a conflict has no choice. */
function planView(p,P,S){var acts=P.actions||[],conf=acts.filter(function(a){return a.conflict}),rest=acts.filter(function(a){return!a.conflict}),file=tilde(S.plan_file);
p.appendChild(el("p","kplan-head",kitT("plan for",{kind:kitT("plan kind "+P.kind),version:P.kit_version||kitT("unknown"),when:P.created?kitDay(P.created,true):kitT("unknown")})));
if(P.from_version)p.appendChild(el("p","sp-help",kitT("plan from",{version:P.from_version})));
if(P.project){var pp=el("p","sp-help");pp.appendChild(document.createTextNode(kitT("plan project")+" "));pp.appendChild(lit("span",null,tilde(P.project)));p.appendChild(pp)}
var fl=el("p","sp-files");fl.appendChild(lit("span",null,file));p.appendChild(fl);
var choices={},apply,need;conf.forEach(function(a){choices[a.id]=a.choice});
function ready(){var open=conf.filter(function(a){return!choices[a.id]}).length;apply.disabled=open>0;need.hidden=!open}
if(conf.length){p.appendChild(el("h5","kplan-sub",kitT("plan conflicts",{n:kitNum(conf.length)})));p.appendChild(el("p","sp-help",kitT("conflict help")));
var cl=el("ul","kplan");conf.forEach(function(a){var li=actRow(a),g=seg(a.choices.map(function(c){return[c,kitT("choice "+c)]}),a.choice,function(v){choices[a.id]=v;ready();
send({kind:"plan-choice",id:a.id,choice:v},kitT("paste choice",{file:file,target:a.target,choice:kitT("choice "+v)}),null,li)},kitT("choice label",{target:a.target}));
g.classList.add("kplan-choice");li.insertBefore(g,li.querySelector(".kd-wrap"));cl.appendChild(li)});p.appendChild(cl)}
p.appendChild(el("h5","kplan-sub",kitT("plan actions",{n:kitNum(rest.length)})));
if(!rest.length)p.appendChild(el("p","empty",kitT("no actions")));
var al=el("ul","kplan");rest.forEach(function(a){al.appendChild(actRow(a))});p.appendChild(al);
var bar=el("div","sp-actions");apply=button(kitT("apply plan"),function(){send({kind:"setup",action:"apply"},kitT("paste apply",{file:file}),null,bar)},"primary");
var verify=button(kitT("verify install"),function(){send({kind:"setup",action:"verify"},kitT("paste verify"),null,bar)});
need=el("span","sp-help",kitT("apply needs choices"));bar.appendChild(apply);bar.appendChild(verify);bar.appendChild(need);p.appendChild(bar);
p.appendChild(el("p","sp-help",kitT("apply help")));ready()}
function actRow(a){var li=el("li","kplan-row"),top=el("div","kplan-top");top.appendChild(el("span","sp-badge kact "+a.action,kitT("act "+a.action)));
top.appendChild(lit("span","kplan-target",tilde(a.target)));if(a.host)top.appendChild(el("span","muted",hostLabel(a.host)));li.appendChild(top);
if(a.reason){var r=el("p","kplan-reason",a.reason);r.dir="auto";li.appendChild(r)}
if(a.diff)li.appendChild(diffToggle(function(){return diffBox(unifiedRows(a.diff),kitT("diff now"),kitT("diff after"))}));return li}
var PAGES={
appearance:function(p){var ap=S()["Appearance"],names=Object.keys(TH.themes);if(!names.length)names=["default"];
p.appendChild(el("h3",null,kitT("cat appearance")));p.appendChild(el("p","sp-help",kitT("view help")));
var opts=names.map(function(n){var t=TH.themes[n]||{};return[n,(t.title||n)+(t.source==="user"?" ("+kitT("your theme")+")":t.source==="settings"?" ("+kitT("settings theme")+")":"")]});
/* With Accent following the theme, the swatch shows the accent of the theme and mode on screen. */
function swatch(){if(ap["Accent"]==="theme")col.value=themeAccent()}
p.appendChild(row(kitT("theme"),select(opts,themeName(),function(v){ap["Theme"]=v;applyLook();swatch();hub("Appearance","Theme",v)}),
kitT("theme help",{folder:tilde((st.brand||{}).themes_folder||"~/.builder/themes")})));
p.appendChild(row(kitT("light or dark"),seg([["system",kitT("follow system")],["light",kitT("light")],["dark",kitT("dark")]],ap["Mode"],function(v){ap["Mode"]=v;applyLook();swatch();hub("Appearance","Mode",v)},kitT("light or dark"))));
var col=input(ap["Accent"]!=="theme"?ap["Accent"]:themeAccent(),"color"),useTheme=button(kitT("use theme colour"),function(){ap["Accent"]="theme";applyLook();hub("Appearance","Accent","theme");col.value=themeAccent()});
col.addEventListener("change",function(){ap["Accent"]=col.value;applyLook();hub("Appearance","Accent",col.value)});var cw=el("div","sp-actions tight");cw.appendChild(col);cw.appendChild(useTheme);
p.appendChild(row(kitT("accent colour"),cw,kitT("accent help")));
p.appendChild(row(kitT("text size"),select(["13","14","15","16","17","18"].map(function(v){return[v,kitT("px",{n:kitNum(+v)})]}),ap["Font size"],function(v){ap["Font size"]=v;applyLook();hub("Appearance","Font size",v)})));
p.appendChild(row(kitT("density"),seg([["comfortable",kitT("comfortable")],["compact",kitT("compact")]],ap["Density"],function(v){ap["Density"]=v;applyLook();hub("Appearance","Density",v)},kitT("density"))));
p.appendChild(row(kitT("reduce motion"),seg([["system",kitT("follow system")],["on",kitT("on")],["off",kitT("off")]],ap["Reduced motion"],function(v){ap["Reduced motion"]=v;applyLook();hub("Appearance","Reduced motion",v)},kitT("reduce motion"))));
/* White label: the name and logo in the header and the page title. */
p.appendChild(el("h4",null,kitT("brand heading")));p.appendChild(el("p","sp-help",kitT("brand help")));
var nm=input(ap["Product name"]||"Kit hub");nm.maxLength=40;nm.addEventListener("change",function(){var v=nm.value.trim();
if(!v||v.length>40||/[<>{}\u0000-\u001f]/.test(v)){nm.setCustomValidity(kitT("product name rule"));if(nm.reportValidity)nm.reportValidity();return}
nm.setCustomValidity("");ap["Product name"]=v;applyLook();hub("Appearance","Product name",v)});
p.appendChild(row(kitT("product name"),nm,kitT("product name help")));
var brandPath=tilde(((st.brand||{}).folder||"~/.builder/brand")+"/logo.svg");
p.appendChild(row(kitT("logo"),seg([["theme",kitT("logo of theme")],["brand",kitT("logo of brand")]],ap["Logo"],function(v){ap["Logo"]=v;applyLook();hub("Appearance","Logo",v)},kitT("logo")),
TH.brand_logo?kitT("logo brand found",{file:brandPath}):kitT("logo brand missing",{file:brandPath})));
var sw=toggle(ap["Show logo"]!=="no",function(on){ap["Show logo"]=on?"yes":"no";applyLook();hub("Appearance","Show logo",ap["Show logo"])});
p.appendChild(row(kitT("show logo"),sw));
/* Token overrides: single design tokens set in hub-settings.md, laid over the theme. */
p.appendChild(el("h4",null,kitT("token overrides")));p.appendChild(el("p","sp-help",kitT("token overrides help")));
var ov=S()["Token overrides"]||{},list=el("div","sp-tokens"),MODES=[["all",kitT("both modes")],["light",kitT("light")],["dark",kitT("dark")]],any=false;
MODES.forEach(function(m){var o=ov[m[0]]||{};Object.keys(o).sort().forEach(function(k){any=true;var r=el("div","sp-token");r.appendChild(lit("code",null,k));
r.appendChild(el("span","muted",m[1]));r.appendChild(lit("code",null,o[k]));
r.appendChild(button(kitT("remove"),function(){var c={kind:"token",mode:m[0],token:k,value:""};send(c,kitT("paste token remove",{file:hubFile(),label:(m[0]==="all"?"":m[0]+" ")+k}),function(ok){if(ok&&live){sync();applyLook();show("appearance",false)}},r)},"ghost"));list.appendChild(r)})});
if(!any)list.appendChild(el("p","empty",kitT("no token overrides")));p.appendChild(list);
var tk=input("");tk.placeholder="--kh-accent";tk.setAttribute("aria-label",kitT("token name"));var tv=input("");tv.placeholder="#336699";tv.setAttribute("aria-label",kitT("token value"));
var tm=select(MODES,"all",function(){});tm.setAttribute("aria-label",kitT("token mode"));
var add=button(kitT("add override"),function(){var k=tk.value.trim(),v=tv.value.trim();
if(!/^--kh-[a-z0-9]+(-[a-z0-9]+)*$/.test(k)){tk.setCustomValidity(kitT("token name rule"));if(tk.reportValidity)tk.reportValidity();return}tk.setCustomValidity("");
if(!tokenOk(v)){tv.setCustomValidity(kitT("token value rule"));if(tv.reportValidity)tv.reportValidity();return}tv.setCustomValidity("");
send({kind:"token",mode:tm.value,token:k,value:v},kitT("paste token",{file:hubFile(),label:(tm.value==="all"?"":tm.value+" ")+k,value:v}),function(ok){if(ok&&live){sync();applyLook();show("appearance",false)}},addRow)});
var tw=el("div","sp-actions tight");tw.appendChild(tk);tw.appendChild(tm);tw.appendChild(tv);tw.appendChild(add);var addRow=row(kitT("add override"),tw);p.appendChild(addRow)},
language:function(p){var L=st.languages||{};p.appendChild(el("h3",null,kitT("cat language")));p.appendChild(el("p","sp-help",kitT("language help")));
var cur=L.interface||(window.KIT_UI&&KIT_UI.lang)||"en";
p.appendChild(row(kitT("language"),select(packList(),cur,function(v){L.interface=v;var n=packName(v);
send({kind:"language",value:v},kitT("paste language",{name:n,code:v,file:hubFile(),files:hostFiles()||"~/.claude/CLAUDE.md"}))}),kitT("language next render")));
if(noHosts(p,"no global file records"))return;
p.appendChild(row(kitT("records language new"),select(packList(),L.records||"en",function(v){L.records=v;
send({kind:"records-language",value:v},kitT("paste records language",{name:packName(v),code:v,files:hostFiles()}))}),kitT("records language help")))},
dashboard:function(p){var d=S()["Dashboard"];p.appendChild(el("h3",null,kitT("cat dashboard")));p.appendChild(el("p","sp-help",kitT("view help")));
p.appendChild(row(kitT("open on"),seg([["home",kitT("home")],["last project",kitT("last project opened")]],d["Default view"],function(v){d["Default view"]=v;hub("Dashboard","Default view",v)},kitT("open on"))));
p.appendChild(row(kitT("time window"),windowPick(d["Time window"],function(v){hub("Dashboard","Time window",v);if(window.kitHome){window.kitHome.setDefault(v);window.kitHome.setWindow(v)}}),kitT("time window default help")));
var cur=(d["Columns"]||"").split(",").map(function(x){return x.trim()}),box=el("div","sp-checks");
COLS.forEach(function(c){var l=el("label"),cb=el("input");cb.type="checkbox";cb.checked=cur.indexOf(c)>=0;cb.addEventListener("change",function(){var on=[];var all=box.querySelectorAll("input");for(var i=0;i<all.length;i++)if(all[i].checked)on.push(COLS[i]);d["Columns"]=on.join(", ");if(window.kitHome)window.kitHome.setColumns(on);hub("Dashboard","Columns",d["Columns"])});
l.appendChild(cb);l.appendChild(document.createTextNode(" "+colName(c)));box.appendChild(l)});
p.appendChild(row(kitT("columns"),box,kitT("columns help")));
p.appendChild(row(kitT("sort projects by"),select([["project",kitT("project name")]].concat(COLS.slice(1).map(function(c){return[c,colName(c)]})),d["Sort"],function(v){d["Sort"]=v;if(window.kitHome)window.kitHome.sort(v);hub("Dashboard","Sort",v)})));
p.appendChild(row(kitT("list inactive"),seg([["no",kitT("active only")],["yes",kitT("yes all projects")]],d["Show inactive"],function(v){d["Show inactive"]=v;if(window.kitHome)window.kitHome.setShow(v==="yes"?"all":"active");hub("Dashboard","Show inactive",v)},kitT("list inactive")),kitT("inactive help")))},
you:function(p){p.appendChild(el("h3",null,kitT("cat you")));var hs=st.hosts||[];
if(noHosts(p,"no global file save"))return;
p.appendChild(el("p","sp-help",kitT("you help")));
p.appendChild(lit("p","sp-files",hostFiles()));var y=hs[0].you;
if(hs.some(function(h){return JSON.stringify(h.you)!==JSON.stringify(y)}))p.appendChild(el("p","sp-help",kitT("files differ",{file:tilde(hs[0].file)})));
[["name","you name","you name help"],["role","you role","you role help"],["tone","you tone","you tone help"]].forEach(function(x){var i=input(y[x[0]]);
i.addEventListener("change",function(){var k=x[0];if(i.value===y[k])return;var l=line(k,i.value);y[k]=i.value;
send({kind:"you",field:k,value:i.value},kitT("paste personalize",{files:hostFiles(),label:l[0],value:l[1]}))});p.appendChild(row(kitT(x[1]),i,kitT(x[2])))});
/* The same wording hub_service.you_line writes, so the pasted request and a direct save give the same line. */
function line(k,v){v=v.trim();return k==="name"?["Preferred name or nickname",v+". Call me "+v+"."]:[k.charAt(0).toUpperCase()+k.slice(1),v]}
p.appendChild(el("p","sp-help",kitT("saved on leave")+" "+kitT("language elsewhere")))},
assistants:function(p){p.appendChild(el("h3",null,kitT("cat assistants")));var hs=st.hosts||[];
if(noHosts(p))return;
p.appendChild(el("p","sp-help",kitT("assistants help")));
hs.forEach(function(h){var a=h.assistant,file=tilde(h.file);p.appendChild(el("h4",null,h.label));p.appendChild(lit("p","sp-files",file));
var plan=input(a.plan);plan.addEventListener("change",function(){if(plan.value===a.plan)return;a.plan=plan.value;
send({kind:"assistant",host:h.key,field:"plan",value:plan.value},kitT("paste plan",{file:file,host:h.label,value:plan.value}))});
p.appendChild(row(kitT("plan"),plan,kitT("plan help")));
function saveRoles(){var rv={};for(var r in a.roles)rv[r]=a.roles[r];
send({kind:"assistant",host:h.key,field:"roles",value:rv},kitT("paste roles",{file:file,value:h.label+" ("+Object.keys(rv).map(function(k){return k+"="+(rv[k]||"auto")}).join(", ")+")"}))}
["Orchestrator","Helper","Reviewer","Decision audit"].forEach(function(r){var mp=modelPick(h.key,r,a.roles[r],function(v){a.roles[r]=v;saveRoles()});p.appendChild(row(kitT("role model",{role:kitT("role "+r.toLowerCase())}),mp,r==="Orchestrator"?kitT("host default help"):""))});
p.appendChild(row(kitT("helpers"),seg([["helpers",kitT("hand to helpers")],["solo",kitT("work solo")]],a.helpers,function(v){a.helpers=v;
send({kind:"assistant",host:h.key,field:"helpers",value:v},kitT("paste helpers",{file:file,value:v==="solo"?"\"work solo\"":"orchestrator with helpers"}))},kitT("helpers"))))});
p.appendChild(el("p","sp-help",kitT("saved on change")))},
/* Instructions: every text the kit installed for one assistant, grouped by kind. Whether they match the kit is said
   once; only changed texts are marked. A group with a change opens by itself. */
instructions:function(p){p.appendChild(el("h3",null,kitT("cat instructions")));var hs=st.hosts||[];
if(noHosts(p))return;
p.appendChild(el("p","sp-help",kitT("kit texts help")));
var pick=PAGES._host||hs[0].key,h=hs.filter(function(x){return x.key===pick})[0]||hs[0],open=PAGES._open||(PAGES._open={});
if(hs.length>1)p.appendChild(row(kitT("assistant"),seg(hs.map(function(x){return[x.key,x.label]}),h.key,function(v){PAGES._host=v;show("instructions",false)},kitT("assistant"))));
if(h.has_defaults&&h.version&&st.version&&h.version!==st.version)p.appendChild(el("p","sp-help",kitT("version differs",{v:h.version,kit:st.version})));
var all=(h.items||[]).map(function(it){return{src:"core",kind:"core",it:it}}).concat((h.kit||[]).map(function(it){return{src:"kit",kind:it.kind,it:it}}));
var kept=all.filter(function(e){return e.it.status==="default"}).length;
p.appendChild(el("p","sp-match",!h.has_defaults?kitT("no kit copy"):kept===all.length?kitT("all match kit",{n:kitNum(all.length)}):kitT("some match kit",{n:kitNum(kept),m:kitNum(all.length)})));
if(all.some(function(e){return e.it.rail})){var rh=el("p","sp-help");rh.appendChild(el("span","sp-railmark",kitT("rail mark")));rh.appendChild(document.createTextNode(" "+kitT("rail explained")));p.appendChild(rh)}
KINDS.forEach(function(k){var es=all.filter(function(e){return e.kind===k});if(!es.length)return;var ch=es.filter(function(e){return e.it.status!=="default"}).length;
var d=el("details","sp-kind");d.open=open[k]!=null?open[k]:ch>0;d.addEventListener("toggle",function(){open[k]=d.open});
var sm=el("summary");sm.appendChild(el("span","sp-kname",kitT("kind "+k)));sm.appendChild(el("span","sp-kcount",kitNum(es.length)));
if(ch)sm.appendChild(el("span","sp-badge changed",kitT("kind changed",{n:kitNum(ch)})));d.appendChild(sm);
d.appendChild(el("p","sp-help",kitT("kind "+k+" help")));
if(k==="core"){var fl=el("p","sp-files");fl.appendChild(lit("span",null,tilde(h.file)));d.appendChild(fl)}
var list=el("ul","sp-ilist");es.forEach(function(e){list.appendChild(instRow(e,h))});d.appendChild(list);p.appendChild(d)})},
decisions:function(p){p.appendChild(el("h3",null,kitT("cat decisions")));var hs=st.hosts||[];
p.appendChild(el("p","sp-help",kitT("decisions help")));
if(noHosts(p))return;
p.appendChild(lit("p","sp-files",hostFiles()));
p.appendChild(row(kitT("reviewer"),seg([["blind",kitT("blind reviewer")],["self",kitT("self review")]],hs[0].review,function(v){send({kind:"review",value:v},kitT("paste review",{files:hostFiles(),value:v==="self"?"every 10, no blind reviewer":"every 10, with a blind reviewer"}))},kitT("reviewer"))))},
projects:function(p){p.appendChild(el("h3",null,kitT("cat projects")));var ps=st.projects||[];
p.appendChild(el("p","sp-help",kitT("projects help",{file:tilde((st.paths||{}).projects||"~/.builder/projects/projects.md")})));
if(!ps.length){p.appendChild(el("p","empty",kitT("no project entries")));return}
ps.forEach(function(x){var r=el("div","sp-proj"),info=el("div");info.appendChild(lit("div",null,x.id));var fd=el("div","sp-files");fd.appendChild(lit("span",null,tilde(x.folder)));if(x.about){var ab=el("span",null,". "+x.about);ab.dir="auto";fd.appendChild(ab)}info.appendChild(fd);r.appendChild(info);
var l=el("label","kh-switch-label"),cb=el("input","kh-switch");cb.type="checkbox";cb.checked=!x.hidden;cb.disabled=!x.folder;cb.addEventListener("change",function(){x.hidden=!cb.checked;
send({kind:"project",folder:x.folder,hidden:x.hidden},kitT("paste hidden",{file:tilde((st.paths||{}).projects),id:x.id,value:x.hidden?"yes":"no"}),null,r)});
l.appendChild(cb);l.appendChild(document.createTextNode(" "+kitT("show in hub")));r.appendChild(l);p.appendChild(r)})},
data:function(p){var dp=S()["Data and privacy"];p.appendChild(el("h3",null,kitT("cat data")));
p.appendChild(el("h4",null,kitT("chat history")));p.appendChild(el("p","sp-help",kitT("chat history help")));
var days=input(st.retention||"","number");days.min=1;days.placeholder="30";
days.addEventListener("change",function(){var v=parseInt(days.value,10);if(!(v>=1)){rowSay(curRow,kitT("enter days"),"err");return}
send({kind:"retention",days:v},kitT("paste retention",{file:tilde((st.paths||{})["claude-settings"]||"~/.claude/settings.json"),n:v}))});
p.appendChild(row(kitT("keep chats days"),days,st.retention?"":kitT("retention not set")));
p.appendChild(el("h4",null,kitT("token counts")));p.appendChild(el("p","sp-help",kitT("token counts help")));
["Claude Code","Codex","Antigravity CLI"].forEach(function(a){var k="Read tokens from "+a;p.appendChild(row(a,seg([["on",kitT("read")],["off",kitT("do not read")]],dp[k]||"on",function(v){dp[k]=v;hub("Data and privacy",k,v)},a)))});
p.appendChild(row(kitT("token cache"),button(kitT("clear token cache"),function(){send({kind:"cache"},kitT("paste cache",{file:hubFile(),value:new Date().toISOString().slice(0,19)+"Z"}))}),
kitT("token cache help")))},
/* Kit setup: what is installed for each assistant, the last install or update, and the plan the installer wrote. Until
   the installer and its manifest exist, the page shows what it can read today and says so in one line. */
setup:function(p){var S=st.setup||{},hs=st.hosts||[];p.appendChild(el("h3",null,kitT("cat setup")));p.appendChild(el("p","sp-help",kitT("setup help")));
p.appendChild(el("h4",null,kitT("installed heading")));
/* Each assistant names its own kit version below; without one, the hub's own version is all there is to show. */
if(!hs.length){var r0=el("div","sp-row");r0.appendChild(el("span","sp-lab",kitT("kit version")));r0.appendChild(el("span",null,st.version||kitT("unknown")));p.appendChild(r0);
p.appendChild(el("p","sp-help",kitT("no global file")))}
hs.forEach(function(h){var kit=h.kit||[],r=el("div","sp-row"),dl=el("dl","sp-facts");r.appendChild(el("span","sp-lab",h.label));
function fact(k,v,literal){dl.appendChild(el("dt",null,k));dl.appendChild(literal?lit("dd",null,v):el("dd",null,v))}
fact(kitT("kit version"),h.version||kitT("unknown"));fact(kitT("setup global file"),tilde(h.file),true);
var sk=kit.filter(function(it){return it.skill}),have=sk.filter(function(it){return it.status!=="removed"}).length;
fact(kitT("kind skills"),kitT("count of",{n:kitNum(have),m:kitNum(sk.length)}));
var rf=kit.filter(function(it){return it.kind==="roles"&&!it.skill});fact(kitT("setup role files"),rf.length?rf.map(function(it){return it.name}).join(", "):kitT("not installed"),!!rf.length);
var hk=kit.filter(function(it){return it.kind==="hooks"})[0];fact(kitT("kind hooks"),hk?kitT(hk.block?"hooks stop":"hooks warn"):kitT("not installed"));
var lp=kit.filter(function(it){return it.kind==="language"});fact(kitT("setup packs"),lp.map(function(it){return packName(it.code)}).join(", ")||kitT("unknown"));
var w=el("div");w.appendChild(dl);r.appendChild(w);p.appendChild(r)});
p.appendChild(el("h4",null,kitT("last change heading")));
if(!S.tracking||!S.last)p.appendChild(el("p","sp-help",kitT(S.tracking?"last unknown":"tracking starts")));
else p.appendChild(el("p",null,kitT("last change",{action:kitT("plan kind "+(S.last.action||"install")),version:S.last.version||kitT("unknown"),when:S.last.when?kitDay(S.last.when,true):kitT("unknown")})));
/* What the latest integrity check found; the notice at the top holds the changes themselves. */
var I=st.integrity||{};if(I.tracking){p.appendChild(el("h4",null,kitT("integrity heading")));
p.appendChild(el("p","sp-help",I.error?kitT("integrity error",{reason:I.error}):(I.items||[]).length?kitT("integrity see notice"):kitT("integrity clean",{when:I.checked?kitDay(I.checked,true):kitT("unknown")})))}
p.appendChild(el("h4",null,kitT("plan heading")));
if(!S.installer){p.appendChild(el("p","sp-help",kitT("installer not ready")));return}
if(!S.plan){p.appendChild(el("p","sp-help",kitT("no plan")));return}
planView(p,S.plan,S)},
about:function(p){p.appendChild(el("h3",null,kitT("cat about")));var a=el("div");
var names=packList().map(function(x){return x[1]});
[[kitT("kit version"),st.version||kitT("unknown")],[kitT("language packs"),kitT("packs installed",{n:kitNum(names.length)})]].concat((st.hosts||[]).map(function(h){return[h.label,tilde(h.file)+(h.version?kitT("kit version suffix",{v:h.version}):""),1]})).forEach(function(x){var r=el("div","sp-row");r.appendChild(el("span","sp-lab",x[0]));r.appendChild(x[2]?lit("span",null,x[1]):el("span",null,x[1]));a.appendChild(r)});p.appendChild(a);
p.appendChild(el("h4",null,kitT("saving heading")));
if(live){p.appendChild(el("p","sp-help",kitT("saving live help")));
p.appendChild(button(kitT("stop service"),function(){svc.api("POST","/api/stop",{}).then(function(){live=false;svc.live=false;conn.textContent=kitT("service stopped conn");conn.className="sp-conn";say(kitT("service stopped"),"ok")})}))}
else{p.appendChild(el("p","sp-help",kitT("saving shortcut help")));
p.appendChild(lit("code","sp-cmd","python3 <tracker folder>/trail.py serve"))}}};
function show(c,paged){cat=c;var bs=nav.querySelectorAll("button");for(var i=0;i<bs.length;i++){if(bs[i].getAttribute("data-cat")===c)bs[i].setAttribute("aria-current","page");else bs[i].removeAttribute("aria-current")}
page.textContent="";PAGES[c](page);msgEl=el("p","sp-msg");msgEl.setAttribute("aria-live","polite");page.appendChild(msgEl);if(paged){sp.classList.add("paged");page.focus()}}

/* Without the service, the view preferences kept in this browser apply over the ones the page was built with. */
(function(){if(live)return;var o=overlay(),any=false;for(var sec in o)for(var lab in o[sec])if(isView(sec,lab)&&S()[sec]){S()[sec][lab]=o[sec][lab];any=true}
if(any){applyLook();applyDash()}})();

/* ---- a project's own page: its settings, answers already given and utility tasks */
var pov=document.getElementById("kit-psettings");
function closeP(btn){pov.hidden=true;document.body.classList.remove("kh-noscroll");if(btn)btn.focus()}
pov.addEventListener("click",function(ev){if(ev.target===pov)closeP(pov.kitBtn)});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&!pov.hidden){ev.preventDefault();closeP(pov.kitBtn)}});
/* Project settings: the project's records language and whether the hub shows it. Saved like any kit setting. */
function openP(scope,btn){var d=scope.querySelector("[data-pset]");if(!d)return;var tpl=scope.querySelector("h1"),name=tpl?tpl.textContent:"";
var pid=d.getAttribute("data-pid"),have=d.getAttribute("data-have"),want=d.getAttribute("data-want")||have,folder=d.getAttribute("data-folder"),listed=d.getAttribute("data-listed")==="1";
pov.textContent="";pov.kitBtn=btn;var box=el("div","sp psp");box.setAttribute("role","dialog");box.setAttribute("aria-modal","true");box.setAttribute("aria-labelledby","ps-title");
var head=el("div","sp-head"),h=el("h2",null,kitT("project settings"));h.id="ps-title";var nm=el("span","sp-conn",name);nm.dir="auto";
var close=button(kitT("close"),function(){closeP(btn)});head.appendChild(h);head.appendChild(nm);head.appendChild(close);box.appendChild(head);
var pg=el("section","sp-page");box.appendChild(pg);
pg.appendChild(el("p","sp-help",kitT("project settings help")));
var note=el("div","sp-help");function pending(){note.textContent=want!==have?kitT("switch requested",{name:packName(want)}):kitT("records language project help")}pending();
var langRow=row(kitT("records language"),select(packList(),want,function(v){curRow=langRow;
send({kind:"project-language",project:pid,value:v},kitT("paste project language",{file:hubFile(),id:pid,code:v,name:packName(v)}),function(ok){if(ok){want=v;d.setAttribute("data-want",v);pending()}},langRow)}));
langRow.lastChild.appendChild(note);pg.appendChild(langRow);
var cb=el("input","kh-switch");cb.type="checkbox";cb.id=nid();cb.checked=true;cb.disabled=!listed;
var showRow=row(kitT("show in hub"),cb,listed?kitT("hide project help"):kitT("hide needs list",{file:tilde((st.paths||{}).projects||"~/.builder/projects/projects.md")}));
cb.addEventListener("change",function(){send({kind:"project",folder:folder,hidden:!cb.checked},kitT("paste hidden",{file:tilde((st.paths||{}).projects),id:pid,value:cb.checked?"no":"yes"}),null,showRow)});
pg.appendChild(showRow);
var idRow=el("div","sp-row");idRow.appendChild(el("span","sp-lab",kitT("project id")));idRow.appendChild(lit("span",null,pid));pg.appendChild(idRow);
var fRow=el("div","sp-row");fRow.appendChild(el("span","sp-lab",kitT("folder")));fRow.appendChild(lit("span","sp-files",folder));pg.appendChild(fRow);
msgEl=el("p","sp-msg");msgEl.setAttribute("aria-live","polite");pg.appendChild(msgEl);
var o=outBox();outs.push(o);box.appendChild(o);refreshOut();
pov.appendChild(box);pov.hidden=false;document.body.classList.add("kh-noscroll");var f=box.querySelector("select");if(f)f.focus()}
/* Answers the hub saved since the page was built show as answered, here and in the list waiting on the home view. */
/* An answer taken back since the render, in another tab for example, opens its card again. */
function markAnswers(scope,key){var L=(st.live||{})[key];if(!L||!scope)return;var cs=scope.querySelectorAll("[data-answer-draft][data-akey]");
for(var i=0;i<cs.length;i++){var k=cs[i].getAttribute("data-akey"),on=L.answered.indexOf(k)>=0,was=cs[i].classList.contains("answered");
if(on&&!was)window.kitAnswered(cs[i],(L.choices||{})[k]||"");else if(!on&&was&&window.kitReopen)window.kitReopen(cs[i])}}
function markHome(akey,choice){var rs=document.querySelectorAll(".wtable tr[data-akey]");for(var i=0;i<rs.length;i++){if(rs[i].getAttribute("data-akey")!==akey||rs[i].classList.contains("answered"))continue;
rs[i].classList.add("answered");var a=rs[i].querySelector(".wans");if(a){rs[i].kitAns=[].slice.call(a.childNodes);a.textContent="";a.appendChild(el("span","muted",kitT("answered short")))}}}
window.kitMarkHome=markHome;
window.kitUnmarkHome=function(akey){var rs=document.querySelectorAll(".wtable tr[data-akey]");for(var i=0;i<rs.length;i++){if(rs[i].getAttribute("data-akey")!==akey||!rs[i].classList.contains("answered"))continue;
rs[i].classList.remove("answered");var a=rs[i].querySelector(".wans");if(a&&rs[i].kitAns){a.textContent="";for(var j=0;j<rs[i].kitAns.length;j++)a.appendChild(rs[i].kitAns[j])}}};
function markAll(){var L=st.live||{};for(var k in L)for(var i=0;i<L[k].answered.length;i++)markHome(L[k].answered[i]);
var pv=document.getElementById("pview");if(pv&&!pv.hidden)markAnswers(pv,pv.getAttribute("data-pkey"))}
/* Show a utility task in its plan, Maintenance, and point at it. A task added after the page was built is not in the
   plan yet, so a row stands in for it until the next render, in a Maintenance plan made for it when there is none. */
function pointAt(scope,title,added){if(window.kitTab)window.kitTab("proj","plans");
var pp=scope.querySelector('[data-tabgroup="proj"]>[data-panel="plans"]')||scope;
var want=String(title||"").toLowerCase(),rows=pp.querySelectorAll("tr.xr"),hit=null;
for(var i=0;i<rows.length;i++){var t=rows[i].querySelector(".tt");if(t&&t.textContent.toLowerCase().indexOf(want)>=0&&rows[i].getAttribute("data-tags")!=="done"){hit=rows[i];break}}
if(!hit)hit=standIn(pp,title);if(!hit)return;
if(hit.classList.contains("tnew")){var note=hit.nextElementSibling&&hit.nextElementSibling.querySelector("p");if(note)note.textContent=kitT(added?"utility added row":"utility open row")}
var plan=hit.closest("details");if(plan)plan.open=true;var f=hit.closest("[data-filter]");if(hit.hidden&&f&&f.kitReveal)f.kitReveal(hit);
if(window.kitToggleRow)window.kitToggleRow(hit,true);
var prev=scope.querySelector(".hit");if(prev)prev.classList.remove("hit");hit.classList.add("hit");if(hit.scrollIntoView)hit.scrollIntoView({block:"center"})}
/* The stand-in row goes on top of the Maintenance plan's table. Without that plan, a copy of another plan's table
   frame (its chips, filter and headings) holds it, so it looks and works like every other task row. */
function standIn(pp,title){var plan=pp.querySelector('details.plan[data-plan="maintenance"]'),tb=plan?plan.querySelector("table.tasks tbody"):null;
if(!tb){var frame=pp.querySelector(".ptasks"),list=pp.querySelector(".plans");if(!frame||!list)return null;
plan=el("details","plan ep-standing");plan.setAttribute("data-plan","maintenance");var sm=el("summary");sm.appendChild(el("i","edot"));
var nm=el("span","pname");nm.appendChild(el("b",null,kitT("maintenance")));sm.appendChild(nm);plan.appendChild(sm);
var body=el("div","planbody"),box=frame.cloneNode(true);var old=box.querySelector("tbody");old.textContent="";tb=old;
var cs=box.querySelectorAll("[data-tag]");for(var c=0;c<cs.length;c++){var tg=cs[c].getAttribute("data-tag"),has=tg==="open"||tg==="todo";cs[c].setAttribute("aria-pressed",tg==="open"?"true":"false");cs[c].disabled=!has;var n=cs[c].querySelector(".cnt");if(n)n.textContent=has?"1":"0"}
body.appendChild(box);plan.appendChild(body);var needs=list.querySelector("details.pneeds");list.insertBefore(plan,needs);
window.kitInitFilter(box)}
var cols=tb.closest("table").tHead.rows[0].cells,tr=el("tr","xr xm tnew"),dr=el("tr","xd");tr.setAttribute("data-card","");tr.setAttribute("data-tags","open|todo");
for(var i=0;i<cols.length;i++){var k=(cols[i].className.match(/c-(\w+)/)||[])[1],td=el("td");
if(k==="state"){td.className="ts";td.appendChild(el("span","st st-todo",kitT("state todo")))}else if(k==="prio"){td.className="tp";td.textContent="P2"}
else if(k==="task"){td.className="x tt";var b=el("button","xt",title);b.type="button";b.dir="auto";b.setAttribute("aria-expanded","false");td.appendChild(b)}tr.appendChild(td)}
dr.hidden=true;dr.appendChild(el("td"));var dd=el("td");dd.colSpan=cols.length-1;dd.appendChild(el("p","muted",""));dr.appendChild(dd);
tb.insertBefore(dr,tb.firstChild);tb.insertBefore(tr,dr);var f=tb.closest("[data-filter]");if(f&&f.kitRun)f.kitRun();return tr}
window.kitProjectView=function(scope,key){
var b=scope.querySelector("[data-psettings]");if(b)b.addEventListener("click",function(){openP(scope,b)});
markAnswers(scope,key);
/* A Compact button adds its own utility task. While that task is open the button is off, and the note beside it
   links to the task in its plan. */
var us=scope.querySelectorAll("[data-utility]");for(var i=0;i<us.length;i++)(function(u){var form=u.parentElement,noteEl=form.querySelector(".cmpnote"),kind=u.getAttribute("data-utility");
function inTasks(title,added){u.disabled=true;u.textContent=kitT("compact in tasks");noteEl.textContent="";
noteEl.appendChild(document.createTextNode(kitT(added?"compact added note":"compact open note")+" "));
var a=el("a",null,kitT("show the task"));a.href="#";a.setAttribute("data-show-task",title||"");noteEl.appendChild(a)}
noteEl.addEventListener("click",function(ev){var a=ev.target.closest?ev.target.closest("a[data-show-task]"):null;if(!a)return;ev.preventDefault();pointAt(scope,a.getAttribute("data-show-task"),false)});
var L=(st.live||{})[key],open=L&&(L.utility||[]).filter(function(t){return t.kind===kind})[0];if(open&&!u.disabled)inTasks(open.title,false);
if(!live&&!u.disabled)u.textContent=kitT("copy compaction");
u.addEventListener("click",function(){if(!svc.live){window.kitCopy(kitT("compaction request",{file:u.getAttribute("data-file")||"docs/DECISIONS.md"}),form.querySelector("[data-draft-text]"),noteEl);return}
noteEl.textContent=kitT("saving");u.disabled=true;
svc.project({kind:"utility",project:key,task:kind}).then(function(r){sync();
if(!r.ok){u.disabled=false;noteEl.textContent=svc.err(r.body);return}var info=(r.body.info||{}).utility||{};
inTasks(info.title,info.added);pointAt(scope,info.title,info.added)})})})(us[i])};
/* A project opened straight from the address bar was shown before this script ran. */
var pv0=document.getElementById("pview");if(pv0&&!pv0.hidden&&pv0.getAttribute("data-pkey"))window.kitProjectView(pv0,pv0.getAttribute("data-pkey"));
markAll();placeNotices();
if(live)svc.load().then(function(r){if(r.ok){sync();markAll();placeNotices()}});
})();
