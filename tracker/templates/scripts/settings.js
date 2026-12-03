/* ABOUTME: The kit hub's Settings page and a project's own settings.
   ABOUTME: Applies view preferences and themes at once and saves every other change through the hub's service. */
/*prefs-core*/
/* The settings that only change how the page looks (hub_service.VIEW_PREFERENCES). */
var KIT_VIEW=["Appearance|Theme","Appearance|Mode","Appearance|Accent","Appearance|Font size","Appearance|Density","Appearance|Reduced motion",
"Appearance|Product name","Appearance|Logo","Appearance|Show logo","Appearance|Show name","Dashboard|Time window","Dashboard|Columns","Dashboard|Sort",
"Dashboard|Projects to show","Dashboard|Last view"];
/* Where a hub-settings.md value goes: through the service when there is one; without it a view preference stays in
   this browser and any other setting cannot be changed ("off"). Nothing ever becomes text to paste. */
function kitPrefRoute(sec,lab,live){return live?"service":KIT_VIEW.indexOf(sec+"|"+lab)>=0?"browser":"off"}
/* What a Role models value means, against the assistant's model list (hub_service.model_lists): the assistant's own
   setting, the assistant's choice, a family, or a value from the file that is none of these (a pinned id, an old
   name), which the page shows as it is and never rewrites unless the user picks another. */
function kitModelChoice(v,m){v=String(v||"").trim();var fs=(m&&m.families)||[],low=v.toLowerCase(),i;
if(!v||low==="host default")return{type:"host"};if(low==="auto")return{type:"auto"};
for(i=0;i<fs.length;i++)if(low===fs[i].id+" latest")return{type:"family",id:fs[i].id,name:fs[i].name};
return{type:"file",name:v}}
/* What a Plans value means: not set (the file writes "unknown"), a listed plan, or a value from the file. A plan the
   list does not know counts as the base tier, so the recommendations never assume more allowance than is sure. */
function kitPlanChoice(v,m){v=String(v||"").trim();var ps=(m&&m.plans)||[],low=v.toLowerCase(),i;
if(!v||low==="unknown")return{type:"none",tier:"base"};
for(i=0;i<ps.length;i++)if(low===ps[i].name.toLowerCase()||(ps[i].aliases||[]).some(function(a){return a.toLowerCase()===low}))return{type:"plan",name:ps[i].name,tier:ps[i].tier};
return{type:"file",name:v,tier:"base"}}
function kitRecommended(m,role,plan){var r=((m&&m.recommend)||{})[role]||{};return(r[kitPlanChoice(plan,m).tier]||[]).slice()}
/* How many lines a difference adds and removes; a removed line next to an added one counts as one changed line. */
function kitDiffCount(rows){var add=0,del=0,chg=0,i=0;while(i<rows.length){var a=0,d=0;while(i<rows.length&&rows[i][0]==="-"){d++;i++}
while(i<rows.length&&rows[i][0]==="+"){a++;i++}if(a||d){var c=Math.min(a,d);chg+=c;add+=a-c;del+=d-c}else i++}return{added:add,removed:del,changed:chg}}
/* What turning an assistant on sends back for the files the installer asked about ({target: choice}): the owner's
   pick for each, else the recommended choice, which the page shows selected. */
function kitOnChoices(asks,picked){var out={};(asks||[]).forEach(function(a){var c=(picked||{})[a.id];
out[a.target]=a.choices.indexOf(c)>=0?c:(a.recommend||a.choices[0])});return out}
/* The Settings pages a kit text change (an item of st.integrity) concerns: Appearance for a theme file, Hooks for a
   hook file, Skills for a skill, Assistants for a role file, Instructions for any other text. Every change is
   reviewed in Kit setup, so Kit setup is always one of them. */
function kitNoticePages(it){var k=it.kind,id=String(it.id||"");
var page=k==="theme"?"appearance":(k==="hooks"||id.indexOf(":hooks")>=0)?"hooks":(k==="skills"||id.indexOf(":skill:")>=0)?"skills":id.indexOf(":role:")>=0?"assistants":"instructions";
return[page,"setup"]}
function kitNoticeCounts(items){var n={};(items||[]).forEach(function(it){kitNoticePages(it).forEach(function(c){n[c]=(n[c]||0)+1})});return n}
/* Returns {row id: [change ids]} for the rows of one settings page (instructions when page is left out). A row
   concerns a change of that page when its copy for that assistant is the changed file; a row that is one part of a
   file (a paragraph of a global file, a section of the protocol) only when its words, text(copy), are not in the
   approved text. The paths come from two places, written with either slash and letter case, so they compare in one form. */
function kitNoticeRows(items,copies,text,page){var out={};page=page||"instructions";
function path(p){return String(p||"").replace(/\\/g,"/").toLowerCase()}
function words(t){return String(t||"").replace(/\s+/g," ").trim()}
(items||[]).forEach(function(it){if(kitNoticePages(it)[0]!==page)return;var file=path(it.key||it.file),ok=it.approved==null?null:words(it.approved);
(copies||[]).forEach(function(e){var c=(e.copies||{})[it.host];if(!c||path(c.path)!==file)return;var w=words(text(c));
if(e.key&&ok!==null&&w&&ok.indexOf(w)>=0)return;(out[e.id]=out[e.id]||[]).push(it.id)})});return out}
/* What the Keep chats field does with what was typed, against the number saved: "same" leaves it, "bad" asks for a
   number, "ask" asks before saving a number below Claude Code's own 30 days, "save" saves it. */
var KIT_KEEP_SAFE=30;
function kitKeepDays(raw,saved){raw=String(raw==null?"":raw).trim();if(raw===String(saved==null?"":saved))return{act:"same"};
if(!/^[0-9]{1,5}$/.test(raw)||+raw<1||+raw>36500)return{act:"bad"};var n=+raw;return{act:n<KIT_KEEP_SAFE?"ask":"save",days:n}}
/*/prefs-core*/
/*text-core*/
/* Words the settings write for the reader. t(key, args) is the page's translator, kitT, passed in so these run alone. */
/* A list in the reader's language: "list pair" joins two parts with that language's separator. */
function kitJoin(items,t){var s="";(items||[]).forEach(function(x){s=s?t("list pair",{a:s,b:x}):x});return s}
/* A plan as the maker's list writes it ("Max ($100 a month, 5x Pro)") in the reader's language: the plan's own name
   stays, the price and allowance are said in words. A part these patterns do not know stays as written. */
function kitPlanLabel(label,t){var m=/^(.*?)\s*\((.*)\)\s*$/.exec(String(label||"")),name=m?m[1]:String(label||""),out=[];
name=name==="Free"?t("plan free"):name.replace(/^(.+) trial$/,function(_a,n){return t("plan trial",{name:n})});if(!m)return name;
m[2].split(/,\s*/).forEach(function(p){var x;
if((x=/^\$(\d+) a seat a month plus usage at API rates$/.exec(p))){out.push(t("plan per seat",{price:"$"+x[1]}));out.push(t("plan plus api"))}
else if((x=/^\$(\d+) a seat a month$/.exec(p)))out.push(t("plan per seat",{price:"$"+x[1]}));
else if((x=/^\$(\d+) a month$/.exec(p)))out.push(t("plan per month",{price:"$"+x[1]}));
else if((x=/^(\d+)x (.+) a week$/.exec(p)))out.push(t("plan times week",{n:x[1],plan:x[2]}));
else if((x=/^(\d+)x (.+)$/.exec(p)))out.push(t("plan times",{n:x[1],plan:x[2]}));
else if(p==="no 5-hour limit")out.push(t("plan no five hour"));else if(p==="price on request")out.push(t("plan on request"));
else if(p==="paid")out.push(t("plan paid"));else out.push(p)});return name+" ("+kitJoin(out,t)+")"}
/* The assistants whose token counts Data and privacy lists: those the kit is on for, by the name of their setting in
   hub-settings.md (Grok Build Desktop shares Grok Build's logs). Without any, all four, so the page is never empty. */
var KIT_TOKEN_SETTING={claude:"Claude Code",codex:"Codex",antigravity:"Antigravity CLI",grok:"Grok Build","grok-desktop":"Grok Build"};
function kitTokenHosts(hosts){var out=[],seen={};(hosts||[]).forEach(function(h){var n=KIT_TOKEN_SETTING[h.key];if(n&&!seen[n]){seen[n]=1;out.push([h.key==="grok-desktop"?"grok":h.key,n])}});
return out.length?out:[["claude","Claude Code"],["codex","Codex"],["antigravity","Antigravity CLI"],["grok","Grok Build"]]}
/* The installer writes "not given" for a question the person skipped; the field then shows empty, with its hint. */
function kitBlankAnswer(v){return/^\s*not given\s*\.?\s*$/i.test(String(v==null?"":v))}
/* An entry of the projects list ({id, folder}) by its project's name, from the hub's index ([key, name, lang, folder]):
   the folder decides, else the id. Returns {name, id, folder}; id is "" when no name was found, as the name is the id. */
function kitProjectLabel(entry,plist){function f(p){return String(p||"").replace(/\\/g,"/").replace(/\/+$/,"").toLowerCase()}
var hit=(plist||[]).filter(function(p){return p[3]&&entry.folder&&f(p[3])===f(entry.folder)})[0]||(plist||[]).filter(function(p){return p[0]===entry.id})[0];
var name=hit&&hit[1]?hit[1]:"";return{name:name||entry.id,id:name?entry.id:"",folder:entry.folder||""}}
/*/text-core*/
/*note-core*/
/* A "saved" note fades about four seconds after it shows and is then emptied, so a screen reader does not read it
   again; errors and questions stay. With reduced motion the stylesheet drops the fade, so the note simply goes. */
var KIT_NOTE_MS=4000,KIT_NOTE_FADE_MS=400;
function kitNote(m,t,cls,base){clearTimeout(m.kitFade);clearTimeout(m.kitGone);m.textContent=t;m.className=base+(cls?" "+cls:"");
if(cls!=="ok"||!t)return;m.kitFade=setTimeout(function(){m.classList.add("sp-fade");
m.kitGone=setTimeout(function(){m.textContent="";m.classList.remove("sp-fade")},KIT_NOTE_FADE_MS)},KIT_NOTE_MS)}
/*/note-core*/
/*language-core*/
/* The interface words are built into the page, so a new interface language shows only in a page built again. Once the
   service has saved the choice the page reloads on the same address, which opens the same view and scroll position. */
function kitLanguageSaved(ok,loc){if(ok)loc.reload()}
/*/language-core*/
/*find-core*/
/* The settings search: entries are {cat, where, label, help, value}, one per row a Settings page draws, and k is an
   entry's place in that list. Every word of the query must appear, folded as the project search folds; rows whose
   label holds every word come first, then the page order. */
function kitSettingsFind(entries,q,limit){var words=kitWords(q),hits=[],i,k;if(!words.length)return{n:0,items:[]};
for(i=0;i<entries.length;i++){var e=entries[i],lab=kitFold(e.label),all=kitFold(e.where+"\n"+e.label+"\n"+(e.help||"")+"\n"+(e.value||"")),inLab=true;
for(k=0;k<words.length;k++){if(all.indexOf(words[k])<0)break;if(lab.indexOf(words[k])<0)inLab=false}
if(k===words.length)hits.push([inLab?0:1,i])}
hits.sort(function(a,b){return a[0]-b[0]||a[1]-b[1]});
return{n:hits.length,items:hits.slice(0,limit).map(function(h){var e=entries[h[1]];return{cat:e.cat,where:e.where,label:e.label,help:e.help||"",k:h[1]}})}}
/*/find-core*/
/*instr-core*/
/* The rows of the shared settings table are {id, roles, start, title, tokens, mark, order}: roles names the groups of
   KIT_GROUPS that load the text, start is true when a role reads it as it starts (not only when a task needs it),
   mark is "kit" for the kit's text unchanged, "edited" or "yours", and order is the place the state gave it.
   A hook row also has event, the hook event name. tokens is null when a hook adds no text, and that row sorts last
   by weight. */
/* The token bar and the table use this order. The "any" group covers texts loaded on request. */
var KIT_GROUPS=["global","orchestrator","helper","reviewer","any"];
var KIT_ROLES=["orchestrator","helper","reviewer"];
var HOOK_STAGES=[["SessionStart","UserPromptSubmit","SubagentStart"],["PreToolUse","PreInvocation"],["PostToolUse"],["SubagentStop","Stop"]];
var HOOK_STAGE_KEY=["priority session start","priority before tool","priority after tool","priority stop"];
function kitInstrIn(r,group){return!group||(r.roles||[]).indexOf(group)>=0}
/* Returns [{kind, tokens, count}] for each group that has a row, in the order of KIT_GROUPS. A text of two
   roles counts in both. */
function kitInstrGroups(rows){return KIT_GROUPS.map(function(k){var g={kind:k,tokens:0,count:0};rows.forEach(function(r){if(kitInstrIn(r,k)){g.tokens+=r.tokens||0;g.count++}});return g}).filter(function(g){return g.count})}
function kitInstrTotal(rows){return rows.reduce(function(s,r){return s+(r.tokens||0)},0)}
// A change in one assistant's copy makes the shared row custom.
function kitInstrCustom(r){return r.mark!=="kit"}
function kitInstrOrigin(r){return kitT(kitInstrCustom(r)?"origin custom":"origin kit")}
function kitInstrForGroup(rows,group){return rows.filter(function(r){return kitInstrIn(r,group)})}
function kitHookStage(event){for(var i=0;i<HOOK_STAGES.length;i++)if(HOOK_STAGES[i].indexOf(event)>=0)return i+1;return HOOK_STAGES.length}
function kitHookRank(event){var stage=kitHookStage(event),list=HOOK_STAGES[stage-1]||[],i=list.indexOf(event);return(stage-1)*10+(i<0?9:i)}
function kitHookPriority(event){var stage=kitHookStage(event);return kitNum(stage)+" "+kitT(HOOK_STAGE_KEY[stage-1])}
/* The tokens a hook adds to the conversation. Session start and helper start point at a role skill. Every other
   event only checks, so its weight is none and it sorts last. lookup(name) is that skill's tokens, or 0. */
function kitHookTokens(event,lookup){if(event==="SessionStart")return(lookup&&lookup("role-orchestrator"))||12;if(event==="SubagentStart")return(lookup&&lookup("role-helper"))||12;return null}
/* Which settings page lists a kit text. Skills and hook entries have their own pages; everything else that is an
   instruction stays on Instructions. */
function kitTextPage(kind,id){id=String(id||"");kind=String(kind||"");
if(kind==="hooks"||id.indexOf(":hooks")>=0||id.indexOf("hook:")===0)return"hooks";
if(kind==="skills"||id.indexOf(":skill:")>=0||id.indexOf("own:")===0)return"skills";
return"instructions"}
function kitRowPage(id){return kitTextPage("",id)}
// Within a stage, keep the same role order as the token bar. A hook sorts by its event, then by its place in that event.
function kitInstrRank(r){if(r.event)return kitHookRank(r.event);if(kitInstrIn(r,"global"))return 0;var i=KIT_ROLES.indexOf((r.roles||[])[0]);return i<0?7:(r.start?1:4)+i}
function kitInstrPriority(r){if(r.event)return kitHookPriority(r.event);var rank=kitInstrRank(r),stage=rank===0?1:rank<4?2:rank<7?3:4;
var label=["priority always","priority at start","priority kit ritual","priority on request"][stage-1];
return kitNum(stage)+" "+kitT(label)}
function kitInstrDirection(by){return by==="weight"?"descending":"ascending"}
function kitInstrSort(rows,by,lang,dir){var col=null;try{col=new Intl.Collator(lang,{sensitivity:"base",numeric:true})}catch(x){col=null}
var sign=(dir||kitInstrDirection(by))==="descending"?-1:1;
function az(a,b){var x=String(a.title),y=String(b.title);return col?col.compare(x,y):x.toLowerCase()<y.toLowerCase()?-1:x.toLowerCase()>y.toLowerCase()?1:0}
// When the sort keys tie, keep the same role and source order in either direction. A row with no weight sorts last.
return rows.slice().sort(function(a,b){var rank=kitInstrRank(a)-kitInstrRank(b);
if(by==="prio")return sign*rank||a.order-b.order;
var am=a.tokens==null,bm=b.tokens==null,weight=(a.tokens||0)-(b.tokens||0);
if(by==="origin")return sign*(kitInstrCustom(a)-kitInstrCustom(b))||(am!==bm?(am?1:-1):-weight)||rank||a.order-b.order;
if(by==="weight"){if(am!==bm)return am?1:-1;return sign*weight||rank||a.order-b.order}
return sign*az(a,b)||rank||a.order-b.order})}
/*/instr-core*/
(function(){
var box=document.getElementById("kit-settings"),gear=document.getElementById("kit-gear"),svc=window.kitService,st=svc.state();
var live=svc.live,el=kitEl,curRow=null,cat="appearance",root=document.documentElement;
var CATS=[["appearance","cat appearance"],["language","cat language"],["dashboard","cat dashboard"],["assistants","cat assistants"],["instructions","cat instructions"],["skills","cat skills"],["hooks","cat hooks"],["decisions","cat decisions"],["projects","cat projects"],["data","cat data"],["setup","cat setup"],["feedback","cat feedback"],["about","cat about"]];
var COLS=["now","waiting","tasks","decisions","lessons","tokens","last active","assistants"];
function S(){return st.settings||{"Appearance":{},"Dashboard":{},"Data and privacy":{},themes:{}}}
function sync(){st=svc.state();found=null;badge()}
/* A path under the home folder shows as ~/...; the installer writes forward slashes and Windows back ones, so both
   sides are compared with forward slashes and without letter case. */
function tilde(p){p=String(p||"").replace(/\\/g,"/");var h=String(st.home||"").replace(/\\/g,"/").replace(/\/$/,"");return h&&p.toLowerCase().indexOf(h.toLowerCase()+"/")===0?"~"+p.slice(h.length):p}
function hubFile(){return tilde((st.paths||{}).hub||"~/.builder/hub-settings.md")}
/* A column of the projects table by the heading the table itself shows, with the default time window. */
function colName(c){var w=String(S()["Dashboard"]["Time window"]||"30"),win=w==="all"?kitT("all time"):w==="1"?kitT("one day window"):kitT("days window",{n:kitNum(+w||30)});
return c==="tasks"?kitT("open tasks"):c==="decisions"?kitT("decisions window",{window:win}):c==="lessons"?kitT("lessons window",{window:win}):c==="tokens"?kitT("tokens window",{window:win}):kitT(c)}
/* A file name, path or command shows as written: a browser's page translation must not change it. */
function lit(tag,cls,text){var n=el(tag,cls,text);n.setAttribute("translate","no");return n}
function files(list){var d=el("div","sp-files");list.forEach(function(f){d.appendChild(lit("code",null,tilde(f)))});return d}
/* One popup for "where this is saved": a real button, so Enter and Space open it, and a second press closes it.
   The popup has nothing to focus, so focus stays on the button. */
var infoOpen=null;
document.addEventListener("click",function(){if(infoOpen)infoOpen.close(false)});
/* Escape that closes the popup is used up, so it does not also close Settings. */
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&infoOpen){infoOpen.close(true);ev.preventDefault()}});
/* The popup is placed against the window, so it closes when anything under it scrolls or the window changes size. */
/* Only a scroll that moves the popup's button closes it: the page, or a box the button sits in. The category bar
   scrolling itself into view, or a list beside the button, leaves it open. */
document.addEventListener("scroll",function(ev){var t=ev.target;if(!infoOpen)return;if(t.nodeType!==1||t===document.documentElement||t===document.body||t.contains(infoOpen.btn))infoOpen.close(false)},true);
window.addEventListener("resize",function(){if(infoOpen)infoOpen.close(false)});
/* The circled i of the project view's info buttons, drawn the same way, so every info button in the hub looks alike. */
function infoIcon(){var NS="http://www.w3.org/2000/svg",sv=document.createElementNS(NS,"svg");sv.setAttribute("viewBox","0 0 20 20");sv.setAttribute("aria-hidden","true");sv.setAttribute("focusable","false");
[["circle",{cx:10,cy:10,r:8.25,fill:"none",stroke:"currentColor","stroke-width":1.5}],["circle",{cx:10,cy:6.2,r:1.15,fill:"currentColor"}],
["path",{d:"M10 9v5.4",stroke:"currentColor","stroke-width":1.8,"stroke-linecap":"round"}]].forEach(function(p){var n=document.createElementNS(NS,p[0]);for(var k in p[1])n.setAttribute(k,p[1][k]);sv.appendChild(n)});return sv}
function infoButton(label,body){
var b=el("button","ib sp-info");b.type="button";b.appendChild(infoIcon());
b.setAttribute("aria-label",label);b.setAttribute("aria-expanded","false");
var pop=el("div","sp-infobox");pop.hidden=true;pop.setAttribute("role","dialog");pop.setAttribute("aria-label",label);
if(typeof body==="string")pop.textContent=body;else pop.appendChild(body);
pop.addEventListener("click",function(ev){ev.stopPropagation()});
var api={pop:pop,btn:b,close:function(back){kitPopClose(pop);pop.hidden=true;b.setAttribute("aria-expanded","false");if(infoOpen===api)infoOpen=null;if(back)b.focus()}};
b.addEventListener("click",function(ev){ev.stopPropagation();
if(!pop.hidden){api.close(false);return}
if(infoOpen)infoOpen.close(false);
pop.hidden=false;b.setAttribute("aria-expanded","true");infoOpen=api;
/* On a narrow window the stylesheet docks the popup at the bottom, so it takes no place from the script. */
if(window.matchMedia&&matchMedia("(max-width:480px)").matches){if(pop.showPopover){pop.setAttribute("popover","manual");try{pop.showPopover()}catch(x){}}pop.style.left="";pop.style.top=""}
else kitPopOpen(pop,b,4)});
var w=el("span","sp-info-wrap");w.appendChild(b);w.appendChild(pop);return w}
function hostFiles(){return(st.hosts||[]).map(function(h){return h.file})}
/* Antigravity's name says in words that it covers the app and the terminal tool, so the reader's language says it. */
function hostLabel(k){if(k==="antigravity")return kitT("antigravity label");var hs=st.hosts||[];for(var i=0;i<hs.length;i++)if(hs[i].key===k)return hs[i].label;var rs=st.assistants||[];for(i=0;i<rs.length;i++)if(rs[i].key===k)return rs[i].label;
return{claude:"Claude Code",codex:"Codex",grok:"Grok Build"}[k]||k}
function names(keys){var l=keys.map(hostLabel);return l.length<2?l.join(""):kitT("list and",{list:kitJoin(l.slice(0,-1),kitT),last:l[l.length-1]})}

/* View preferences kept in this browser, laid over the settings the page was built with when there is no service. */
function overlay(){try{return JSON.parse(kitLs("kit-view")||"{}")||{}}catch(x){return{}}}
function keepView(sec,lab,val){var o=overlay();o[sec]=o[sec]||{};o[sec][lab]=val;kitLs("kit-view",JSON.stringify(o))}
function isView(sec,lab){return KIT_VIEW.indexOf(sec+"|"+lab)>=0}

var page,nav,msgEl,built=false;
/* The header names Settings and holds its close button, so the page itself starts with the section list; its heading
   stays for screen readers only. */
function build(){built=true;box.textContent="";var h=el("h1","vh",kitT("settings"));h.id="sp-title";box.appendChild(h);
if(!live){var head=el("div","spage-head");head.appendChild(copyNotice("copy cannot save","copy view works"));box.appendChild(head)}
var body=el("div","spage-body");nav=el("nav","sp-nav");nav.setAttribute("aria-label",kitT("settings categories"));
CATS.forEach(function(c){var a=el("a",null,kitT(c[1]));a.href="#settings/"+c[0];a.setAttribute("data-cat",c[0]);a.appendChild(el("span","nbadge"));nav.appendChild(a)});
page=el("section","sp-page");page.tabIndex=-1;page.setAttribute("aria-labelledby","sp-title");
function mark(ev){curRow=ev.target.closest?ev.target.closest(".sp-row,.sp-inst,.krow,.sp-group"):null}page.addEventListener("click",mark,true);page.addEventListener("change",mark,true);
body.appendChild(nav);body.appendChild(page);box.appendChild(body);badge();
nav.addEventListener("scroll",navEdges,{passive:true});window.addEventListener("resize",navEdges)}
/* On a narrow window the categories form one row that scrolls sideways without a scrollbar: the current one is brought
   to the middle, and an edge fades where more categories wait, in the reading direction of the page. */
function navEdges(){if(!nav)return;var max=nav.scrollWidth-nav.clientWidth,x=Math.abs(nav.scrollLeft);
nav.classList.toggle("more-start",max>1&&x>1);nav.classList.toggle("more-end",max>1&&x<max-1)}
function navInView(a){if(a&&nav.scrollWidth>nav.clientWidth){var r=a.getBoundingClientRect(),n=nav.getBoundingClientRect();
nav.scrollLeft+=(r.left+r.width/2)-(n.left+n.width/2)}navEdges()}
function show(c,focus){if(!built)build();if(c==="you")c="instructions";if(!PAGES[c])c="appearance";cat=c;box.hidden=false;headMode();
var as=nav.querySelectorAll("a"),here=null;for(var i=0;i<as.length;i++){if(as[i].getAttribute("data-cat")===c){as[i].setAttribute("aria-current","page");here=as[i]}else as[i].removeAttribute("aria-current")}
navInView(here);draw();if(focus)page.focus({preventScroll:true});
if(live&&!svc.fresh())svc.load().then(function(r){if(r.ok){sync();if(!box.hidden)draw()}})}
function draw(){infoOpen=null;logoHold=null;var keep=window.scrollY;page.textContent="";PAGES[cat](page);msgEl=el("p","sp-msg");msgEl.setAttribute("aria-live","polite");page.appendChild(msgEl);window.scrollTo(0,keep);
if(hitWant&&hitWant.cat===cat)showHit()}
function hide(){box.hidden=true;headMode()}
/* While Settings shows, the header carries its breadcrumb and the gear closes it. */
function headMode(){var on=!box.hidden,c=document.getElementById("kit-crumb");if(c)c.hidden=!on;gear.classList.toggle("is-close",on);badge()}
/* What the settings search looks through: every row each page draws, drawn apart from the screen as refresh does,
   kept until the state changes. */
var ROWS=".sp-row,.sp-sub,.sp-inst,.krow",found=null,hitWant=null;
function words(n,skip){var c=n.cloneNode(true),x=c.querySelectorAll(skip);for(var i=0;i<x.length;i++)x[i].remove();return c.textContent.replace(/\s+/g," ").trim()}
function rowLabel(n){var l=n.matches(".sp-row")?n.firstElementChild:n.matches(".sp-inst")?n.querySelector(".sp-ititle"):n.matches(".krow")?n.querySelector(".krow-title"):n;
return l?words(l,".sp-st,.sp-info-wrap,.ibw"):""}
function rowValue(n){if(!n.matches(".sp-row"))return"";var v=[],i,s=n.querySelectorAll("select"),f=n.querySelectorAll("input[type=text],input[type=number],.seg [aria-pressed=true],.sp-value");
for(i=0;i<s.length;i++)if(s[i].selectedIndex>=0)v.push(s[i].options[s[i].selectedIndex].textContent);
for(i=0;i<f.length;i++)v.push(f[i].tagName==="INPUT"?f[i].value:f[i].textContent);return v.join(" ")}
function rowHelp(n){var h=n.matches(".sp-row")?n.querySelectorAll(".sp-help"):n.matches(".sp-sub")&&n.nextElementSibling&&n.nextElementSibling.matches(".sp-lede")?[n.nextElementSibling]:n.querySelectorAll(".sp-idesc,.sp-hint"),out=[];
/* Help lines read as one text in a result, so a line without its own stop gets one. */
for(var i=0;i<h.length;i++)if(!h[i].hidden){var t=words(h[i],".sp-st");if(t)out.push(/[.!?:。！？।۔]$/.test(t)?t:t+".")}return out.join(" ")}
function index(){if(found)return found;var u=uid,row=curRow,list=[];found=list;
CATS.forEach(function(c){var sec=el("section"),where=kitT(c[1]);try{PAGES[c[0]](sec)}catch(x){return}
var rs=sec.querySelectorAll(ROWS);for(var i=0;i<rs.length;i++){var lab=rowLabel(rs[i]);if(lab)list.push({cat:c[0],where:where,label:lab,help:rowHelp(rs[i]),value:rowValue(rs[i])})}});
uid=u;curRow=row;return list}
function find(q,limit){return kitSettingsFind(index(),q,limit||50)}
/* A search result opens its page and marks its row; the row is found again by its label, so a row opened since the
   search was drawn does not shift the mark. */
function mark(c,k){var e=index()[k];if(!e)return;hitWant={cat:c,label:e.label};if(!box.hidden&&cat===c)showHit()}
function showHit(){var want=hitWant;hitWant=null;var old=page.querySelectorAll(".hit");for(var i=0;i<old.length;i++)old[i].classList.remove("hit");
var rs=page.querySelectorAll(ROWS),n=null;for(i=0;i<rs.length;i++)if(rowLabel(rs[i])===want.label){n=rs[i];break}if(!n)return;
n.classList.add("hit");if(n.scrollIntoView)n.scrollIntoView({block:"center"});var f=n.querySelector("select,input,textarea,button,summary");if(f&&f.focus)f.focus({preventScroll:true})}
/* A change on disk while the settings show: the page is drawn once from the state before and once from the state now,
   and only what differs reaches the screen, a changed row as a fresh row with its own controls. Both drawings number
   their fields alike, so ids play no part in the comparison. Returns kitMerge's result, or null when nothing shows. */
function refresh(old,now,o){if(box.hidden||!built)return null;var u=uid,a=el("section"),b=el("section"),row=curRow,r;
st=old;try{PAGES[cat](a)}finally{st=now}uid=u;PAGES[cat](b);curRow=row;
found=null;r=kitMerge(a,b,page,{ids:false,take:true,held:o&&o.held,atomic:function(x){return x.nodeType===1&&/(^|\s)(sp-row|sp-inst|krow)(\s|$)/.test(x.getAttribute("class")||"")}});
badge();return r}
window.kitSettings={show:show,hide:hide,refresh:refresh,section:function(){return cat},find:find,mark:mark};
gear.addEventListener("click",function(){if(!box.hidden&&window.kitCloseSettings){window.kitCloseSettings();return}location.hash="#settings/"+(openNotices()?"setup":cat)});
function openNotices(){return((st.integrity||{}).items||[]).length}
function changeIcon(n){var w=el("span","chg-ico");w.setAttribute("aria-hidden","true");var NS="http://www.w3.org/2000/svg",sv=document.createElementNS(NS,"svg");sv.setAttribute("viewBox","0 0 12 12");
var p=document.createElementNS(NS,"path");p.setAttribute("d","M2.5 5a3.5 3.5 0 0 1 6.3-1.6M9.5 7a3.5 3.5 0 0 1-6.3 1.6M8.8 1.6v1.9H6.9M3.2 10.4V8.5h1.9");p.setAttribute("fill","none");p.setAttribute("stroke","currentColor");p.setAttribute("stroke-width","1.3");
sv.appendChild(p);w.appendChild(sv);if(n!=null)w.appendChild(document.createTextNode(kitNum(n)));return w}
function badge(){var n=openNotices(),b=document.getElementById("kit-gear-badge");
if(b){b.hidden=!n;b.textContent="";if(n)b.appendChild(changeIcon(n))}gear.setAttribute("aria-label",!box.hidden?kitT("close settings"):n?kitT("settings with changes",{n:kitNum(n)}):kitT("settings"));
var per=kitNoticeCounts((st.integrity||{}).items),bs=nav?nav.querySelectorAll(".nbadge"):[];
for(var i=0;i<bs.length;i++){var k=per[bs[i].parentNode.getAttribute("data-cat")]||0;bs[i].hidden=!k;bs[i].textContent="";
if(k){bs[i].appendChild(changeIcon(k));bs[i].setAttribute("aria-label",kitT("changes to review count",{n:kitNum(k)}))}else bs[i].removeAttribute("aria-label")}}
var noticeRows={};
function noticeLink(id){var ids=noticeRows[id]||[];if(!ids.length)return null;var a=el("a","chg-link");a.href="#settings/setup";
a.setAttribute("aria-label",kitT("changes to review in setup",{n:kitNum(ids.length)}));a.title=a.getAttribute("aria-label");a.appendChild(changeIcon(ids.length));
a.addEventListener("click",function(){ids.forEach(function(x){noticeOpen[x]=true})});return a}
/* The accent swatch shows the accent of the mode on screen, so the page is drawn again when the system mode changes. */
if(window.matchMedia){var mq=matchMedia("(prefers-color-scheme: dark)");if(mq.addEventListener)mq.addEventListener("change",function(){if(!box.hidden&&cat==="appearance")draw()})}
function say(t,cls){if(msgEl){msgEl.textContent=t;msgEl.className="sp-msg"+(cls?" "+cls:"")}}
function rowSay(where,t,cls){if(!where)return;var m=where.querySelector(".sp-st");if(!m){m=el("span","sp-st");m.setAttribute("aria-live","polite");var l=where.querySelector(".sp-row>label,.sp-row>.sp-lab,.sp-ititle,.krow-title,label,h4");if(l)l.appendChild(m);else where.insertBefore(m,where.firstChild)}
kitNote(m,t,cls,"sp-st")}
/* One change, saved through the service at once. where is the row that reports the result. */
function send(change,done,where){where=where||curRow;if(!live){rowSay(where,kitT("copy cannot save short"),"err");if(done)done(false);return}
rowSay(where,kitT("saving"));svc.change(change).then(function(r){sync();
if(r.ok){rowSay(where,kitT("saved"),"ok");say("");if(done)done(true,r.body);return}
rowSay(where,svc.err(r.body),"err");if(done)done(false,r.body)})}
function hub(sec,lab,val){S()[sec][lab]=val;var where=curRow;if(sec==="Appearance")applyLook();
var route=kitPrefRoute(sec,lab,live);
if(route==="off"){rowSay(where,kitT("copy cannot save short"),"err");return}
if(route==="service"&&!isView(sec,lab)){send({kind:"hub",values:[[sec,lab,val]]},null,where);return}
keepView(sec,lab,val);
if(route==="browser"){rowSay(where,kitT("saved in browser"),"ok");return}
/* A view preference sets one value, so a file another program changed meanwhile is read again and the value set on it. */
rowSay(where,kitT("saving"));svc.project({kind:"hub",values:[[sec,lab,val]]}).then(function(r){sync();rowSay(where,r.ok?kitT("saved"):svc.err(r.body),r.ok?"ok":"err")})}
function needs(ctl){if(!live){var all=ctl.querySelectorAll?ctl.querySelectorAll("input,select,textarea,button"):[];ctl.disabled=true;for(var i=0;i<all.length;i++)all[i].disabled=true}return ctl}
/* A file copy of the hub cannot save: one notice at the top of a page says so, in place of a line under each control.
   It points to the Kit hub shortcut only when the installer made one ("copy cannot save" and "copy cannot save no
   shortcut", "copy cannot save project" and "copy cannot save project no shortcut"). */
function copyNotice(main,second){var n=el("div","sp-copy");n.setAttribute("role","note");n.appendChild(el("p",null,kitT(main+(st.shortcut?"":" no shortcut"))));
if(second)n.appendChild(el("p",null,kitT(second)));return n}
/* Keep labels and help in the same place across settings by building rows only through row() and pair().
   Help accepts a string, a node, a styled line {t, cls}, or a list of these. */
function row(label,ctl,help){var r=el("div","sp-row"),pairs=ctl.classList&&ctl.classList.contains("sp-pair"),
tg=pairs?null:ctl.id?ctl:ctl.querySelector?ctl.querySelector("select,input,textarea"):null,l;
if(tg&&tg.id){l=el("label");l.htmlFor=tg.id}else l=el("span","sp-lab");
if(typeof label==="string")l.textContent=label;else l.appendChild(label);l.title=l.textContent;r.appendChild(l);
var w=el("div","sp-ctl");w.appendChild(ctl);r.appendChild(w);
/* Sets help line i (0 when left out), adding it under the others when there are fewer; an empty text hides it. */
r.help=function(t,cls,i){var hs=w.querySelectorAll(":scope>.sp-help"),hp=hs[i||0];if(!hp){hp=el("p","sp-help");w.appendChild(hp)}
hp.textContent="";if(t&&typeof t==="object")hp.appendChild(t);else hp.textContent=t||"";hp.className="sp-help"+(cls?" "+cls:"");hp.hidden=!t;return hp};
var n=0;[].concat(help==null?[]:help).forEach(function(h){if(!h)return;if(h.t!=null)r.help(h.t,h.cls,n++);else r.help(h,null,n++)});return r}
function pair(label,items,help){var g=el("div","sp-pair");g.setAttribute("role","group");g.setAttribute("aria-label",label);
items.forEach(function(it){var l=el("label","sp-pair-item");l.appendChild(it[1]);l.appendChild(el("span",null,it[0]));g.appendChild(l)});return row(label,g,help)}
/* A section opens with its heading and one intro line; its first row follows directly. add, when set, is
   [kind, label key]: the page's add button, on the heading's line and aligned to the end. */
function sectionHead(p,title,lede,add){var h=el("h2",null,title);
if(add){var b=needs(button(kitT(add[1]),function(){PAGES._add=PAGES._add===add[0]?null:add[0];draw();
var again=document.querySelector('.sp-page>h2 [data-add="'+add[0]+'"]');if(again)again.focus({preventScroll:true})},"sp-addbtn"));
b.setAttribute("data-add",add[0]);b.setAttribute("aria-controls","sp-addform");b.setAttribute("aria-expanded",PAGES._add===add[0]?"true":"false");h.appendChild(b)}
p.appendChild(h);p.appendChild(el("p","sp-lede",lede))}
function group(p,title,lede,folded){var g=el(folded?"details":"section","sp-group");g.appendChild(el(folded?"summary":"h3","sp-sub",title));
g.appendChild(el("p","sp-lede",lede));p.appendChild(g);return g}
function shown(text,literal){return literal?lit("span","sp-value",text):el("span","sp-value",text)}
var uid=0;function nid(){return"sp-f"+(++uid)}
function seg(vals,cur,fn,label){var g=el("div","seg");g.setAttribute("role","group");g.setAttribute("aria-label",label);
for(var i=0;i<vals.length;i++)(function(v){var b=el("button",null,v[1]);b.type="button";b.setAttribute("aria-pressed",v[0]===cur?"true":"false");
b.addEventListener("click",function(){var bs=g.querySelectorAll("button");for(var k=0;k<bs.length;k++)bs[k].setAttribute("aria-pressed",bs[k]===b?"true":"false");fn(v[0])});g.appendChild(b)})(vals[i]);return g}
function subTabs(vals,cur,fn,label){var t=el("div","tablist sub");t.setAttribute("role","tablist");t.setAttribute("aria-label",label);
vals.forEach(function(v){var b=el("button",null,v[1]);b.type="button";b.setAttribute("role","tab");b.setAttribute("aria-selected",v[0]===cur?"true":"false");b.tabIndex=v[0]===cur?0:-1;
if(/^(claude|codex|antigravity|grok)$/.test(v[0])){b.setAttribute("data-host",v[0]);var d=el("i","dot sw-assistant-"+v[0]);d.setAttribute("aria-hidden","true");b.insertBefore(d,b.firstChild)}
if(v[2]){var c=el("span","cnt",v[2]);b.appendChild(document.createTextNode(" "));b.appendChild(c)}
b.addEventListener("click",function(){var bs=t.querySelectorAll("[role=tab]");for(var k=0;k<bs.length;k++){bs[k].setAttribute("aria-selected",bs[k]===b?"true":"false");bs[k].tabIndex=bs[k]===b?0:-1}fn(v[0])});b.addEventListener("keydown",function(ev){var bs=[].slice.call(t.querySelectorAll("[role=tab]")),i=bs.indexOf(b),d=ev.key==="ArrowRight"?1:ev.key==="ArrowLeft"?-1:0;if(!d)return;ev.preventDefault();var n=bs[(i+d+bs.length)%bs.length];n.focus();n.click()});t.appendChild(b)});return t}
function select(vals,cur,fn){var s=el("select");s.id=nid();for(var i=0;i<vals.length;i++){var o=el("option",null,vals[i][1]);o.value=vals[i][0];if(vals[i][2])o.lang=vals[i][2];if(vals[i][0]===cur)o.selected=true;s.appendChild(o)}s.addEventListener("change",function(){fn(s.value)});return s}
function input(val,type){var i=el("input");i.type=type||"text";i.id=nid();i.value=val==null?"":val;if(i.type!=="number")i.className="sp-full";return i}
function area(val,rows){var t=el("textarea","sp-full");t.id=nid();t.value=val==null?"":val;t.rows=rows||4;return t}
function button(t,fn,cls){var b=el("button",cls||null,t);b.type="button";b.addEventListener("click",fn);return b}
function toggle(on,fn){var c=el("input","kh-switch");c.type="checkbox";c.id=nid();c.checked=!!on;c.addEventListener("change",function(){fn(c.checked,c)});return c}
/* The one colour control of the hub: a swatch and its code, kept in step both ways. A code that is not a colour is
   marked and not used; fn receives each valid colour. */
function colourCtl(val,fn,label){var w=el("div","kh-colour"),sw=el("input"),tx=el("input");sw.type="color";tx.type="text";tx.id=nid();tx.spellcheck=false;tx.setAttribute("translate","no");
sw.setAttribute("aria-label",kitT("colour picker",{name:label}));tx.setAttribute("aria-label",kitT("colour code",{name:label}));
function hex(v){var c=toHex(v);return c}function set(v){tx.value=v;var h=hex(v);if(h)sw.value=h}set(val||"#000000");
sw.addEventListener("input",function(){tx.value=sw.value;tx.setCustomValidity("");w.classList.remove("bad");fn(sw.value,false)});
sw.addEventListener("change",function(){fn(sw.value,true)});
tx.addEventListener("input",function(){var h=hex(tx.value);w.classList.toggle("bad",!h);if(h){sw.value=h;fn(tx.value.trim(),false)}});
tx.addEventListener("change",function(){var h=hex(tx.value);if(!h){tx.setCustomValidity(kitT("colour code rule"));if(tx.reportValidity)tx.reportValidity();return}tx.setCustomValidity("");fn(tx.value.trim(),true)});
w.appendChild(sw);w.appendChild(tx);w.set=set;w.text=tx;return w}
/* A CSS colour as #rrggbb, read by the browser itself so hex, rgb() and hsl() all work; null when it is not a colour. */
var probe=null;function toHex(v){v=String(v||"").trim();if(!v||!/^(#[0-9a-f]{3,8}|rgba?\([^()]*\)|hsla?\([^()]*\))$/i.test(v))return null;
if(!probe){probe=document.createElement("canvas").getContext("2d")}if(!probe)return/^#[0-9a-f]{6}$/i.test(v)?v:null;probe.fillStyle="#010203";probe.fillStyle=v;var a=probe.fillStyle;
if(a==="#010203"&&!/^#010203$/i.test(v))return null;if(/^#[0-9a-f]{6}$/i.test(a))return a;var m=/rgba?\((\d+),\s*(\d+),\s*(\d+)/.exec(a);if(!m)return null;
return"#"+[m[1],m[2],m[3]].map(function(n){return("0"+(+n).toString(16)).slice(-2)}).join("")}
/* The 21 packs, each listed by its own name and marked with its own language so it is read and spoken correctly. */
function packList(){var ps=(window.KIT_UI&&KIT_UI.packs)||[["en","English"]],a=[];for(var i=0;i<ps.length;i++)a.push([ps[i][0],ps[i][1],ps[i][0]]);return a}
function packName(code){var ps=packList();for(var i=0;i<ps.length;i++)if(ps[i][0]===code)return ps[i][1];return code}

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
/* preview, while a theme adjustment is being edited, lays one unsaved value over the saved ones. */
var preview=null,logoHold=null,themeAdding=false,themeConfirm=false,adjustOpen=false,tokenEdit=null,countLab=null;
function tokensCss(){var t=S()["Token overrides"]||{},all=Object.assign({},t.all||{}),light=Object.assign({},t.light||{}),dark=Object.assign({},t.dark||{});
if(preview){var dst=preview.mode==="light"?light:preview.mode==="dark"?dark:all;dst[preview.token]=preview.value}return overlayCss(all,light,dark)}
function themeName(){var t=S()["Appearance"]["Theme"];if(t==="quiet")t="default";return TH.themes[t]?t:"default"}
function logoMarkup(){if(logoHold==="theme"){var th=TH.themes[themeName()];return th?th.logo:""}if(typeof logoHold==="string")return logoHold;var ap=S()["Appearance"];if(ap["Logo"]==="brand"&&TH.brand_logo)return TH.brand_logo;var t=TH.themes[themeName()];return t?t.logo:""}
/* A logo is markup the tracker already cleaned, or a data image of a kind the service stores. An SVG is parsed and
   copied in, never written as HTML. */
function setLogo(target,markup){target.textContent="";if(!markup)return false;
if(/^<img /.test(markup)){var m=/src="(data:image\/(?:png|jpeg|webp|gif|avif|x-icon);base64,[A-Za-z0-9+\/=]+)"/.exec(markup);if(!m)return false;var im=document.createElement("img");im.alt="";im.src=m[1];target.appendChild(im);return true}
var doc=null;try{doc=new DOMParser().parseFromString(markup,"image/svg+xml")}catch(x){return false}
var svg=doc&&doc.documentElement;if(!svg||svg.nodeName!=="svg")return false;target.appendChild(document.importNode(svg,true));return true}
function productName(){var n=S()["Appearance"]["Product name"];return n&&n!=="Kit hub"?n:kitT("kit hub")}
function applyBrand(){var ap=S()["Appearance"],lb=document.getElementById("kit-logo"),name=document.getElementById("kit-product");if(!lb)return;
var shown=ap["Show logo"]!=="no"&&setLogo(lb,logoMarkup());lb.hidden=!shown;lb.parentNode.classList.toggle("has-logo",!!shown);
if(name){name.textContent=productName();name.hidden=ap["Show name"]==="no"&&shown}lb.parentNode.setAttribute("aria-label",productName());if(window.kitSetTitle)window.kitSetTitle(productName())}
function applyLook(){var ap=S()["Appearance"],t=TH.themes[themeName()];
document.getElementById("kit-theme").textContent=t?t.css:"";document.getElementById("kit-look").textContent=lookCss(ap);document.getElementById("kit-tokens").textContent=tokensCss();
if(ap["Mode"]==="light"||ap["Mode"]==="dark")root.setAttribute("data-theme",ap["Mode"]);else root.removeAttribute("data-theme");
root.setAttribute("data-density",ap["Density"]);root.setAttribute("data-motion",ap["Reduced motion"]);applyBrand();if(window.kitHome)window.kitHome.draw()}
function applyDash(){var d=S()["Dashboard"],K=window.kitHome;if(!K)return;K.setDefault(d["Time window"]);K.setWindow(d["Time window"]);
K.setColumns(String(d["Columns"]||"").split(",").map(function(x){return x.trim()}));K.setShow(d["Projects to show"]==="active"?"active":"all");K.sort(d["Sort"])}
function themeAccent(){var v=getComputedStyle(root).getPropertyValue("--kh-accent").trim();return toHex(v)||"#1b5fcc"}
function noHosts(p,key){if((st.hosts||[]).length)return false;p.appendChild(el("p","empty",kitT(key||"no global file")));return true}
function firstSentence(t){t=String(t||"").replace(/\*\*/g,"").replace(/`/g,"").replace(/\s+/g," ").trim();var m=/^.*?[.!?:](?=\s|$)/.exec(t);
var f=m?m[0]:t;return f.length>140?f.slice(0,139)+"…":f}
function windowPick(cur,fn){var w=el("div","wctl on");w.setAttribute("role","group");w.setAttribute("aria-label",kitT("time window"));
var g=el("span","seg");w.appendChild(g);
[7,30,90].forEach(function(n){var b=el("button",null,kitWinLabel(n));b.type="button";b.setAttribute("data-win",String(n));g.appendChild(b)});
var l=el("label","wnum"),i=el("input");i.type="number";i.min="1";i.max="3650";i.step="1";i.setAttribute("data-wnum","");i.setAttribute("aria-label",kitT("number of days"));i.id=nid();
l.appendChild(i);l.appendChild(el("span",null,kitT("days unit")));w.appendChild(l);var all=el("button",null,kitT("all time button"));all.type="button";all.setAttribute("data-win","all");g.appendChild(all);
var n0=kitWinParse(cur)||30;kitWinCtl(w,function(){return n0},function(n){if(n){n0=n;fn(String(n))}});return w}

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
function unifiedRows(t){return String(t||"").replace(/\r\n/g,"\n").split("\n").filter(function(l,i,all){return l||i<all.length-1}).map(function(l){
var c=l.charAt(0);return/^(---|\+\+\+) /.test(l)?null:c==="@"?null:c==="+"?["+",l.slice(1)]:c==="-"?["-",l.slice(1)]:[" ",c===" "?l.slice(1):l]}).filter(function(r){return r})}
function diffSummary(rows){var c=kitDiffCount(rows),out=[];if(c.changed)out.push(kitT(c.changed===1?"diff one changed":"diff changed",{n:kitNum(c.changed)}));
if(c.added)out.push(kitT(c.added===1?"diff one added":"diff added",{n:kitNum(c.added)}));if(c.removed)out.push(kitT(c.removed===1?"diff one removed":"diff removed",{n:kitNum(c.removed)}));return out.join(", ")}
function diffBox(rows,from,to){var d=el("div","kdiff"),any=rows.some(function(r){return r[0]!==" "});
if(!any){d.appendChild(el("p","kdiff-same",kitT("diff same")));return d}
var top=el("div","kdiff-top");top.appendChild(el("p","kdiff-sum",diffSummary(rows)));var leg=el("p","kdiff-leg");
var a=el("span","kd-key kd-del"),b=el("span","kd-key kd-add");a.appendChild(el("b",null,"−"));a.appendChild(document.createTextNode(" "+from));
b.appendChild(el("b",null,"+"));b.appendChild(document.createTextNode(" "+to));leg.appendChild(a);leg.appendChild(b);top.appendChild(leg);d.appendChild(top);
var keep={},i,k;for(i=0;i<rows.length;i++)if(rows[i][0]!==" ")for(k=i-3;k<=i+3;k++)keep[k]=1;
var lines=el("div","kd-lines"),gap=[];lines.setAttribute("translate","no");
function line(r){var x=el("div","kd"+(r[0]==="+"?" kd-add":r[0]==="-"?" kd-del":""));x.appendChild(el("span","kd-sign",r[0]==="+"?"+":r[0]==="-"?"−":""));var t=el("span","kd-text",r[1]||" ");t.dir="auto";x.appendChild(t);return x}
function flush(){if(!gap.length)return;var run=gap;gap=[];var g=button(kitT("show unchanged",{n:kitNum(run.length)}),function(){var frag=document.createDocumentFragment();run.forEach(function(r){frag.appendChild(line(r))});g.replaceWith(frag)},"kd-gap");lines.appendChild(g)}
for(i=0;i<rows.length;i++){if(!keep[i]){gap.push(rows[i]);continue}flush();lines.appendChild(line(rows[i]))}
flush();d.appendChild(lines);return d}
/* An expander that builds what it shows on demand, so a long file is compared only when someone asks. */
function expander(label,make,cls){var w=el("div","kx"+(cls?" "+cls:"")),b=el("button","kx-btn",label),body=null;b.type="button";b.setAttribute("aria-expanded","false");
b.addEventListener("click",function(){var on=b.getAttribute("aria-expanded")!=="true";b.setAttribute("aria-expanded",on?"true":"false");
if(on){body=make();body.classList.add("kx-body");w.appendChild(body)}else if(body){body.remove();body=null}});w.appendChild(b);return w}
/* A long text the state stores once for every assistant that has it (hub_service.state). */
function textOf(it){return it.tref?((st.texts||{})[it.tref]||""):it.text||""}
function itemTitle(it){return it.tkey?kitT(it.tkey,it.targs||{}):it.title||it.name}
function itemSummary(it){return it.summary_key?kitT(it.summary_key):it.summary||""}

function copyText(c){return c.tref?((st.texts||{})[c.tref]||""):c.text||""}
/* The kit's original for one copy (hub_kit.copies): an unchanged copy is its own original, a changed or removed copy
   carries it, and a text of the user's own has none. */
function copyOrig(c){if(c.status==="default")return copyText(c);var d=c.dref?((st.texts||{})[c.dref]||""):c.default||"";return d||null}
function hostItem(e,k){var h=(st.hosts||[]).filter(function(x){return x.key===k})[0],c=e.copies[k];if(!h||!c)return null;
return((e.kind==="core"?h.items:h.kit)||[]).filter(function(y){return(e.kind==="core"||y.file===c.file)&&y.key===e.key})[0]||null}
function entryItem(e){var ks=Object.keys(e.copies);for(var i=0;i<ks.length;i++){var it=hostItem(e,ks[i]);if(it)return it}return{}}
function copyHosts(e){return(st.hosts||[]).map(function(h){return h.key}).filter(function(k){return!!e.copies[k]})}
/* Hooks and role files speak each assistant's own dialect, so a save there writes one assistant's copy only. */
function sharedText(e){return!(e.kind==="hooks"||/^kit:role:/.test(e.id))}
function markOf(e){var cs=copyHosts(e).map(function(k){return e.copies[k]});
if(cs.length&&cs.every(function(c){return c.status==="added"}))return"yours";
return e.differs||cs.some(function(c){return c.status==="changed"||c.status==="removed"})?"edited":"kit"}
function sameText(a,b){return String(a||"").replace(/\r\n/g,"\n")===String(b||"").replace(/\r\n/g,"\n")}
function hostTag(k){var t=el("span","htag");t.appendChild(el("i","dot sw-assistant-"+k));t.appendChild(el("span",null,hostLabel(k)));return t}
var instOpen={};
window.kitOpenRow=function(id){if(id)instOpen[id]=true};
/* The name of an instruction as its row shows it: a paragraph of the global file by its kit name or its first
   sentence, any other kit text by its title. */
function entryTitle(e){if(e.kind!=="core")return itemTitle(entryItem(e));if(e.item)return kitT("instr "+e.item);
var k=copyHosts(e).filter(function(x){return e.copies[x].status!=="removed"})[0]||copyHosts(e)[0];return k?firstSentence(copyText(e.copies[k])||copyOrig(e.copies[k])):""}
function groupName(g){return kitT("group "+g)}
function assistCell(hosts){var w=instrPart("span","sp-iadots","cell");(hosts||[]).forEach(function(k){var d=el("i","dot sw-assistant-"+k);
d.setAttribute("role","img");d.setAttribute("aria-label",hostLabel(k));d.title=hostLabel(k);w.appendChild(d)});return w}
function roleCell(roles){var w=instrPart("span","sp-irole","cell");(roles||[]).forEach(function(g){var m=el("span","sp-role"+(g==="any"?" is-any":"")),dot=el("i","sp-gmark sw-instr-"+g);
dot.setAttribute("aria-hidden","true");m.appendChild(dot);m.appendChild(document.createTextNode(" "+groupName(g)));w.appendChild(m)});return w}
/* An instruction's weight: a small bar in its group's colour against the largest row (max tokens), then the
   estimate, read aloud as "about n tokens". A hook that adds no text says none. */
function weightCell(tokens,max,kind){if(tokens==null)return instrPart("span","sp-iweight","cell",kitT("weight none"));
var w=instrPart("span","sp-iweight","cell"),tr=el("span","sp-wtrack"),f=el("span","sp-wfill sw-instr-"+(kind||"global"));tr.setAttribute("aria-hidden","true");
f.style.width=(max>0?Math.max(tokens>0?2:0,100*tokens/max):0).toFixed(2)+"%";tr.appendChild(f);w.appendChild(tr);
var n=el("span","sp-wnum",kitT("about tokens",{n:kitNum(tokens)}));n.setAttribute("aria-hidden","true");w.appendChild(n);
var sr=el("span","kh-sr",kitT("tokens about n",{n:kitNum(tokens)}));w.appendChild(sr);return w}
function instrPart(tag,cls,role,text){var part=el(tag,cls,text);part.setAttribute("role",role);return part}
function rowCells(head,r){var nm=instrPart("div","sp-iname","cell");head.appendChild(nm);head.appendChild(assistCell(r.hosts));head.appendChild(roleCell(r.roles));
head.appendChild(instrPart("span","sp-iorigin","cell",kitInstrOrigin(r)));
var pr=instrPart("span","sp-ipriority","cell",kitInstrPriority(r));
if(!r.event){var rank=kitInstrRank(r);if(rank>=4&&rank<7)pr.title=kitT("priority kit ritual help")}
head.appendChild(pr);return nm}
function rowDetails(li){var row=instrPart("div",null,"row"),cell=instrPart("div",null,"cell");
cell.setAttribute("aria-colspan","7");row.appendChild(cell);li.appendChild(row);return cell}
function sharedNote(cell,roles){if(roles.length>1)cell.appendChild(el("span","sp-ishared",kitT("shared roles",{names:kitT("list and",{list:roles.slice(0,-1).map(groupName).join(", "),last:groupName(roles[roles.length-1])})})))}
function instRow(r,max){var e=r.e,core=e.kind==="core",it=entryItem(e),keys=copyHosts(e),mark=r.mark,shared=sharedText(e),
active=keys.filter(function(k){return e.copies[k].status!=="removed"}),first=active[0]||keys[0],
li=instrPart("li","sp-inst"+(mark==="yours"?" added":mark==="edited"?" changed":""),"rowgroup"),head=instrPart("div","sp-ihead","row");li.setAttribute("data-mark",mark);
var roles=r.roles,cell=rowCells(head,r),title=el("span","sp-ititle",r.title);
if(core?!e.item:!it.tkey)title.dir="auto";cell.appendChild(title);
if(e.rail){var rm=el("span","sp-railmark",kitT("rail mark"));rm.title=kitT("rail "+e.rail);cell.appendChild(rm)}
if(mark==="yours")cell.appendChild(el("span","imark yours",kitT("mark yours")));
else if(mark==="edited")cell.appendChild(el("span","imark edited",kitT(active.length?"mark customized":"badge removed")));
var nl=noticeLink(e.id);if(nl)cell.appendChild(nl);sharedNote(cell,roles);
head.appendChild(weightCell(r.tokens,max,roles[0]));
var ed=el("div","sp-ibody");ed.hidden=!instOpen[e.id];
/* Opening the view only shows texts, so it works in a file copy too; what saves is off there. */
/* An open instruction is marked on its row and eases in and out; the closing body stays visible until its animation
   ends, with a timer in case reduced motion turns the animation off. */
function setOpen(on){instOpen[e.id]=on;li.classList.toggle("sp-open",on);eb.setAttribute("aria-expanded",on?"true":"false");clearTimeout(ed.kt);
if(on){ed.classList.remove("closing");ed.hidden=false}else if(!ed.hidden){ed.classList.add("closing");ed.kt=setTimeout(function(){ed.hidden=true;ed.classList.remove("closing")},200)}}
var eb=button(kitT("edit"),function(){setOpen(ed.hidden||ed.classList.contains("closing"))},"sp-edit");
eb.setAttribute("aria-expanded",ed.hidden?"false":"true");if(!ed.hidden)li.classList.add("sp-open");
var editCell=instrPart("div","sp-iedit","cell");if(!it.too_long)editCell.appendChild(eb);head.appendChild(editCell);li.appendChild(head);
var details=rowDetails(li);
var sum=el("p","sp-isum",core?(e.item?kitT("instr "+e.item+" summary"):kitT("own instruction")):itemSummary(it));if(!core&&!it.summary_key)sum.dir="auto";details.appendChild(sum);
if(it.too_long)details.appendChild(el("p","sp-hint",kitT("kit text too long",{file:tilde(e.copies[first].path)})));
function write(list){curRow=li;var i=0;(function next(){if(i>=list.length){draw();return}send(list[i++],function(ok){if(ok)next()},li)})()}
function change(k,text,reset,ok,only){var c=e.copies[k],ch=core?{kind:"item",host:k,key:e.key}:{kind:"kit",file:c.file,key:e.key};
ch.text=text;ch.reset=!!reset;ch.confirm=!!ok;if(only)ch.only=true;return ch}
/* Putting the kit's original back is a confirmed step already, so it also stands for the safety rail's confirmation. */
function restore(ks){write(ks.map(function(k){return change(k,"",true,true,true)}))}
function needsRestore(k){var c=e.copies[k],o=copyOrig(c);return o!=null&&(c.status==="removed"||!sameText(o,copyText(c)))}
function confirmIn(box,text,yes,fn){box.setAttribute("data-kit-ask","");box.textContent="";box.appendChild(el("span",null,text+" "));box.appendChild(button(yes,function(){box.hidden=true;fn()},"primary"));
box.appendChild(document.createTextNode(" "));box.appendChild(button(kitT("cancel"),function(){box.hidden=true}));box.hidden=false}
function column(k){var c=e.copies[k],o=copyOrig(c),col=el("section","sp-col"),hd=el("h4","sp-colhead");hd.appendChild(hostTag(k));hd.appendChild(lit("code","sp-colpath",tilde(c.path)));col.appendChild(hd);
col.setAttribute("aria-label",hostLabel(k));
var twin=keys.filter(function(x){return x!==k&&sameText(e.copies[x].path,c.path)});
if(twin.length)col.appendChild(el("p","sp-hint",kitT("same file as",{names:names(twin)})));
if(c.status==="removed")col.appendChild(el("p","sp-hint",kitT("copy removed",{name:hostLabel(k)})));
else if(o!=null)col.appendChild(sameText(o,copyText(c))?el("p","sp-hint",kitT("copy same")):diffBox(diffLines(o,copyText(c)),kitT("diff kit original"),kitT("diff copy of",{name:hostLabel(k)})));
if(needsRestore(k)){var ask=el("div","sp-confirm");ask.hidden=true;
col.appendChild(needs(button(kitT("restore copy"),function(){confirmIn(ask,kitT("restore copy confirm",{names:names([k].concat(twin))}),kitT("restore yes"),function(){restore([k])})})));col.appendChild(ask)}
return col}
var hasOrig=keys.some(function(k){return copyOrig(e.copies[k])!=null});
if(hasOrig){var cols=el("div","sp-cols sp-idiff");keys.forEach(function(k){cols.appendChild(column(k))});ed.appendChild(cols)}
else ed.appendChild(files(keys.map(function(k){return e.copies[k].path})));
var target=first,tx=el("div","sp-itext"),ta=area(""),bd=el("div","sp-ibox");tx.hidden=hasOrig;
function load(k){target=k;ta.value=copyText(e.copies[k])||copyOrig(e.copies[k])||"";ta.rows=Math.min(18,Math.max(5,(ta.value.match(/\n/g)||[]).length+1));boxDiff()}
if(!shared&&keys.length>1)tx.appendChild(seg(keys.map(function(k){return[k,hostLabel(k)]}),target,load,kitT("edit copy of")));
ta.dir="auto";if(e.kind==="hooks"){ta.classList.add("kcode");ta.dir="ltr";ta.spellcheck=false}ta.setAttribute("aria-label",kitT("instruction text"));
tx.appendChild(ta);tx.appendChild(bd);
if(shared&&e.differs&&active.length>1)tx.appendChild(el("p","sp-hint",kitT("copies differ save all",{names:names(active)})));
/* Once the box holds a change, it is compared with the kit's original under the box, because Save writes that text. */
function boxDiff(){bd.textContent="";var o=copyOrig(e.copies[target]);if(o!=null&&!sameText(ta.value,copyText(e.copies[target])))bd.appendChild(diffBox(diffLines(o,ta.value),kitT("diff kit original"),kitT("diff in the box")))}
var tools=el("div","sp-itools"),ask=el("div","sp-confirm");ask.hidden=true;
function textBtn(){tb.textContent=kitT(tx.hidden?"edit the text":"hide the text");tb.setAttribute("aria-expanded",tx.hidden?"false":"true")}
var tb=button("",function(){tx.hidden=!tx.hidden;textBtn();if(!tx.hidden)ta.focus()});textBtn();tools.appendChild(tb);
var todo=keys.filter(needsRestore);
if(todo.length)tools.appendChild(needs(button(kitT("restore all"),function(){confirmIn(ask,kitT("restore confirm",{names:names(todo)}),kitT("restore yes"),function(){restore(todo)})})));
var conf=el("div","sp-confirm");conf.hidden=true;
function go(ok){if(e.rail&&!ok){confirmIn(conf,kitT("rail confirm",{rail:kitT("rail "+e.rail)}),kitT("save anyway"),function(){go(true)});return}
write([change(target,ta.value,false,ok,!shared)])}
var acts=el("div","sp-actions sp-iacts"),save=button(kitT("save"),function(){go(false)},"primary");save.disabled=true;
acts.appendChild(button(kitT("cancel"),function(){load(target);tx.hidden=hasOrig;textBtn();ask.hidden=true;conf.hidden=true;save.disabled=true;ed.hidden=true;instOpen[e.id]=false;eb.setAttribute("aria-expanded","false")}));acts.appendChild(save);
var wait=0;ta.addEventListener("input",function(){save.disabled=!live||sameText(ta.value,copyText(e.copies[target]));clearTimeout(wait);wait=setTimeout(boxDiff,200)});load(target);
if(hasOrig){ed.appendChild(tools);ed.appendChild(ask)}ed.appendChild(tx);
var many=(st.hosts||[]).length>1;
if(many)ed.appendChild(el("p","sp-applies"+(shared&&active.length>1?"":" own"),!shared?kitT("saves copy only"):active.length>1?kitT("saves for",{names:names(active)}):kitT("saves only for",{name:hostLabel(first)})));
ed.appendChild(conf);ed.appendChild(acts);details.appendChild(ed);return li}

function skillParts(t){t=String(t||"").replace(/\r\n/g,"\n");var m=/^---\n[\s\S]*?description:\s*(.*)\n[\s\S]*?---\n+(?:#[^\n]*\n+)?([\s\S]*)$/.exec(t);return m?{when:m[1].trim(),steps:m[2].trim()}:{when:"",steps:t.trim()}}
function ownSkillRow(r,max){var sk=r.sk,li=instrPart("li","sp-inst yours","rowgroup"),head=instrPart("div","sp-ihead","row"),pt=skillParts(sk.text);li.setAttribute("data-mark","yours");
var roles=r.roles,cell=rowCells(head,r);cell.appendChild(lit("span","sp-ititle",sk.name));cell.appendChild(el("span","imark yours",kitT("mark yours")));sharedNote(cell,roles);
head.appendChild(weightCell(r.tokens,max,roles[0]));
var ed=el("div","sp-ibody");ed.hidden=true;var eb=needs(button(kitT("edit"),function(){ed.hidden=!ed.hidden;eb.setAttribute("aria-expanded",ed.hidden?"false":"true")},"sp-edit"));
var editCell=instrPart("div","sp-iedit","cell");editCell.appendChild(eb);head.appendChild(editCell);li.appendChild(head);
var details=rowDetails(li);details.appendChild(el("p","sp-isum",pt.when));details.appendChild(files(sk.paths||[sk.path]));
var wi=input(pt.when),ta=area(pt.steps,8);ed.appendChild(row(kitT("own skill when"),wi));ed.appendChild(row(kitT("own skill steps"),ta));
var acts=el("div","sp-actions");acts.appendChild(needs(button(kitT("save"),function(){send({kind:"own-skill",name:sk.name,when:wi.value,steps:ta.value},function(ok){if(ok)draw()},li)},"primary")));
acts.appendChild(needs(button(kitT("delete own"),function(){send({kind:"own-skill",name:sk.name,"delete":true},function(ok){if(ok)draw()},li)},"danger")));ed.appendChild(acts);details.appendChild(ed);return li}
/* The add form of one page, under its heading. The button that opens it sits on the heading. One form is open
   at a time, and Cancel closes it. The form that is open stays open when the page is drawn again. */
function addForm(p,kind){var form=el("div","sp-addform"),open=PAGES._add===kind;form.id="sp-addform";form.hidden=!open;p.appendChild(form);if(!open)return;
var who=names((st.hosts||[]).map(function(x){return x.key})),acts=el("div","sp-actions"),first,go;
form.appendChild(el("p","sp-lede",kitT(kind==="skill"?"add skill help":"add instruction help",{names:who})));
function close(){PAGES._add=null;draw();var b=document.querySelector('.sp-page>h2 [data-add="'+kind+'"]');if(b)b.focus()}
if(kind==="skill"){var nm=input(""),wi=input(""),ta=area("",6);nm.placeholder="release-notes";nm.setAttribute("translate","no");first=nm;
form.appendChild(row(kitT("own skill name"),nm,kitT("own skill name help")));form.appendChild(row(kitT("own skill when"),wi,kitT("own skill when help")));form.appendChild(row(kitT("own skill steps"),ta));
go=function(){send({kind:"own-skill",name:nm.value.trim(),when:wi.value,steps:ta.value},function(ok){if(ok){PAGES._add=null;draw()}},form)}}
else{var tp=area("",4);first=tp;form.appendChild(row(kitT("own paragraph text"),tp));
go=function(){send({kind:"own-paragraph",text:tp.value},function(ok){if(ok){PAGES._add=null;draw()}},form)}}
acts.appendChild(button(kitT("cancel"),close));acts.appendChild(needs(button(kitT("add own"),go,"primary")));form.appendChild(acts);if(first)first.focus()}
/* A share of a total as a percent in the interface language; a share under one percent keeps one decimal. */
function pct(n,total){var v=total>0?n/total:0;try{return new Intl.NumberFormat(kitLang(),{style:"percent",maximumFractionDigits:v>0&&v<.01?1:0}).format(v)}catch(x){return Math.round(v*100)+"%"}}
/* The token bar above one page's table: one part per group, as long as the group's tokens and in its colour.
   Selecting a part shows that group's rows as the parts and in a list, and filters the table; selecting it again
   shows every group. The Role column's dropdown selects the same group. A text of two roles is in both and counts once. */
function weightBlock(p,rows,sel,page){var gs=kitInstrGroups(rows),total=kitInstrTotal(rows);
var g=el("section","sp-weight");g.appendChild(el("h3",null,kitT("weight heading")));p.appendChild(g);
function pick(kind){(PAGES._groups||(PAGES._groups={}))[page]=kind;draw()}
var mine=sel?kitInstrSort(kitInstrForGroup(rows,sel),"weight",kitLang()):[],selTotal=kitInstrTotal(mine);
var wrap=el("div","ibar-wrap"),bar=el("div","ibar"+(sel?" one":"")),tip=el("div","ibar-tip");tip.hidden=true;tip.setAttribute("aria-hidden","true");
bar.setAttribute("role","group");bar.setAttribute("aria-label",sel?kitT(mine.length===1?"group selected one":"group selected",{name:groupName(sel),n:kitNum(selTotal),count:kitNum(mine.length)}):kitT("weight aria",{n:kitNum(total)}));
(sel?mine.map(function(r){return{kind:sel,name:r.title,tokens:r.tokens}}):gs.map(function(x){return{kind:x.kind,name:groupName(x.kind),tokens:x.tokens}})).forEach(function(x){
if(!(x.tokens>0))return;var s=el("span","ibar-part sw-instr-"+x.kind);s.style.flexGrow=String(x.tokens);s.setAttribute("role","img");
s.setAttribute("aria-label",kitT("weight of",{name:x.name,n:kitNum(x.tokens),share:pct(x.tokens,sel?selTotal:total)}));
s.addEventListener("click",function(){pick(sel?null:x.kind)});bar.appendChild(s)});
bar.addEventListener("pointermove",function(ev){var s=ev.target.closest?ev.target.closest(".ibar-part"):null;if(!s){tip.hidden=true;return}
tip.textContent=s.getAttribute("aria-label");tip.hidden=false;var r=wrap.getBoundingClientRect(),x=ev.clientX-r.left,half=tip.offsetWidth/2;tip.style.left=Math.min(Math.max(x,half),r.width-half)+"px"});
bar.addEventListener("pointerleave",function(){tip.hidden=true});wrap.appendChild(bar);wrap.appendChild(tip);g.appendChild(wrap);
if(!sel)return;g.appendChild(el("p","sp-hint ileg-cap",kitT(mine.length===1?"group selected one":"group selected",{name:groupName(sel),n:kitNum(selTotal),count:kitNum(mine.length)})));
var ol=el("ol","ileg-items");mine.forEach(function(r){var li=el("li");li.appendChild(el("i","msq sw-instr-"+sel));var t=el("span","ileg-name",r.title);t.dir="auto";li.appendChild(t);
li.appendChild(el("span","ileg-num",kitT("about tokens",{n:kitNum(r.tokens)})));ol.appendChild(li)});g.appendChild(ol)}
function sortHeader(label,by,sort,page){var active=sort.by===by,cell=instrPart("span",null,"columnheader");cell.setAttribute("aria-sort",active?sort.dir:"none");
var b=button(kitT(label),function(){var dir=active?(sort.dir==="ascending"?"descending":"ascending"):kitInstrDirection(by);
(PAGES._sorts||(PAGES._sorts={}))[page]={by:by,dir:dir};draw();
var again=document.querySelector('.sp-icols button[data-sort="'+by+'"]');if(again)again.focus({preventScroll:true})});
b.setAttribute("data-sort",by);var arrow=el("span","sp-sort-arrow",active?(sort.dir==="ascending"?"↑":"↓"):"↕");arrow.setAttribute("aria-hidden","true");
b.appendChild(arrow);cell.appendChild(b);return cell}
function assistantsHeader(rows){var seen=[];rows.forEach(function(r){(r.hosts||[]).forEach(function(k){if(seen.indexOf(k)<0)seen.push(k)})});
var cell=instrPart("span",null,"columnheader",kitT("col assistants"));cell.title=seen.map(hostLabel).join(", ");return cell}
function assistantKey(rows){var seen=[];rows.forEach(function(r){(r.hosts||[]).forEach(function(k){if(seen.indexOf(k)<0)seen.push(k)})});if(!seen.length)return null;
var line=el("div","sp-akey");seen.forEach(function(k){var s=el("span","sp-akey-item"),d=el("i","dot sw-assistant-"+k);d.setAttribute("aria-hidden","true");s.appendChild(d);s.appendChild(document.createTextNode(" "+hostLabel(k)));line.appendChild(s)});return line}
function roleHeader(rows,sel,page){var cell=instrPart("span",null,"columnheader"),s=el("select","sp-rolepick");s.setAttribute("aria-label",kitT("col role"));
var all=el("option",null,kitT("all roles"));all.value="";s.appendChild(all);
kitInstrGroups(rows).forEach(function(g){var o=el("option",null,groupName(g.kind)+" "+kitT("about tokens",{n:kitNum(g.tokens)}));o.value=g.kind;o.title=kitT("group "+g.kind+" help");s.appendChild(o)});
s.value=sel||"";s.addEventListener("change",function(){(PAGES._groups||(PAGES._groups={}))[page]=s.value||null;draw();var again=document.querySelector(".sp-rolepick");if(again)again.focus({preventScroll:true})});
cell.appendChild(s);return cell}
function instTable(p,rows,sel,sort,opt){opt=opt||{};var page=opt.page||"instructions",max=rows.reduce(function(m,r){return Math.max(m,r.tokens||0)},0),
list=kitInstrSort(kitInstrForGroup(rows,sel),sort.by,kitLang(),sort.dir);
var t=instrPart("div","sp-itable","table"),hd=instrPart("div","sp-ithead","rowgroup"),cols=instrPart("div","sp-icols","row");
t.setAttribute("aria-label",kitT("cat "+page));
cols.appendChild(sortHeader(opt.nameKey||"col name","az",sort,page));
cols.appendChild(assistantsHeader(rows));cols.appendChild(roleHeader(rows,sel,page));
cols.appendChild(sortHeader("col origin","origin",sort,page));cols.appendChild(sortHeader("col priority","prio",sort,page));cols.appendChild(sortHeader("col weight","weight",sort,page));
cols.appendChild(instrPart("span","sp-icol-empty","columnheader"));
hd.appendChild(cols);var key=assistantKey(list.length?list:rows);if(key)hd.appendChild(key);t.appendChild(hd);p.appendChild(t);
if(!list.length){p.appendChild(el("p","empty",kitT(opt.emptyKey||"no instructions yet")));return}
var ul=instrPart("ul","sp-ilist","presentation");list.forEach(function(r){ul.appendChild(r.event?hookRow(r,max):r.e?instRow(r,max):ownSkillRow(r,max))});t.appendChild(ul)}
function listTable(p,rows,opt){opt=opt||{};var page=opt.page||"instructions",groups=PAGES._groups||(PAGES._groups={}),sel=groups[page];
if(sel&&!rows.some(function(r){return kitInstrIn(r,sel)})){sel=null;groups[page]=null}
var sort=(PAGES._sorts||(PAGES._sorts={}))[page]||{by:"weight",dir:kitInstrDirection("weight")};
var copies=opt.copies||rows.map(function(r){return r.e}).filter(Boolean);
noticeRows=kitNoticeRows((st.integrity||{}).items,copies,copyText,page);
rows.forEach(function(r){if(r.noticeIds&&r.noticeIds.length)noticeRows[r.id]=r.noticeIds});
weightBlock(p,rows,sel,page);instTable(p,rows,sel,sort,opt)}

/* Questions, problems and ideas go to the kit's GitHub Discussions, where posts are public and GitHub keeps them; the
   hub sends nothing itself. The category addresses are those of CONTRIBUTING.md. */
var FB_SITE="https://github.com/bakibektas/builder-kit/discussions";
var FB_CATS=[["Q&A","https://github.com/bakibektas/builder-kit/discussions/categories/q-a","fb cat qa"],
["Ideas","https://github.com/bakibektas/builder-kit/discussions/categories/ideas","fb cat ideas"],
["Show and tell","https://github.com/bakibektas/builder-kit/discussions/categories/show-and-tell","fb cat show"],
["General","https://github.com/bakibektas/builder-kit/discussions/categories/general","fb cat general"]];
/* The operating system and its version: the service reads it from the computer; without the service the browser's
   own name for it is the best guess, without a version. */
function osName(){if(st.os)return st.os;var u=navigator.userAgent||"";return/Windows/.test(u)?"Windows":/Mac OS X|Macintosh/.test(u)?"macOS":/Linux/.test(u)?"Linux":"unknown"}
/* A link that leaves the hub opens in a new tab, or in the browser when the hub has its own app window, and tells
   the site neither the page it came from nor a way back into it. */
function outLink(url,text,cls){var a=el("a",cls||null,text);a.href=url;a.target="_blank";a.rel="noopener noreferrer";return a}
function feedbackPage(p){sectionHead(p,kitT("cat feedback"),kitT("fb lede"));
p.appendChild(row(kitT("fb where"),outLink(FB_SITE,kitT("fb open"),"btn"),kitT("fb public")));
var ul=el("ul","fb-cats");FB_CATS.forEach(function(c){var li=el("li"),a=outLink(c[1],c[0]);a.setAttribute("translate","no");
li.appendChild(a);li.appendChild(document.createTextNode(": "+kitT(c[2])));ul.appendChild(li)});
p.appendChild(row(kitT("fb categories"),ul));
p.appendChild(row(kitT("fb privacy"),el("p","fb-privacy",kitT("fb privacy text"))));
/* Shown for the person to copy into a post; nothing is sent. */
p.appendChild(row(kitT("fb details"),lit("pre","fb-details","Builder Kit "+(st.version||kitT("unknown"))+"\n"+osName()),kitT("fb details help")))}

var SAVED_BY={install:"saved installer","update":"saved installer",upgrade:"saved installer",migrate:"saved installer","hub edit":"saved hub",
"assistant edit":"saved assistant",accepted:"saved accepted",restored:"saved restored","kit restored":"saved kit restored"};
function savedWho(it){var k=SAVED_BY[it.approved_source||""];return k?kitT(k,{when:it.approved_when?kitDay(it.approved_when,true):kitT("unknown")}):""}
var noticeOpen={};
var REPAIR={accept:"keep text now",approved:"back to saved",kit:"back to kit"};
function noticeRow(it){var li=el("li","krow"),head=el("div","krow-head"),body=el("div","krow-body");
var t=el("div","krow-what");t.appendChild(changeIcon(null));t.appendChild(el("span","krow-title",it.title||it.file.split(/[\\\/]/).pop()));
t.appendChild(el("span","krow-change",kitT("change "+it.change)));head.appendChild(t);
var meta=el("div","krow-meta");meta.appendChild(lit("code",null,tilde(it.file)));meta.appendChild(hostTag(it.host));
if(it.when)meta.appendChild(el("span",null,kitT("noticed when",{when:kitDay(it.when,true)})));head.appendChild(meta);
var tg=button(kitT("review change"),function(){var on=tg.getAttribute("aria-expanded")!=="true";noticeOpen[it.id]=on;tg.setAttribute("aria-expanded",on?"true":"false");body.hidden=!on;if(on&&!body.firstChild)fill()},"krow-toggle");
tg.setAttribute("aria-expanded","false");head.appendChild(tg);li.appendChild(head);body.hidden=true;li.appendChild(body);
/* The two texts the change compares with, named by whose they are; when they are the same text, one comparison. */
function fill(){var same=it.approved!=null&&it.kit!=null&&it.approved.replace(/\r\n/g,"\n")===it.kit.replace(/\r\n/g,"\n");
var sides=[];if(it.approved!=null)sides.push(["approved",kitT("your saved version"),savedWho(it)]);if(it.kit!=null&&!same)sides.push(["kit",kitT("kit original"),kitT("kit original help")]);
var names_=el("dl","krow-sides");sides.forEach(function(s){var d=el("div");d.appendChild(el("dt",null,s[1]));d.appendChild(el("dd",null,s[2]||""));names_.appendChild(d)});
if(same){var d=el("div");d.appendChild(el("dt",null,kitT("your saved version")));d.appendChild(el("dd",null,(savedWho(it)?savedWho(it)+". ":"")+kitT("saved is original")));names_.textContent="";names_.appendChild(d)}
body.appendChild(names_);var against=sides.length?sides[0][0]:"kit",at=el("div","krow-diff");
if(sides.length>1)body.appendChild(subTabs(sides.map(function(s){return[s[0],kitT("compare with side",{side:s[1]})]}),against,function(v){against=v;draw_()},kitT("compare with")));
function draw_(){at.textContent="";if(it.current==null){at.appendChild(el("p","sp-hint",kitT("text missing")));return}
var base=against==="approved"?it.approved:it.kit;if(base==null)return;at.appendChild(diffBox(diffLines(base,it.current),against==="approved"?kitT("your saved version"):kitT("kit original"),kitT("text now")))}
draw_();body.appendChild(at);var choices=el("div","krow-choices"),msg=el("p","sp-msg");msg.setAttribute("aria-live","polite");
[["accept",true,"primary"],["approved",it.approved!=null&&!same,null],["kit",it.kit!=null,null]].forEach(function(c){if(!c[1])return;var w=el("div","krow-choice");
var b=needs(button(kitT(c[0]==="kit"&&same?"back to kit same":REPAIR[c[0]]),function(){msg.textContent=kitT("saving");msg.className="sp-msg";
svc.change({kind:"repair",item:it.id,action:c[0]}).then(function(res){sync();msg.textContent=res.ok?kitT("saved"):svc.err(res.body);msg.className="sp-msg"+(res.ok?" ok":" err");if(res.ok){delete noticeOpen[it.id];setTimeout(draw,600)}})},c[2]));
w.appendChild(b);w.appendChild(el("p","sp-hint",kitT(REPAIR[c[0]]+" help")));choices.appendChild(w)});body.appendChild(choices);body.appendChild(msg)}
if(noticeOpen[it.id]){tg.setAttribute("aria-expanded","true");body.hidden=false;fill()}
return li}
function noticesBlock(p){var its=(st.integrity||{}).items||[];if(!its.length)return;
var sec=group(p,kitT(its.length===1?"integrity title one":"integrity title",{n:kitNum(its.length)}),kitT("integrity help"));sec.classList.add("knotices");
var ul=el("ul","krows");its.forEach(function(it){ul.appendChild(noticeRow(it))});sec.appendChild(ul)}

function actSentence(a){return kitT("act says "+a.action)}
/* local: the choice stays on the page until the owner acts (turning an assistant on) instead of being saved at once. */
function planRow(a,choices,ready,local){var li=el("li","krow plan-"+a.action+(a.conflict?" conflict":"")),head=el("div","krow-head");
var t=el("div","krow-what");t.appendChild(el("span","krow-title",actSentence(a)));head.appendChild(t);
var meta=el("div","krow-meta");meta.appendChild(lit("code",null,tilde(a.target)));if(a.host)meta.appendChild(hostTag(a.host));head.appendChild(meta);li.appendChild(head);
if(a.reason){var r=el("p","krow-reason",a.reason);r.dir="auto";li.appendChild(r)}
if(a.conflict){var g=el("fieldset","krow-pick");g.appendChild(el("legend",null,kitT("choose what happens")));
a.choices.forEach(function(c){var l=el("label","krow-opt"),rb=el("input");rb.type="radio";rb.name="pc-"+a.id;rb.value=c;rb.checked=choices[a.id]===c;needs(rb);
rb.addEventListener("change",function(){if(!rb.checked)return;choices[a.id]=c;ready();if(local)return;curRow=li;send({kind:"plan-choice",id:a.id,choice:c},null,li)});
var tx=el("span");tx.appendChild(el("b",null,kitT("choice "+c)));tx.appendChild(el("span","sp-hint",kitT("choice "+c+" means")));l.appendChild(rb);l.appendChild(tx);g.appendChild(l)});li.appendChild(g)}
if(a.diff)li.appendChild(expander(kitT("show difference"),function(){return diffBox(unifiedRows(a.diff),kitT("diff now"),kitT("diff after"))}));return li}
var lastRun=null;
function runInstaller(action,btn,after){if(!live)return;btn.disabled=true;lastRun={state:"",action:action,out:""};drawRun();
svc.change({kind:"setup",action:action}).then(function(r){sync();btn.disabled=false;var inst=(r.body&&(((r.body.info||{}).installer)||r.body.installer))||{};
lastRun={state:r.ok?"ok":"err",action:action,out:inst.output||(!r.ok?svc.err(r.body):""),check:inst.check||null};draw();if(after)after()})}
/* A check says what it checked, from the installer's own report: the files it counted and each one that differs.
   A report the hub cannot read (the installer refused, or another program answered) shows as it was written. */
function drawRun(){var box=document.getElementById("kit-run");if(!box)return;box.textContent="";box.hidden=!lastRun;if(!lastRun)return;var a=lastRun.action==="apply",c=lastRun.check;
box.className="krun "+lastRun.state;
if(!a&&lastRun.state&&c){box.appendChild(el("p","krun-head",c.differ?kitT("setup differs n",{n:kitNum(c.differ),m:kitNum(c.checked)}):kitT("setup checked n",{n:kitNum(c.checked)})));
if(c.problems.length){var ul=el("ul","krun-list");ul.setAttribute("translate","no");c.problems.forEach(function(x){ul.appendChild(el("li",null,x))});box.appendChild(ul)}return}
box.appendChild(el("p","krun-head",kitT(!lastRun.state?(a?"updating kit":"checking setup"):a?(lastRun.state==="ok"?"kit updated":"update refused"):"check refused")));
if(lastRun.out)box.appendChild(lit("pre","krun-out",lastRun.out))}
function planView(p,P,S_){var acts=P.actions||[],conf=acts.filter(function(a){return a.conflict}),rest=acts.filter(function(a){return!a.conflict});
var choices={},apply,need;conf.forEach(function(a){choices[a.id]=a.choice});
function ready(){var open=conf.filter(function(a){return!choices[a.id]}).length;if(apply)apply.disabled=!live||open>0;if(need){need.hidden=!open;need.textContent=kitT("apply needs choices n",{n:kitNum(open)})}}
if(P.project){var pp=el("p","sp-hint");pp.appendChild(document.createTextNode(kitT("plan project")+" "));pp.appendChild(lit("code",null,tilde(P.project)));p.appendChild(pp)}
if(conf.length){p.appendChild(el("h5","kplan-sub",kitT("plan conflicts",{n:kitNum(conf.length)})));p.appendChild(el("p","sp-hint",kitT("conflict help")));
var cl=el("ul","krows");conf.forEach(function(a){cl.appendChild(planRow(a,choices,ready))});p.appendChild(cl)}
p.appendChild(el("h5","kplan-sub",kitT("plan actions",{n:kitNum(rest.length)})));
if(!rest.length)p.appendChild(el("p","empty",kitT("no actions")));
var al=el("ul","krows");rest.forEach(function(a){al.appendChild(planRow(a,choices,ready))});p.appendChild(al);
var bar=el("div","sp-actions kplan-go");
function run(action,btn){runInstaller(action,btn,ready)}
apply=needs(button(kitT("update kit files"),function(){run("apply",apply)},"primary"));var verify=needs(button(kitT("check setup"),function(){run("verify",verify)}));
need=el("span","sp-hint");bar.appendChild(apply);bar.appendChild(verify);bar.appendChild(need);p.appendChild(bar);
p.appendChild(el("p","sp-hint",kitT("update kit help")));ready()}

/* The page shrinks a photo to this long side and about this many bytes before it is saved. An SVG under LOGO_SVG
   stays a drawing and is cleaned by the service. These match hub_theme.LOGO_LONG_SIDE, LOGO_AIM and MAX_SVG.
   The service still refuses a stored file above 512 KB, so a picture is shrunk before it is sent. */
var LOGO_SIDE=512,LOGO_AIM=48*1024,LOGO_SVG=200*1024;
function viewMode(){var m=S()["Appearance"]["Mode"];if(m==="light"||m==="dark")return m;
try{if(window.matchMedia&&matchMedia("(prefers-color-scheme: dark)").matches)return "dark"}catch(x){}return "light"}
function kbText(n){var k=(+n||0)/1024;return k<10?(Math.round(k*10)/10).toFixed(1):String(Math.round(k))}
function userTheme(){return (TH.themes[themeName()]||{}).source==="user"}
function changedCount(){var n=0;if(userTheme()){var e=st.theme_edits||{};["all","light","dark"].forEach(function(m){n+=Object.keys(e[m]||{}).length})}
else{var ov=S()["Token overrides"]||{};["all","light","dark"].forEach(function(m){n+=Object.keys(ov[m]||{}).length})}return n}
function countText(){var n=changedCount();if(!n)return kitT("theme changes none");if(n===1)return kitT("theme changes one");return kitT("theme changes n",{n:kitNum(n)})}
function takeTheme(body){var th=((body||{}).info||{}).theme;if(!th)return;if(th.renamed)delete TH.themes[th.renamed];if(th.removed)delete TH.themes[th.removed];
if(th.name)TH.themes[th.name]=Object.assign({},TH.themes[th.name]||{},th)}
function tokenNote(rowEl,text,cls){if(!rowEl)return;var lab=rowEl.querySelector(".sp-lab,label");if(!lab)return;var m=lab.querySelector(".sp-st");
if(!text){if(m)m.parentNode.removeChild(m);return}if(!m){m=el("span","sp-st");m.setAttribute("aria-live","polite");lab.appendChild(m)}m.textContent=text;m.className="sp-st"+(cls?" "+cls:"")}
/* WCAG contrast, the same ratio the theme check uses. least on the row is that pair's floor (4.5 for text, 3 for an edge). */
function colourRatio(a,b){function lin(c){return c<=0.04045?c/12.92:Math.pow((c+0.055)/1.055,2.4)}
function lum(v){var h=toHex(v);if(!h)return null;var r=parseInt(h.slice(1,3),16)/255,g=parseInt(h.slice(3,5),16)/255,bl=parseInt(h.slice(5,7),16)/255;return 0.2126*lin(r)+0.7152*lin(g)+0.0722*lin(bl)}
var x=lum(a),y=lum(b);if(x==null||y==null)return null;var L=Math.max(x,y),S=Math.min(x,y);return (L+0.05)/(S+0.05)}
function usedColour(token){var s=document.createElement("span");s.style.color="var("+token+")";s.style.position="absolute";s.style.left="-9999px";document.body.appendChild(s);
var c=getComputedStyle(s).color;s.parentNode.removeChild(s);return c}
function contrastWarn(t,rowEl){if(!rowEl)return;if(t[3]!=="colour"||!t[5]||!(+t[6])){rowEl.help("",null,1);return}
var ratio=colourRatio(usedColour(t[0]),usedColour(t[5]));
if(ratio!=null&&ratio<+t[6])rowEl.help(kitT("theme contrast",{ratio:(Math.round(ratio*10)/10).toFixed(1),need:String(t[6])}),"warn",1);else rowEl.help("",null,1)}
/* A part's value as a reader sees it: a colour code, a size in pixels, the first font of a list. The value as the
   theme writes it (a token name, calc(), the whole font list) is the row's second line. */
function plainVal(t,cur){if(t[3]==="colour")return toHex(cur)||cur;
if(t[3]==="font"){var first=String(cur).split(",")[0].replace(/^\s*["']?|["']?\s*$/g,"");return first||cur}
if(t[3]==="length"&&!/^-?[0-9.]+(px|rem|em|%)?$/.test(cur)){var pr=document.createElement("span");pr.style.cssText="position:absolute;visibility:hidden;display:block;width:var("+t[0]+")";
document.body.appendChild(pr);var w=getComputedStyle(pr).width;pr.parentNode.removeChild(pr);var n=parseFloat(w);if(!isNaN(n)&&/px$/.test(w))return(Math.round(n*10)/10)+" px"}
return cur}
function paintVal(btn,t){var cur=getComputedStyle(root).getPropertyValue(t[0]).trim(),shown=plainVal(t,cur);btn.textContent="";btn.title=cur;
if(t[3]==="colour"){var sw=el("i","sp-swatch");sw.style.background=toHex(cur)||"transparent";btn.appendChild(sw)}btn.appendChild(lit("span",null,shown));
if(btn._code)btn._code.textContent=shown===cur?t[0]:t[0]+": "+cur}
function closeToken(save){var ed=tokenEdit;if(!ed)return;tokenEdit=null;if(save&&ed.flush)ed.flush();else if(ed.drop)ed.drop();
if(ed.node&&ed.node.parentNode)ed.node.parentNode.removeChild(ed.node);if(ed.row)ed.row.help("",null,2)}
document.addEventListener("pointerdown",function(ev){if(!tokenEdit)return;var n=tokenEdit.node,a=tokenEdit.anchor;
if((n&&n.contains(ev.target))||(a&&a.contains(ev.target)))return;closeToken(true)},true);
document.addEventListener("keydown",function(ev){if(ev.key!=="Escape"||!tokenEdit)return;ev.preventDefault();ev.stopPropagation();closeToken(true)},true);
function commitToken(t,mode,value,rowEl,anchor){if(value!==""&&!tokenOk(value)){tokenNote(rowEl,kitT("token value rule"),"err");return}
if(!live){tokenNote(rowEl,kitT("copy cannot save short"),"err");return}
var change=userTheme()?{kind:"theme-token",theme:themeName(),mode:mode,token:t[0],value:value}:{kind:"token",mode:mode,token:t[0],value:value};
svc.change(change).then(function(r){sync();if(!r.ok){if(preview&&preview.token===t[0]&&preview.value===value){preview=null;applyLook()}tokenNote(rowEl,svc.err(r.body),"err");return}
takeTheme(r.body);if(preview&&preview.token===t[0]&&preview.value===value)preview=null;applyLook();tokenNote(rowEl,"");
if(countLab&&countLab.parentNode)countLab.textContent=countText();if(anchor&&anchor.parentNode){paintVal(anchor,t);contrastWarn(t,rowEl)}})}
function openToken(t,rowEl,anchor){if(tokenEdit&&tokenEdit.anchor===anchor){closeToken(true);return}closeToken(true);
var box=el("div","sp-tokedit"),mode=t[4]==="all"?"all":viewMode(),cur=getComputedStyle(root).getPropertyValue(t[0]).trim(),pending=null;
function later(v){preview={token:t[0],mode:mode,value:v};applyLook();paintVal(anchor,t);contrastWarn(t,rowEl);
if(pending)clearTimeout(pending.timer);pending={value:v,timer:setTimeout(function(){var saved=pending.value;pending=null;commitToken(t,mode,saved,rowEl,anchor)},450)}}
function flush(){if(!pending)return;clearTimeout(pending.timer);var v=pending.value;pending=null;commitToken(t,mode,v,rowEl,anchor)}
var ctl;if(t[3]==="colour")ctl=colourCtl(cur,function(v){var h=toHex(v);if(h)later(h)},t[0]);
else if(t[3]==="length"){var m=/^(-?[0-9.]+)\s*(px|rem|em|%)?$/.exec(String(cur||"").trim());
if(!m){ctl=input(cur);ctl.addEventListener("input",function(){later(ctl.value.trim())})}
else{ctl=el("div","sp-len");var num=input(m[1],"number"),unit=select([["px","px"],["rem","rem"],["em","em"],["%","%"]],m[2]||"px",function(){later(num.value+unit.value)});
num.step="0.5";num.setAttribute("aria-label",kitT("token value"));num.addEventListener("input",function(){later(num.value+unit.value)});ctl.appendChild(num);ctl.appendChild(unit)}}
else if(t[3]==="font"){var known=[["system-ui, sans-serif","System sans-serif"],["Georgia, serif","Georgia (serif)"],["\"Segoe UI\", -apple-system, sans-serif","Segoe UI"],["\"Courier New\", monospace","Courier New (monospace)"]],opts=[],seen=false,i;
for(i=0;i<known.length;i++){opts.push(known[i]);if(known[i][0]===cur)seen=true}if(!seen)opts.unshift([cur,kitT("font now")]);ctl=select(opts,cur,later)}
else{ctl=input(cur);ctl.addEventListener("input",function(){later(ctl.value.trim())})}
box.appendChild(ctl);rowEl.querySelector(".sp-ctl").insertBefore(box,anchor.nextSibling);
if(t[4]==="all")rowEl.help(kitT("theme token both"),null,2);
tokenEdit={node:box,anchor:anchor,row:rowEl,flush:flush,drop:function(){if(pending){clearTimeout(pending.timer);pending=null}}}}
function shortName(area,meaning){var m=String(meaning||"").replace(/\.\s*$/,"").trim(),a=String(area||"").trim();
if(a&&m.toLowerCase().indexOf(a.toLowerCase())===0){m=m.slice(a.length).replace(/^[\s:,\-]+/,"");if(m)m=m.charAt(0).toUpperCase()+m.slice(1)}return m||a}
function bucketOf(t){var name=t[0],area=t[1]||"";if(/^--kh-(chart|diagram|legend)/.test(name)||/^(Chart|Chart legend|Chart tooltip|Diagram)\b/.test(area))return "charts";
if(t[3]==="colour")return "colour";if(t[3]==="font"||/-(family|size|weight|leading|tracking|case)$/.test(name))return "type";return "spacing"}
function adjustBlock(p){var g=group(p,kitT("adjust theme"),kitT("adjust theme help"),true);g.addEventListener("toggle",function(){adjustOpen=!!g.open});if(adjustOpen)g.open=true;
g.appendChild(el("p","sp-hint",kitT("theme token mode",{mode:kitT(viewMode()).toLocaleLowerCase(KIT_UI.lang||undefined)})));
/* The parts carry the names theme makers write in tracker/THEMING.md, which are English. */
if(KIT_UI.lang&&KIT_UI.lang.slice(0,2)!=="en")g.appendChild(el("p","sp-hint",kitT("theme parts english")));
var q=input("","search");q.placeholder=kitT("token search");q.setAttribute("aria-label",kitT("token search"));q.addEventListener("input",filterTokens);
g.appendChild(row(kitT("token search"),needs(q)));
var resetAll=needs(button(kitT("theme reset all"),function(){var change=userTheme()?{kind:"theme-reset",name:themeName()}:{kind:"tokens-clear"};
send(change,function(ok,body){if(!ok)return;takeTheme(body);preview=null;adjustOpen=true;applyLook();draw()},g)},"quiet"));
var countRow=row(countText(),resetAll);countLab=countRow.querySelector(".sp-lab");g.appendChild(countRow);
var kinds={},order=["colour","type","spacing","charts"],english=!!(KIT_UI.lang&&KIT_UI.lang.slice(0,2)!=="en");
(st.tokens||[]).forEach(function(t){var b=bucketOf(t),area=t[1]||kitT("tgroup "+b);if(!kinds[b])kinds[b]={order:[],areas:{}};if(!kinds[b].areas[area]){kinds[b].areas[area]=[];kinds[b].order.push(area)}kinds[b].areas[area].push(t)});
var tree=[];
order.forEach(function(b){var pack=kinds[b];if(!pack)return;var kd=el("details","sp-kind");kd.open=true;var total=0;pack.order.forEach(function(a){total+=pack.areas[a].length});
kd.appendChild(el("summary",null,kitT("theme area count",{name:kitT("tgroup "+b),n:kitNum(total)})));var areas=[];
pack.order.forEach(function(a){var ad=el("details","sp-parea"),items=pack.areas[a];ad.appendChild(el("summary",null,kitT("theme area count",{name:a,n:kitNum(items.length)})));
if(english)ad.querySelector("summary").setAttribute("lang","en");
var rows=[];items.forEach(function(t){var btn=el("button","sp-tokval"),code=lit("code","sp-tcode",t[0]);btn.type="button";btn._code=code;paintVal(btn,t);
var rw=row(shortName(a,t[2]),btn,code);if(english){var lb=rw.querySelector(".sp-lab");if(lb)lb.setAttribute("lang","en")}var rb=needs(button(kitT("theme reset"),function(){if(tokenEdit&&tokenEdit.anchor===btn){if(tokenEdit.drop)tokenEdit.drop();closeToken(false)}
preview=null;commitToken(t,t[4]==="all"?"all":viewMode(),"",rw,btn)},"quiet"));var ctl=rw.querySelector(".sp-ctl"),help0=ctl.querySelector(".sp-help");ctl.insertBefore(rb,help0);
btn.addEventListener("click",function(){openToken(t,rw,btn)});var hay=(window.kitFold?kitFold(shortName(a,t[2])+" "+t[0]+" "+a+" "+(t[2]||"")):(shortName(a,t[2])+" "+t[0]+" "+a+" "+(t[2]||"")).toLowerCase());
rw._tok=t;rows.push({el:rw,hay:hay});ad.appendChild(rw)});ad.addEventListener("toggle",function(){if(!ad.open||ad._seen)return;ad._seen=1;rows.forEach(function(r){if(r.el._tok)contrastWarn(r.el._tok,r.el)})});kd.appendChild(ad);areas.push({el:ad,rows:rows})});g.appendChild(kd);tree.push({el:kd,areas:areas})});
function filterTokens(){var s=(window.kitFold?kitFold(q.value):q.value.toLowerCase()).trim(),words=s?s.split(/\s+/):[];
tree.forEach(function(k){var kn=0;k.areas.forEach(function(a){var n=0;a.rows.forEach(function(r){var ok=!words.length||words.every(function(w){return r.hay.indexOf(w)>=0});r.el.hidden=!ok;if(ok)n++});
a.el.hidden=!n;a.el.open=!!(words.length&&n);kn+=n});k.el.hidden=!kn;k.el.open=words.length?kn>0:true})}
/* Use summary so the group keeps its own introduction when expanded. */}
function kindOf(u8){if(!u8||!u8.length)return "";if(u8.length>=8&&u8[0]===137&&u8[1]===80&&u8[2]===78&&u8[3]===71)return "png";
if(u8.length>=3&&u8[0]===255&&u8[1]===216&&u8[2]===255)return "jpeg";
if(u8.length>=6){var g=String.fromCharCode(u8[0],u8[1],u8[2],u8[3],u8[4],u8[5]);if(g==="GIF87a"||g==="GIF89a")return "gif"}
if(u8.length>=12&&u8[0]===82&&u8[1]===73&&u8[2]===70&&u8[3]===70&&u8[8]===87&&u8[9]===69&&u8[10]===66&&u8[11]===80)return "webp";
if(u8.length>=12&&u8[4]===102&&u8[5]===116&&u8[6]===121&&u8[7]===112){var brand="";for(var i=8;i<Math.min(32,u8.length);i++)brand+=String.fromCharCode(u8[i]);if(brand.indexOf("avif")>=0||brand.indexOf("avis")>=0)return "avif"}
if(u8.length>=22&&u8[0]===0&&u8[1]===0&&u8[2]===1&&u8[3]===0){var count=u8[4]+(u8[5]<<8);if(count>=1&&count<=64)return "ico"}return ""}
function toB64(bytes){var s="",i,n=0x8000;for(i=0;i<bytes.length;i+=n)s+=String.fromCharCode.apply(null,bytes.subarray(i,i+n));return btoa(s)}
function svgB64(text){return btoa(unescape(encodeURIComponent(text)))}
function readBytes(f,fn){var rd=new FileReader();rd.onload=function(){fn(new Uint8Array(rd.result))};rd.readAsArrayBuffer(f)}
function shrinkCanvas(canvas,done){function png(c,guard){c.toBlob(function(blob){var long=Math.max(c.width,c.height);
if(blob&&(blob.size<=LOGO_AIM||long<=64||guard>6)){done(blob);return}var n=document.createElement("canvas");
n.width=Math.max(64,Math.round(c.width*0.7));n.height=Math.max(64,Math.round(c.height*0.7));if(n.width===c.width&&n.height===c.height){done(blob);return}
n.getContext("2d").drawImage(c,0,0,n.width,n.height);png(n,guard+1)},"image/png")}
function webp(c,q,guard){c.toBlob(function(blob){if(!blob){png(c,0);return}if(blob.size<=LOGO_AIM||guard>8){done(blob);return}
if(q>0.4){webp(c,Math.round((q-0.12)*100)/100,guard+1);return}var n=document.createElement("canvas");
n.width=Math.max(64,Math.round(c.width*0.7));n.height=Math.max(64,Math.round(c.height*0.7));if(n.width===c.width&&n.height===c.height){done(blob);return}
n.getContext("2d").drawImage(c,0,0,n.width,n.height);webp(n,0.82,guard+1)},"image/webp",q)}webp(canvas,0.82,0)}
function logoBlock(ap){var holder=el("div","sp-upload"),rowEl=row(kitT("logo"),holder,kitT("logo help")),choice=null,cropState=null,symHex=themeAccent(),saving=false;
function status(t){rowEl.help(t||"",null,2)}
function rest(){holder.textContent="";logoHold=null;choice=null;cropState=null;var line=el("div","sp-logo-line"),head=el("span","sp-logo-head"),big=el("span","sp-logo-big");
setLogo(head,logoMarkup());setLogo(big,logoMarkup());line.appendChild(head);line.appendChild(big);line.appendChild(needs(button(kitT("logo edit"),edit)));holder.appendChild(line);
var bytes=(st.brand||{}).bytes||0;rowEl.help(bytes?kitT("logo saved size",{kb:kbText(bytes)}):"",null,1);status("")}
function mimeOf(kind){return kind==="jpeg"?"jpeg":kind==="ico"?"x-icon":kind}
function holdFile(kind,b64,text,bytes){if(kind==="svg"&&text){logoHold=text;status(kitT("logo svg kept"))}else{logoHold='<img alt="" src="data:image/'+mimeOf(kind)+';base64,'+b64+'">';status(kitT("logo saved size",{kb:kbText(bytes||0)}))}applyBrand()}
function sendLogo(change){if(saving)return;saving=true;send(change,function(ok,body){saving=false;if(!ok)return;var lg=((body||{}).info||{}).logo||{};
TH.brand_logo=change.remove?"":(lg.markup||"");logoHold=null;applyLook();rest()},rowEl)}
function fail(){status(kitT("logo cannot read"))}
function usePrepared(kind,bytes,b64,text,keep){cropState=null;choice={type:"file",kind:kind,b64:b64,text:text};holdFile(kind,b64,text,bytes);if(stage&&!keep)showSymbols()}
function take(f){if(!f)return;var name=(f.name||"").toLowerCase(),svg=f.type==="image/svg+xml"||/\.svg$/.test(name);
if(svg&&f.size<=LOGO_SVG){var rd=new FileReader();rd.onload=function(){var text=String(rd.result||"");if(text.slice(0,500).toLowerCase().indexOf("<svg")<0){fail();return}usePrepared("svg",text.length,svgB64(text),text)};rd.readAsText(f);return}
var url=URL.createObjectURL(f),im=new Image();
im.onload=function(){URL.revokeObjectURL(url);var long=Math.max(im.naturalWidth||0,im.naturalHeight||0);if(!long){fail();return}
if(long>LOGO_SIDE||f.size>80*1024||svg)showCrop(im);else readBytes(f,function(bytes){var k=kindOf(bytes);if(!k){showCrop(im);return}usePrepared(k,bytes.length,toB64(bytes),"")})};
im.onerror=function(){URL.revokeObjectURL(url);if(f.size>512*1024){fail();return}readBytes(f,function(bytes){var k=kindOf(bytes);if(!k){fail();return}usePrepared(k,bytes.length,toB64(bytes),"")})};
im.src=url}
function showCrop(im){choice=null;cropState={im:im,shape:"square",panX:0,panY:0,zoom:1};stage.textContent="";
var canvas=el("canvas","sp-crop");canvas.width=640;canvas.height=400;canvas.tabIndex=0;canvas.setAttribute("aria-label",kitT("logo crop title"));
function size(){var sw=im.naturalWidth,sh=im.naturalHeight,z=cropState.zoom||1;if(cropState.shape==="square"){var s=Math.min(sw,sh)/z;return {w:s,h:s}}return {w:sw/z,h:sh/z}}
function origin(){var sw=im.naturalWidth,sh=im.naturalHeight,c=size(),maxX=(sw-c.w)/2,maxY=(sh-c.h)/2;
cropState.panX=Math.max(-maxX,Math.min(maxX,cropState.panX));cropState.panY=Math.max(-maxY,Math.min(maxY,cropState.panY));
return {x:sw/2+cropState.panX-c.w/2,y:sh/2+cropState.panY-c.h/2,w:c.w,h:c.h}}
function drawCrop(){var o=origin(),ctx=canvas.getContext("2d"),sc=Math.min(canvas.width/o.w,canvas.height/o.h),dw=o.w*sc,dh=o.h*sc,dx=(canvas.width-dw)/2,dy=(canvas.height-dh)/2;
ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(im,o.x,o.y,o.w,o.h,dx,dy,dw,dh)}
var shape=seg([["square",kitT("logo crop square")],["free",kitT("logo crop free")]],"square",function(v){cropState.shape=v;cropState.zoom=1;if(zoom)zoom.value="1";cropState.panX=0;cropState.panY=0;drawCrop()},kitT("logo crop title"));
var zoom=input("1","range");zoom.min="1";zoom.max="4";zoom.step="0.05";zoom.setAttribute("aria-label",kitT("logo crop zoom"));
zoom.addEventListener("input",function(){cropState.zoom=+zoom.value||1;drawCrop()});
canvas.addEventListener("keydown",function(ev){var k=ev.key,step=16;if(k==="ArrowLeft")cropState.panX-=step;else if(k==="ArrowRight")cropState.panX+=step;else if(k==="ArrowUp")cropState.panY-=step;else if(k==="ArrowDown")cropState.panY+=step;
else if(k==="+"||k==="="||k==="Add"){cropState.zoom=Math.min(4,cropState.zoom+0.1);zoom.value=String(cropState.zoom)}else if(k==="-"||k==="Subtract"){cropState.zoom=Math.max(1,cropState.zoom-0.1);zoom.value=String(cropState.zoom)}else return;
ev.preventDefault();drawCrop()});
var drag=null;canvas.addEventListener("pointerdown",function(ev){try{canvas.setPointerCapture(ev.pointerId)}catch(x){}drag={x:ev.clientX,y:ev.clientY};canvas.focus()});
canvas.addEventListener("pointermove",function(ev){if(!drag)return;var o=origin(),sc=Math.min(canvas.width/o.w,canvas.height/o.h)||1;cropState.panX-=(ev.clientX-drag.x)/sc;cropState.panY-=(ev.clientY-drag.y)/sc;drag={x:ev.clientX,y:ev.clientY};drawCrop()});
canvas.addEventListener("pointerup",function(){drag=null});canvas.addEventListener("pointercancel",function(){drag=null});
stage.appendChild(row(kitT("logo crop title"),shape,kitT("logo crop hint")));stage.appendChild(row(kitT("logo crop zoom"),zoom));stage.appendChild(canvas);drawCrop();canvas.focus();status("")}
var stage;
function showSymbols(){cropState=null;stage.textContent="";stage.appendChild(el("p","sp-hint",kitT("logo symbols")));
var find=input("","search");find.placeholder=kitT("logo find symbol");find.setAttribute("aria-label",kitT("logo find symbol"));stage.appendChild(row(kitT("logo find symbol"),find));
var grid=el("div","sp-symbols"),empty=el("p","sp-hint",kitT("logo no symbols")),buttons=[];grid.style.color=symHex;empty.hidden=true;
(st.symbols||[]).forEach(function(sym){var b=el("button","sp-sym");b.type="button";b.setAttribute("aria-label",sym.name||sym.id);setLogo(b,sym.svg);
b._hay=(window.kitFold?kitFold((sym.name||"")+" "+(sym.id||"")):((sym.name||"")+" "+(sym.id||"")).toLowerCase());
b.addEventListener("click",function(){buttons.forEach(function(x){x.setAttribute("aria-pressed",x===b?"true":"false")});
var coloured=String(sym.svg||"").replace(/currentColor/g,symHex);choice={type:"symbol",svg:sym.svg,colour:symHex};cropState=null;logoHold=coloured;applyBrand();status(kitT("logo svg kept"))});
grid.appendChild(b);buttons.push(b)});grid.appendChild(empty);stage.appendChild(grid);
find.addEventListener("input",function(){var s=(window.kitFold?kitFold(find.value):find.value.toLowerCase()).trim(),words=s?s.split(/\s+/):[],n=0;
buttons.forEach(function(b){var ok=!words.length||words.every(function(w){return b._hay.indexOf(w)>=0});b.hidden=!ok;if(ok)n++});empty.hidden=n>0});
var colour=colourCtl(symHex,function(v){var h=toHex(v);if(!h)return;symHex=h;grid.style.color=h;if(choice&&choice.type==="symbol"){choice.colour=h;var coloured=String(choice.svg||"").replace(/currentColor/g,h);choice.svgColoured=coloured;logoHold=coloured;applyBrand()}},kitT("logo symbol colour"));
var cw=el("div","sp-inline");cw.appendChild(colour);cw.appendChild(button(kitT("logo use accent"),function(){symHex=themeAccent();colour.set(symHex);grid.style.color=symHex;if(choice&&choice.type==="symbol"){var coloured=String(choice.svg||"").replace(/currentColor/g,symHex);logoHold=coloured;applyBrand()}},"quiet"));
stage.appendChild(row(kitT("logo symbol colour"),cw));
stage.appendChild(needs(button(kitT("logo use kit"),function(){choice={type:"kit"};cropState=null;logoHold="theme";applyBrand();status("")})))}
function edit(){if(!live)return;holder.textContent="";var top=el("div","sp-inline"),pick=needs(button(kitT("logo upload"),function(){fi.click()}));
var fi=el("input");fi.type="file";fi.accept="image/svg+xml,image/png,image/jpeg,image/webp,image/gif,image/avif,image/x-icon,.svg,.png,.jpg,.jpeg,.webp,.gif,.avif,.ico";
fi.addEventListener("change",function(){take(fi.files&&fi.files[0]);fi.value=""});needs(fi);top.appendChild(pick);top.appendChild(fi);holder.appendChild(top);
stage=el("div","sp-stage");holder.appendChild(stage);showSymbols();
var acts=el("div","sp-actions");acts.appendChild(button(kitT("cancel"),function(){logoHold=null;applyLook();rest()}));
acts.appendChild(needs(button(kitT("save"),function(){if(cropState){var im=cropState.im,shape=cropState.shape,panX=cropState.panX,panY=cropState.panY,zoom=cropState.zoom||1;
var sw=im.naturalWidth,sh=im.naturalHeight,bw,bh;if(shape==="square"){var s=Math.min(sw,sh)/zoom;bw=s;bh=s}else{bw=sw/zoom;bh=sh/zoom}
var maxX=(sw-bw)/2,maxY=(sh-bh)/2;panX=Math.max(-maxX,Math.min(maxX,panX));panY=Math.max(-maxY,Math.min(maxY,panY));
var x=sw/2+panX-bw/2,y=sh/2+panY-bh/2,long=Math.max(bw,bh),sc=long>LOGO_SIDE?LOGO_SIDE/long:1,c=document.createElement("canvas");
c.width=Math.max(1,Math.round(bw*sc));c.height=Math.max(1,Math.round(bh*sc));c.getContext("2d").drawImage(im,x,y,bw,bh,0,0,c.width,c.height);
shrinkCanvas(c,function(blob){if(!blob){fail();return}readBytes(blob,function(bytes){var k=kindOf(bytes)||(blob.type.indexOf("png")>=0?"png":"webp");usePrepared(k,bytes.length,toB64(bytes),"",true);sendLogo({kind:"logo",data:toB64(bytes)})})});return}
if(!choice)return;if(choice.type==="kit"){sendLogo({kind:"logo",remove:true});return}
if(choice.type==="symbol"){var coloured=String(choice.svg||"").replace(/currentColor/g,symHex);sendLogo({kind:"logo",data:svgB64(coloured)});return}
if(choice.type==="file")sendLogo({kind:"logo",data:choice.b64})},"primary")));holder.appendChild(acts)}
rest();return rowEl}


var ROLE_KEYS=["Orchestrator","Helper","Reviewer","Decision audit"];
/* The model a role uses: the assistant's own setting, its own choice, or a family. A value from the file that is none
   of these stays the selected choice until the user picks another. What the choice means is said in the help line of
   the row the picker is put in (attach); recommend(plan) marks the families recommended for the role on that plan. */
function modelPick(host,role,cur,plan,fn){var M=(st.models||{})[host]||{families:[]},s=el("select"),c=kitModelChoice(cur||(role==="Orchestrator"?"host default":"auto"),M),r=null,fams=[];s.id=nid();
function opt(v,label){var o=el("option",null,label);o.value=v;s.appendChild(o);return o}
opt("host default",kitT("model own setting"));opt("auto",kitT("model assistant chooses"));
M.families.forEach(function(f){fams.push([f,opt(f.id+" latest",f.name)])});
if(c.type==="file"){var fo=opt(c.name,kitT("from your file",{name:c.name}));fo.setAttribute("translate","no")}
s.value=c.type==="host"?"host default":c.type==="auto"?"auto":c.type==="family"?c.id+" latest":c.name;
function explain(){if(!r)return;var ch=kitModelChoice(s.value,M);
r.help(ch.type==="host"?kitT("model host help"):ch.type==="auto"?kitT(role==="Reviewer"?"model auto help reviewer":role==="Decision audit"?"model auto help audit":"model auto help"):ch.type==="family"?kitT("model family help",{name:ch.name}):kitT("model from file help"))}
s.addEventListener("change",function(){explain();fn(s.value)});
s.recommend=function(pl){var rec=kitRecommended(M,role,pl);fams.forEach(function(x){x[1].textContent=rec.indexOf(x[0].id)>=0?kitT("model recommended",{name:x[0].name}):x[0].name})};
s.recommend(plan);s.attach=function(rw){r=rw;explain();return rw};return s}
/* The subscription plan: Not set, the maker's plans, or a value from the file that the list does not hold. */
function planPick(host,cur,fn){var M=(st.models||{})[host]||{plans:[]},c=kitPlanChoice(cur,M),
vals=[["",kitT("not set")]].concat((M.plans||[]).map(function(p){return[p.name,kitPlanLabel(p.label||p.name,kitT)]}));
if(c.type==="file")vals.push([c.name,kitT("from your file",{name:c.name})]);
return select(vals,c.type==="none"?"":c.name,fn)}
var asHost=null,asPanel=null;

/* Older state has only the enabled assistants, so use that list if the full catalogue is missing. */
function asRows(){var rs=st.assistants||[];rs=rs.length?rs:(st.hosts||[]).map(function(h){return{key:h.key,label:h.label,state:"on",first_time:false,detect:null}});
return rs.map(function(r){return r.key==="antigravity"?Object.assign({},r,{label:hostLabel(r.key)}):r})}
function asOf(k){return asRows().filter(function(r){return r.key===k})[0]||null}
function asShow(k,mode,more){asPanel=Object.assign({host:k,mode:mode},more||{});draw()}
function asInfo(res){return((res.body||{}).info||{}).assistant||{}}
function turnOn(r,detect){if(!live)return;if(!(detect||r.first_time)){enable(r);return}
asShow(r.key,"busy",{text:kitT("checking install",{name:r.label})});
svc.change({kind:"assistant-detect",host:r.key}).then(function(res){sync();var d=asInfo(res);
if(!res.ok)asShow(r.key,"error",{text:svc.err(res.body)});else if(d.installed)enable(r);else asShow(r.key,"missing",{detect:d})})}
/* picked: the owner's choices for the files the installer asked about; without them a plan with a choice comes back
   as rows to choose from, and nothing is changed until the owner turns the kit on with them. */
function enable(r,picked){asShow(r.key,"busy",{text:kitT("turning on",{name:r.label})});
svc.change({kind:"assistant-on",host:r.key,choices:picked||null}).then(function(res){sync();var R=asInfo(res);
if(res.ok&&(R.asks||[]).length)asShow(r.key,"choose",{asks:R.asks,picked:{}});
else if(res.ok)asShow(r.key,"done",{on:true,result:R});
else if(res.status===409)asShow(r.key,"missing",{detect:(asOf(r.key)||r).detect||{},err:svc.err(res.body)});
else asShow(r.key,"error",{text:svc.err(res.body)})})}
function turnOff(r){asShow(r.key,"busy",{text:kitT("turning off",{name:r.label})});
svc.change({kind:"assistant-off",host:r.key,confirm:true}).then(function(res){sync();asShow(r.key,res.ok?"done":"error",res.ok?{on:false,result:asInfo(res)}:{text:svc.err(res.body)})})}
function listOf(title,items){var d=el("div","sp-aslist");d.appendChild(el("p",null,title));var ul=el("ul");items.forEach(function(t){ul.appendChild(el("li",null,t))});d.appendChild(ul);return d}
function asPanelFill(box,r,P){box.textContent="";box.className="sp-aspanel "+P.mode;
if(P.mode==="busy"){box.appendChild(el("p","sp-hint",P.text));return}
if(P.mode==="error"){box.appendChild(el("p","sp-msg err",P.text));return}
if(P.mode==="done"){var R=P.result||{},w=(P.on?R.written:R.removed)||[];box.appendChild(el("p","sp-msg ok",kitT(P.on?"turned on":"turned off",{name:r.label})));
if(w.length){box.appendChild(el("p","sp-hint",kitT(P.on?"files written":"files removed",{n:kitNum(w.length)})));box.appendChild(files(w.slice(0,12)));if(w.length>12)box.appendChild(el("p","sp-hint",kitT("and more",{n:kitNum(w.length-12)})))}
if(R.backup){var bk=el("p","sp-hint",kitT("backup kept")+" ");bk.appendChild(lit("code",null,tilde(R.backup)));box.appendChild(bk)}return}
if(P.mode==="choose"){box.appendChild(el("p","sp-astitle",kitT("on needs choices",{name:r.label})));box.appendChild(el("p","sp-hint",kitT("on choices help")));
var cu=el("ul","krows");P.asks.forEach(function(a){if(!P.picked[a.id])P.picked[a.id]=a.recommend||a.choices[0];cu.appendChild(planRow(a,P.picked,function(){},true))});box.appendChild(cu);
var cb=el("div","sp-actions sp-asacts");cb.appendChild(button(kitT("cancel"),function(){asPanel=null;draw()}));
cb.appendChild(needs(button(kitT("turn on"),function(){enable(r,kitOnChoices(P.asks,P.picked))},"primary")));box.appendChild(cb);return}
if(P.mode==="confirm"){box.appendChild(el("p","sp-astitle",kitT("confirm off title",{name:r.label})));
box.appendChild(listOf(kitT("off removes"),[kitT("off removes kit",{name:r.label})]));
box.appendChild(listOf(kitT("off keeps"),[kitT("off keeps yours"),kitT("off keeps backup")]));
var bar=el("div","sp-actions sp-asacts");bar.appendChild(button(kitT("cancel"),function(){asPanel=null;draw()}));bar.appendChild(needs(button(kitT("turn off"),function(){turnOff(r)},"danger")));box.appendChild(bar);return}
if(P.mode==="missing"){var D=P.detect||{},dl=D.download||{};box.appendChild(el("p","sp-astitle",kitT("not found",{name:r.label})));
if(P.err)box.appendChild(el("p","sp-msg err",P.err));
var pick=el("div","sp-aspick");[["where","show where installed"],["how","how to install"]].forEach(function(c){var b=button(kitT(c[1]),function(){P.choice=P.choice===c[0]?null:c[0];asPanelFill(box,r,P)});
b.setAttribute("aria-expanded",P.choice===c[0]?"true":"false");pick.appendChild(b)});box.appendChild(pick);
if(P.choice==="where"){var f=input(P.path||"");f.placeholder=kitT("where placeholder");f.setAttribute("translate","no");f.setAttribute("aria-label",kitT("show where installed"));
f.addEventListener("input",function(){P.path=f.value});var w2=el("div","sp-aswhere");w2.appendChild(f);w2.appendChild(el("p","sp-hint",kitT("where help",{name:r.label})));
if(P.refused)w2.appendChild(el("p","sp-msg err",P.refused));
var use=needs(button(kitT("use this place"),function(){if(!f.value.trim())return;use.disabled=true;
svc.change({kind:"assistant-location",host:r.key,path:f.value.trim()}).then(function(res){sync();use.disabled=false;if(res.ok){enable(asOf(r.key)||r);return}P.refused=svc.err(res.body);asPanelFill(box,r,P)})},"primary"));
var b2=el("div","sp-actions");b2.appendChild(use);w2.appendChild(b2);box.appendChild(w2)}
if(P.choice==="how"){var h=el("div","sp-ashow");if(!dl.page&&!dl.command)h.appendChild(el("p",null,kitT("install facts missing",{name:r.label})));
if(dl.page){var lp=el("p",null,kitT("install page",{name:r.label})+" "),a=el("a",null,dl.page);a.href=dl.page;a.target="_blank";a.rel="noopener noreferrer";a.setAttribute("translate","no");lp.appendChild(a);h.appendChild(lp)}
if(dl.command){h.appendChild(el("p",null,kitT("install command")));var cmd=el("div","sp-ascmd"),cp=button(kitT("copy"),function(){var done=function(){cp.textContent=kitT("copied")};
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(dl.command).then(done,function(){});else{var t=document.createElement("textarea");t.value=dl.command;document.body.appendChild(t);t.select();try{document.execCommand("copy");done()}catch(x){}t.remove()}});
cmd.appendChild(lit("code",null,dl.command));cmd.appendChild(cp);h.appendChild(cmd)}
h.appendChild(el("p","sp-hint",kitT("install then",{name:r.label})));var b3=el("div","sp-actions");b3.appendChild(needs(button(kitT("check again"),function(){turnOn(asOf(r.key)||r,true)})));h.appendChild(b3);box.appendChild(h)}}}
function switchRow(p,r){var on=r.state==="on",sw=needs(toggle(on,function(want,c){c.checked=on;if(want)turnOn(r);else asShow(r.key,"confirm")}));
p.appendChild(row(kitT("kit for",{name:r.label}),sw,kitT(on?"kit for on help":r.state==="off"?"kit for off help":"kit for never help",{name:r.label})));
var box=el("div","sp-aspanel");box.setAttribute("aria-live","polite");p.appendChild(box);if(asPanel&&asPanel.host===r.key)asPanelFill(box,r,asPanel)}

/* A whole number from 3 to 50. Anything else is refused here, and the service refuses it again, so nothing is saved. */
function countField(current,kind){var i=needs(input(current==null?10:current,"number"));i.min="3";i.max="50";i.step="1";
i.addEventListener("change",function(){var v=String(i.value).trim();
if(!/^(?:[3-9]|[1-4][0-9]|50)$/.test(v)){i.setCustomValidity(kitT("count whole"));if(i.reportValidity)i.reportValidity();rowSay(i.closest(".sp-row"),kitT("count whole"),"err");return}
i.setCustomValidity("");send({kind:kind,value:parseInt(v,10)},null,i.closest(".sp-row"))});return i}
/* Name, role and tone, at the top of Instructions: only the orchestrator reads them. The ? names the files. */
function youGroup(p){var hs=st.hosts||[],g=el("section","sp-group");g.id="sp-you";
var h=el("h3","sp-sub",kitT("cat personal"));
if(hs.length){var y0=hs[0].you,differ=hs.some(function(x){return JSON.stringify(x.you)!==JSON.stringify(y0)}),body=el("div");
body.appendChild(files(hostFiles()));var note=el("p");note.textContent=kitT("you saved help");body.appendChild(note);
if(differ){var w=el("p");w.textContent=kitT("files differ",{file:tilde(hs[0].file)});body.appendChild(w)}
h.appendChild(infoButton(kitT("where saved"),body))}
g.appendChild(h);g.appendChild(el("p","sp-lede",kitT("you lede")));p.appendChild(g);
if(!hs.length)return g;var y=hs[0].you;
[["name","you name",["you name help"]],["role","you role",["you role help"]],["tone","you tone",["you tone help","language elsewhere"]]].forEach(function(x){var blank=kitBlankAnswer(y[x[0]]),i=needs(input(blank?"":y[x[0]]));
if(blank)i.placeholder=kitT(x[2][0]);
i.addEventListener("change",function(){var k=x[0];if(i.value===y[k]||(!i.value.trim()&&kitBlankAnswer(y[k])))return;y[k]=i.value;send({kind:"you",field:k,value:i.value})});g.appendChild(row(kitT(x[1]),i,x[2].map(function(k){return kitT(k)})))});return g}
var HOOK_TITLE={SessionStart:"hook session start",UserPromptSubmit:"hook prompt",SubagentStart:"hook helper start",PreToolUse:"hook before tool",PreInvocation:"hook before run",PostToolUse:"hook after tool",SubagentStop:"hook helper stop",Stop:"hook stop"};
function hookEvents(text){var data;try{data=JSON.parse(text||"{}")}catch(x){return{}}
if(!data||typeof data!=="object"||Array.isArray(data))return{};
if(data.hooks&&typeof data.hooks==="object"&&!Array.isArray(data.hooks))return data.hooks;
if(data["builder-kit"]&&typeof data["builder-kit"]==="object"&&!Array.isArray(data["builder-kit"]))return data["builder-kit"];
return data}
function stableJson(v){if(Array.isArray(v))return v.map(stableJson);if(v&&typeof v==="object"){var o={};Object.keys(v).sort().forEach(function(k){o[k]=stableJson(v[k])});return o}return v}
function sameEntry(a,b){return JSON.stringify(stableJson(a))===JSON.stringify(stableJson(b))}
function hookCommand(entry){if(!entry||typeof entry!=="object")return"";var cmds=[];if(typeof entry.command==="string")cmds.push(entry.command);
(entry.hooks||[]).forEach(function(h){if(h&&typeof h.command==="string")cmds.push(h.command)});return cmds.join("\n")}
function skillTokens(name){var list=st.copies||[],i;for(i=0;i<list.length;i++)if(String(list[i].id).indexOf("kit:skill:"+name)===0)return list[i].tokens||0;return 0}
function hookCopies(){return(st.copies||[]).filter(function(e){return e.kind==="hooks"||kitRowPage(e.id)==="hooks"})}
function hookEntry(e,host,c,ev,index,kit,now,off,changed,order,notes){return{id:"hook:"+host+":"+ev+":"+index,event:ev,roles:["global"],start:true,
title:kitT(HOOK_TITLE[ev]||"hook stop"),tokens:kitHookTokens(ev,skillTokens),mark:(off||changed)?"edited":"kit",order:order,hosts:[host],host:host,
file:c.file,copy:c,kit:kit,now:now,off:!!off,kindex:index,command:hookCommand(now||kit),noticeIds:notes||[]}}
function hookEntryRows(){var rows=[],order=0,copies=hookCopies(),notes=kitNoticeRows((st.integrity||{}).items,copies,copyText,"hooks");
copies.forEach(function(e){(st.hosts||[]).forEach(function(h){var c=e.copies[h.key];if(!c)return;var cur=hookEvents(copyText(c)),origText=copyOrig(c),orig=origText?hookEvents(origText):cur,events={};
Object.keys(orig).concat(Object.keys(cur)).forEach(function(ev){events[ev]=1});
Object.keys(events).forEach(function(ev){var olist=Array.isArray(orig[ev])?orig[ev]:[],clist=Array.isArray(cur[ev])?cur[ev]:[],used={};
olist.forEach(function(kit,i){var found=-1;clist.forEach(function(now,j){if(found<0&&!used[j]&&sameEntry(kit,now))found=j});var off=found<0,now=off?null:clist[found];if(!off)used[found]=1;
rows.push(hookEntry(e,h.key,c,ev,i,kit,now,off,!off&&!sameEntry(kit,now),order++,notes[e.id]||[]))});
clist.forEach(function(now,j){if(!used[j])rows.push(hookEntry(e,h.key,c,ev,"x"+j,null,now,false,true,order++,notes[e.id]||[]))})})})});return rows}
function hookRow(r,max){var li=instrPart("li","sp-inst"+(r.mark==="edited"?" changed":""),"rowgroup"),head=instrPart("div","sp-ihead","row");li.setAttribute("data-mark",r.mark);
var cell=rowCells(head,r);cell.appendChild(el("span","sp-ititle",r.title));
if(r.mark==="edited")cell.appendChild(el("span","imark edited",kitT("mark customized")));
var nl=noticeLink(r.id);if(nl)cell.appendChild(nl);head.appendChild(weightCell(r.tokens,max,"global"));
var ed=el("div","sp-ibody");ed.hidden=!instOpen[r.id];
function setOpen(on){instOpen[r.id]=on;li.classList.toggle("sp-open",on);eb.setAttribute("aria-expanded",on?"true":"false");clearTimeout(ed.kt);
if(on){ed.classList.remove("closing");ed.hidden=false}else if(!ed.hidden){ed.classList.add("closing");ed.kt=setTimeout(function(){ed.hidden=true;ed.classList.remove("closing")},200)}}
var eb=button(kitT("edit"),function(){setOpen(ed.hidden||ed.classList.contains("closing"))},"sp-edit");
eb.setAttribute("aria-expanded",ed.hidden?"false":"true");if(!ed.hidden)li.classList.add("sp-open");
var editCell=instrPart("div","sp-iedit","cell");editCell.appendChild(eb);head.appendChild(editCell);li.appendChild(head);
var details=rowDetails(li);if(r.off)details.appendChild(el("p","sp-hint",kitT("hook off now")));
var ask=el("div","sp-confirm");ask.hidden=true;
function confirmIn(box,text,yes,fn){box.setAttribute("data-kit-ask","");box.textContent="";box.appendChild(el("span",null,text+" "));box.appendChild(button(yes,function(){box.hidden=true;fn()},"primary"));
box.appendChild(document.createTextNode(" "));box.appendChild(button(kitT("cancel"),function(){box.hidden=true}));box.hidden=false}
function current(){return hookEvents(copyText(r.copy))}
function write(next){send({kind:"kit",file:r.file,key:"",text:JSON.stringify(next),only:true,confirm:true},function(ok){if(ok)draw()},li)}
function withoutThis(events){var list=(events[r.event]||[]).slice(),idx=-1;list.forEach(function(item,i){if(idx<0&&r.now&&sameEntry(item,r.now))idx=i});
if(idx>=0)list.splice(idx,1);if(list.length)events[r.event]=list;else delete events[r.event];return events}
function withKit(events){if(!r.kit)return events;var list=(events[r.event]||[]).slice(),idx=-1;list.forEach(function(item,i){if(idx<0&&r.now&&sameEntry(item,r.now))idx=i});
if(idx>=0)list[idx]=r.kit;else list.splice(Math.min(typeof r.kindex==="number"?r.kindex:list.length,list.length),0,r.kit);events[r.event]=list;return events}
var acts=el("div","sp-actions");
if(!r.off&&r.now)acts.appendChild(needs(button(kitT("turn off"),function(){confirmIn(ask,kitT("hook off confirm"),kitT("turn off"),function(){write(withoutThis(current()))})},"danger")));
if(r.off||r.mark==="edited")acts.appendChild(needs(button(kitT("restore copy"),function(){confirmIn(ask,kitT("restore copy confirm",{names:hostLabel(r.host)}),kitT("restore yes"),function(){write(withKit(current()))})})));
if(r.command)ed.appendChild(lit("pre","sp-hookcmd",r.command));
ed.appendChild(ask);ed.appendChild(acts);details.appendChild(ed);return li}
function activeHosts(e){return copyHosts(e).filter(function(k){return e.copies[k].status!=="removed"})}
function textRows(){var hs=st.hosts||[],all=st.copies||[],own={},ownList=[];
hs.forEach(function(h){(h.own_skills||[]).forEach(function(sk){var o=own[sk.name];if(!o){o=own[sk.name]={name:sk.name,text:sk.text,path:sk.path,paths:[],hosts:[],tokens:0,roles:sk.roles};ownList.push(o)}
if(o.paths.indexOf(sk.path)<0)o.paths.push(sk.path);o.hosts.push(h.key);o.tokens=Math.max(o.tokens,sk.tokens||0)})});
return all.map(function(e,i){return{id:e.id,roles:e.roles||["any"],start:!!e.start,title:entryTitle(e),tokens:e.tokens||0,mark:markOf(e),order:i,hosts:activeHosts(e),e:e}})
.concat(ownList.map(function(sk,i){return{id:"own:"+sk.name,roles:sk.roles||["any"],start:false,title:sk.name,tokens:sk.tokens,mark:"yours",order:all.length+i,hosts:sk.hosts,sk:sk}}))}
function pageRows(page){return textRows().filter(function(r){return kitRowPage(r.id)===page})}
var PAGES={
appearance:function(p){var ap=S()["Appearance"];
sectionHead(p,kitT("cat appearance"),kitT("appearance lede"));
var both,sl=toggle(ap["Show logo"]!=="no",function(on,c){if(!on&&ap["Show name"]==="no"){c.checked=true;rowSay(both,kitT("one stays on"),"err");return}ap["Show logo"]=on?"yes":"no";applyLook();hub("Appearance","Show logo",ap["Show logo"])}),
sn=toggle(ap["Show name"]!=="no",function(on,c){if(!on&&ap["Show logo"]==="no"){c.checked=true;rowSay(both,kitT("one stays on"),"err");return}ap["Show name"]=on?"yes":"no";applyLook();hub("Appearance","Show name",ap["Show name"])});
both=pair(kitT("header shows"),[[kitT("show logo"),sl],[kitT("show name"),sn]],kitT("one stays on"));
var brand=group(p,kitT("brand heading"),kitT("brand help"));brand.appendChild(both);
var nm=input(ap["Product name"]||"Kit hub");nm.maxLength=40;nm.addEventListener("change",function(){var v=nm.value.trim();
if(!v||v.length>40||/[<>{}\u0000-\u001f]/.test(v)){nm.setCustomValidity(kitT("product name rule"));if(nm.reportValidity)nm.reportValidity();return}
nm.setCustomValidity("");ap["Product name"]=v;applyLook();hub("Appearance","Product name",v)});
brand.appendChild(row(kitT("product name"),nm,kitT("product name help")));
brand.appendChild(logoBlock(ap));
var theme=group(p,kitT("theme heading"),kitT("theme group help"));
var nms=Object.keys(TH.themes);if(!nms.length)nms=["default"];
/* The kit's own themes are named in the reader's language; a theme someone made keeps the name they gave it. */
function themeTitle(n,t){return t.source==="kit"&&(n==="default"||n==="contrast")?kitT("theme name "+n):(t.title||n)}
var opts=nms.map(function(n){var t=TH.themes[n]||{};return[n,themeTitle(n,t)+(t.source==="user"?" ("+kitT("your theme")+")":t.source==="settings"?" ("+kitT("settings theme")+")":"")]});
var acc;
var sel=select(opts,themeName(),function(v){ap["Theme"]=v;applyLook();if(ap["Accent"]==="theme"&&acc)acc.set(themeAccent());hub("Appearance","Theme",v);draw()});
var add=needs(button("+",function(){themeAdding=!themeAdding;themeConfirm=false;draw()}));add.setAttribute("aria-label",kitT("theme add"));
var inline=el("div","sp-inline");inline.appendChild(sel);inline.appendChild(add);
theme.appendChild(row(kitT("theme"),inline,kitT("theme help")));
if(themeAdding){var name=input("");name.maxLength=40;name.setAttribute("aria-label",kitT("theme name"));
var make=function(){var v=name.value.trim().toLowerCase();if(!/^[a-z0-9][a-z0-9-]{0,39}$/.test(v)){name.setCustomValidity(kitT("theme name rule"));if(name.reportValidity)name.reportValidity();return}
name.setCustomValidity("");send({kind:"theme-create",name:v},function(ok,body){if(!ok)return;takeTheme(body);themeAdding=false;adjustOpen=true;draw()},name.closest(".sp-row"))};
name.addEventListener("keydown",function(ev){if(ev.key==="Enter"){ev.preventDefault();make()}});
var box=el("div");box.appendChild(name);var acts=el("div","sp-actions");acts.appendChild(button(kitT("cancel"),function(){themeAdding=false;draw()}));
acts.appendChild(needs(button(kitT("theme create"),make,"primary")));box.appendChild(acts);
theme.appendChild(row(kitT("theme name"),box,[kitT("theme name rule"),kitT("theme add help")]))}
var curTh=TH.themes[themeName()]||{};
if(!themeAdding&&curTh.source==="user"){var to=input("");to.maxLength=40;to.setAttribute("aria-label",kitT("theme rename to"));
var go=needs(button(kitT("theme rename"),function(){var v=to.value.trim().toLowerCase();if(!/^[a-z0-9][a-z0-9-]{0,39}$/.test(v)){to.setCustomValidity(kitT("theme name rule"));if(to.reportValidity)to.reportValidity();return}
to.setCustomValidity("");send({kind:"theme-rename",name:themeName(),to:v},function(ok,body){if(!ok)return;takeTheme(body);themeConfirm=false;adjustOpen=true;draw()},to.closest(".sp-row"))}));
var ren=el("div","sp-inline");ren.appendChild(to);ren.appendChild(go);theme.appendChild(row(kitT("theme rename to"),ren,kitT("theme name rule")));
if(!themeConfirm)theme.appendChild(row(kitT("theme delete"),needs(button(kitT("theme delete"),function(){themeConfirm=true;draw()},"danger"))));
else{var del=el("div","sp-actions");del.appendChild(button(kitT("cancel"),function(){themeConfirm=false;draw()}));
del.appendChild(needs(button(kitT("theme delete yes"),function(){send({kind:"theme-delete",name:themeName()},function(ok,body){if(!ok)return;takeTheme(body);themeConfirm=false;adjustOpen=true;draw()},del.closest(".sp-row"))},"danger")));
theme.appendChild(row(kitT("theme delete"),del,kitT("theme delete confirm",{name:curTh.title||themeName()})))}}
theme.appendChild(row(kitT("light or dark"),seg([["system",kitT("follow system")],["light",kitT("light")],["dark",kitT("dark")]],ap["Mode"],function(v){ap["Mode"]=v;applyLook();if(ap["Accent"]==="theme")acc.set(themeAccent());hub("Appearance","Mode",v);if(adjustOpen)draw()},kitT("light or dark")),kitT("mode help")));
acc=colourCtl(ap["Accent"]!=="theme"?ap["Accent"]:themeAccent(),function(v,done){var h=toHex(v);if(!h)return;ap["Accent"]=h;applyLook();if(done)hub("Appearance","Accent",h)},kitT("accent colour"));
var cw=el("div","sp-inline");cw.appendChild(acc);cw.appendChild(button(kitT("use theme colour"),function(){ap["Accent"]="theme";applyLook();acc.set(themeAccent());hub("Appearance","Accent","theme")},"quiet"));
theme.appendChild(row(kitT("accent colour"),cw,kitT("accent help")));
theme.appendChild(row(kitT("text size"),select(["13","14","15","16","17","18"].map(function(v){return[v,kitT("px",{n:kitNum(+v)})]}),ap["Font size"],function(v){ap["Font size"]=v;applyLook();hub("Appearance","Font size",v)}),kitT("text size help")));
theme.appendChild(row(kitT("density"),seg([["comfortable",kitT("comfortable")],["compact",kitT("compact")]],ap["Density"],function(v){ap["Density"]=v;applyLook();hub("Appearance","Density",v)},kitT("density")),kitT("density help")));
theme.appendChild(row(kitT("reduce motion"),seg([["system",kitT("follow system")],["on",kitT("on")],["off",kitT("off")]],ap["Reduced motion"],function(v){ap["Reduced motion"]=v;applyLook();hub("Appearance","Reduced motion",v)},kitT("reduce motion")),kitT("motion help")));
adjustBlock(theme)},
language:function(p){var L=st.languages||{};sectionHead(p,kitT("cat language"),kitT("language lede"));
var cur=L.interface||(window.KIT_UI&&KIT_UI.lang)||"en";
p.appendChild(row(kitT("language"),needs(select(packList(),cur,function(v){L.interface=v;send({kind:"language",value:v},function(ok){kitLanguageSaved(ok,location)})})),kitT("language row help now")));
if(noHosts(p,"no global file records"))return;
p.appendChild(row(kitT("records language"),needs(select(packList(),L.records||"en",function(v){L.records=v;send({kind:"records-language",value:v})})),kitT("records language row help")))},
dashboard:function(p){var d=S()["Dashboard"];sectionHead(p,kitT("cat dashboard"),kitT("dashboard lede"));
p.appendChild(row(kitT("time window"),windowPick(d["Time window"],function(v){hub("Dashboard","Time window",v);if(window.kitHome){window.kitHome.setDefault(v);window.kitHome.setWindow(v)}}),kitT("time window default help")));
var cur=(d["Columns"]||"").split(",").map(function(x){return x.trim()}),cb_=el("div","sp-checks");
COLS.forEach(function(c){var l=el("label"),cb=el("input");cb.type="checkbox";cb.checked=cur.indexOf(c)>=0;cb.addEventListener("change",function(){var on=[];var all=cb_.querySelectorAll("input");for(var i=0;i<all.length;i++)if(all[i].checked)on.push(COLS[i]);d["Columns"]=on.join(", ");if(window.kitHome)window.kitHome.setColumns(on);hub("Dashboard","Columns",d["Columns"])});
l.appendChild(cb);l.appendChild(document.createTextNode(" "+colName(c)));cb_.appendChild(l)});
p.appendChild(row(kitT("columns"),cb_,kitT("columns help")));
p.appendChild(row(kitT("sort projects by"),select([["project",kitT("project name")]].concat(COLS.slice(1).map(function(c){return[c,colName(c)]})),d["Sort"],function(v){d["Sort"]=v;if(window.kitHome)window.kitHome.sort(v);hub("Dashboard","Sort",v)}),kitT("sort help")));
p.appendChild(row(kitT("projects to show"),seg([["active",kitT("projects active only")],["all",kitT("all")]],d["Projects to show"]==="active"?"active":"all",function(v){d["Projects to show"]=v;if(window.kitHome)window.kitHome.setShow(v);kitLs("kit-show",v);hub("Dashboard","Projects to show",v)},kitT("projects to show")),kitT("inactive help")))},
assistants:function(p){var rs=asRows();sectionHead(p,kitT("cat assistants"),kitT("assistants help"));
if(!rs.length){p.appendChild(el("p","empty",kitT("no global file")));return}
/* One Grok Build tab. Desktop and Terminal are two switches: the owner has one product, and the two installs share plans, models and skills. */
var desk=asOf("grok-desktop"),term=asOf("grok");
var otherOn=((asOf("claude")||{}).state==="on")||((asOf("codex")||{}).state==="on");
if(asHost==="grok-desktop")asHost="grok";
var tabs=rs.filter(function(x){return x.key!=="grok-desktop"}).map(function(x){
if(x.key!=="grok"||!desk)return x;
var on=x.state==="on"||desk.state==="on";
return Object.assign({},x,{state:on?"on":(x.state==="off"||desk.state==="off"?"off":"never")})});
var r=tabs.filter(function(x){return x.key===asHost})[0]||tabs.filter(function(x){return x.state==="on"})[0]||tabs[0];asHost=r.key;
var wrap=el("div","sp-tabrow");wrap.appendChild(subTabs(tabs.map(function(x){return[x.key,x.label,kitT(x.state==="on"?"assistant on mark":"assistant off mark")]}),r.key,function(v){asHost=v;asPanel=null;draw()},kitT("assistant")));
var saved=[];(st.hosts||[]).forEach(function(x){if((x.key===r.key||(r.key==="grok"&&x.key==="grok-desktop"))&&saved.indexOf(x.file)<0)saved.push(x.file)});
if(r.state==="on"&&saved.length)wrap.appendChild(infoButton(kitT("where saved"),files(saved)));
p.appendChild(row(kitT("assistant"),wrap,kitT("assistant tab help")));
/* Show this note after the first row to keep the shared opening layout. The app can run imported Claude Code hooks. */
if(desk&&desk.state==="on"&&otherOn)p.appendChild(el("p","sp-hint",kitT("imports off")));
function surface(row,name){return Object.assign({},row,{label:name})}
if(r.key==="grok"&&desk&&term){switchRow(p,surface(desk,kitT("grok desktop")));switchRow(p,surface(term,kitT("grok terminal")))}
else switchRow(p,r);
/* The duplicate-copy notice stays visible when the switch is off because the plugin can still hold imported kit files. */
if(r.key==="antigravity"&&r.import_duplicate)p.appendChild(el("p","sp-hint",kitT("app import duplicate",{plugin:r.import_duplicate.plugin,files:r.import_duplicate.files})));
/* An assistant that is off shows only its switch and its state. Both Grok Build switches stay, so either surface can be turned on. */
if(r.state!=="on")return;
var h=(st.hosts||[]).filter(function(x){return x.key===r.key})[0];
if(r.key==="grok"&&!h)h=(st.hosts||[]).filter(function(x){return x.key==="grok-desktop"})[0];
if(!h){p.appendChild(el("p","sp-hint",kitT("on not read yet",{name:r.label})));return}var a=h.assistant;
var modelHost=r.key==="grok"?"grok":h.key;
var picks=[],plan=needs(planPick(modelHost,a.plan,function(v){a.plan=v;planAccess(v);picks.forEach(function(x){x.recommend(v)});send({kind:"assistant",host:h.key,field:"plan",value:v})}));
var planRow=row(kitT("subscription plan"),plan,kitT("subscription plan help"));p.appendChild(planRow);/* A plan whose maker does not include the coding assistant, or includes it with a small allowance, gets a warning line. */function planAccess(v){var M=(st.models||{})[modelHost]||{plans:[]},c=kitPlanChoice(v,M),pl=(M.plans||[]).filter(function(x){return x.name===c.name})[0],k=pl&&pl.access;planRow.help(k?kitT("plan access "+k,{assistant:r.label,plan:pl.name}):"","warn",1)}planAccess(a.plan);
var bill=r.key==="grok"&&(st.models||{}).grok&&st.models.grok.billed_apart;
if(bill)p.appendChild(el("p","sp-hint",kitT("billed apart",{plan:bill.plan,models:bill.models})));
var om=needs(toggle(a.helpers!=="solo",function(on){a.helpers=on?"helpers":"solo";send({kind:"assistant",host:h.key,field:"helpers",value:a.helpers})}));
p.appendChild(row(kitT("orchestrator mode"),om,kitT("orchestrator mode help")));
function saveRoles(){var rv={};for(var rk in a.roles)rv[rk]=a.roles[rk];send({kind:"assistant",host:h.key,field:"roles",value:rv})}
ROLE_KEYS.forEach(function(rk){var mp=needs(modelPick(modelHost,rk,a.roles[rk],a.plan,function(v){a.roles[rk]=v;saveRoles()}));picks.push(mp);p.appendChild(mp.attach(row(kitT("role model",{role:kitT("role "+rk.toLowerCase())}),mp)))})},
instructions:function(p){var hs=st.hosts||[];sectionHead(p,kitT("cat instructions"),kitT("instructions lede"),["instruction","add instruction"]);
youGroup(p);if(noHosts(p))return;addForm(p,"instruction");
var h0=hs[0],defs=hs.some(function(h){return h.has_defaults});
if(!defs)p.appendChild(el("p","sp-hint",kitT("no kit copy")));
else if(h0.version&&st.version&&h0.version!==st.version)p.appendChild(el("p","sp-hint",kitT("version differs",{v:h0.version,kit:st.version})));
listTable(p,pageRows("instructions"),{page:"instructions",nameKey:"col instruction",emptyKey:"no instructions yet"})},
skills:function(p){sectionHead(p,kitT("cat skills"),kitT("skills lede"),["skill","add skill"]);
if(noHosts(p))return;addForm(p,"skill");
listTable(p,pageRows("skills"),{page:"skills",nameKey:"col name",emptyKey:"no skills yet"})},
hooks:function(p){sectionHead(p,kitT("cat hooks"),kitT("hooks lede"));
if(noHosts(p))return;
listTable(p,hookEntryRows(),{page:"hooks",nameKey:"col name",emptyKey:"no hooks yet",copies:hookCopies()})},
decisions:function(p){var hs=st.hosts||[];sectionHead(p,kitT("cat decisions"),kitT("decisions lede"));
if(!hs.length)return;
p.appendChild(row(kitT("decisions before review"),countField(hs[0].review_count,"review-count"),kitT("count help decisions")));
p.appendChild(row(kitT("reviewer"),needs(seg([["blind",kitT("blind reviewer")],["self",kitT("self review")]],hs[0].review,function(v){send({kind:"review",value:v})},kitT("reviewer"))),kitT("decisions help")));
p.appendChild(row(kitT("lessons before compaction"),countField(hs[0].lesson_count,"lessons-count"),kitT("count help lessons")))},
projects:function(p){var ps=st.projects||[];sectionHead(p,kitT("cat projects"),kitT("projects lede"));
p.appendChild(row(kitT("saved in"),files([(st.paths||{}).projects||"~/.builder/projects/projects.md"]),kitT("projects saved help")));
if(!ps.length){p.appendChild(el("p","empty",kitT("no project entries")));return}
var known=(kitJSON("kit-index")||{}).p||[];
ps.forEach(function(x){var r,sw=needs(toggle(!x.hidden,function(on){x.hidden=!on;send({kind:"project",folder:x.folder,hidden:x.hidden},null,r)}));if(!x.folder)sw.disabled=true;
var L=kitProjectLabel(x,known),where=lit("span","sp-pwhere",L.id?L.id+" · "+tilde(L.folder):tilde(L.folder)),lines=[where];
if(x.about){var ab=el("span",null,x.about);ab.dir="auto";lines.push(ab)}
var nm=el("span",null,L.name);nm.dir="auto";if(!L.id)nm.setAttribute("translate","no");
r=row(nm,sw,lines);p.appendChild(r)})},
data:function(p){var dp=S()["Data and privacy"];sectionHead(p,kitT("cat data"),kitT("data lede"));
/* Claude Code deletes chats older than the number the next time it starts, so the number is saved on Enter or on
   leaving the field, never while it is typed, and one below its own 30 days only after the person confirms it here. */
var days=needs(input(st.retention||"","number"));days.min=1;days.placeholder="30";
var keepBox=el("div","sp-days"),ask=el("div","sp-confirm"),keepRow,asked=null;ask.hidden=true;ask.setAttribute("data-kit-ask","");keepBox.appendChild(days);keepBox.appendChild(ask);
/* "Not set" describes the saved state, so it steps aside while a question about a new number is open. */
function notSet(show){if(keepRow&&!st.retention)keepRow.help(show?kitT("retention not set"):"",null,1)}
function keepDays(){var d=kitKeepDays(days.value,st.retention);if(d.act!=="ask"){ask.hidden=true;asked=null;notSet(true)}
if(d.act==="bad"){rowSay(keepRow,kitT("enter days"),"err");return}if(d.act==="save"){send({kind:"retention",days:d.days},null,keepRow);return}
if(d.act!=="ask"||(asked===d.days&&!ask.hidden))return;var n=d.days;asked=n;ask.textContent="";ask.appendChild(el("span",null,kitT("retention confirm",{n:kitNum(n)})+" "));
ask.appendChild(button(kitT("retention keep",{n:kitNum(n)}),function(){ask.hidden=true;asked=null;send({kind:"retention",days:n,confirmed:true},null,keepRow)},"primary"));
ask.appendChild(document.createTextNode(" "));ask.appendChild(button(kitT("cancel"),function(){ask.hidden=true;asked=null;days.value=st.retention==null?"":st.retention;rowSay(keepRow,"");notSet(true)}));ask.hidden=false;notSet(false)}
days.addEventListener("keydown",function(ev){if(ev.key==="Enter"){ev.preventDefault();keepDays()}});
days.addEventListener("blur",keepDays);
keepRow=row(kitT("keep chats days"),keepBox,[kitT("keep chats help"),st.retention?"":kitT("retention not set")]);p.appendChild(keepRow);
var g=group(p,kitT("token counts"),kitT("token counts help"));
kitTokenHosts(st.hosts).forEach(function(a){var k="Read tokens from "+a[1],nm=hostLabel(a[0]);g.appendChild(row(nm,needs(seg([["on",kitT("read")],["off",kitT("do not read")]],dp[k]||"on",function(v){dp[k]=v;hub("Data and privacy",k,v)},nm))))});
g.appendChild(row(kitT("token cache"),needs(button(kitT("clear token cache"),function(){send({kind:"cache"})})),kitT("token cache help")))},
setup:function(p){var S_=st.setup||{},hs=st.hosts||[],P=S_.plan;
sectionHead(p,kitT("cat setup"),kitT("setup help"));
p.appendChild(row(kitT("installed version"),shown((hs[0]&&hs[0].version)||st.version||kitT("unknown"))));
if(P)p.appendChild(row(kitT("planned version"),shown(P.kit_version||kitT("unknown"))));
if(S_.last&&S_.tracking)p.appendChild(row(kitT("last change heading"),shown(kitT("last change short",{action:kitT("plan kind "+(S_.last.action||"install")),when:S_.last.when?kitDay(S_.last.when,true):kitT("unknown")}))));
noticesBlock(p);
var I=st.integrity||{};if(I.tracking&&!(I.items||[]).length)p.appendChild(el("p","sp-ok",I.error?kitT("integrity error",{reason:I.error}):kitT("integrity clean",{when:I.checked?kitDay(I.checked,true):kitT("unknown")})));
var ps=group(p,kitT("plan heading"),!S_.installer?kitT("installer not ready"):!P?kitT("no plan"):kitT("plan waiting "+P.kind,{version:P.kit_version||kitT("unknown"),when:P.created?kitDay(P.created,true):kitT("unknown")}));
if(S_.installer&&!P){var chk=needs(button(kitT("check setup"),function(){runInstaller("verify",chk)}));var bar=el("div","sp-actions");bar.appendChild(chk);ps.appendChild(bar)}
else if(P)planView(ps,P,S_);
var rb=el("div","krun");rb.id="kit-run";rb.setAttribute("aria-live","polite");ps.appendChild(rb);drawRun();
var det=group(p,kitT("installed heading"),kitT("installed lede"),true);det.classList.add("sp-installed");
if(!hs.length)det.appendChild(el("p","empty",kitT("no global file")));
hs.forEach(function(h_){var kit=h_.kit||[],dl=el("dl","sp-facts");det.appendChild(el("h5",null,hostLabel(h_.key)));
function fact(k,val,literal,help){var d=el("div"),dd=literal?lit("dd",null,val):el("dd",null,val);d.appendChild(el("dt",null,k));if(help)dd.appendChild(el("span","sp-hint sp-facthelp",help));d.appendChild(dd);dl.appendChild(d)}
fact(kitT("kit version"),h_.version||kitT("unknown"));fact(kitT("setup global file"),tilde(h_.file),true);
var sk=kit.filter(function(it){return it.skill}),have=sk.filter(function(it){return it.status!=="removed"}).length;
fact(kitT("kind skills"),kitT("count of",{n:kitNum(have),m:kitNum(sk.length)}));
var rf=kit.filter(function(it){return it.kind==="roles"&&!it.skill});fact(kitT("setup role files"),rf.length?rf.map(function(it){return it.name}).join(", "):kitT("not installed"),!!rf.length,rf.length?"":kitT("optional off help"));
var hk=kit.filter(function(it){return it.kind==="hooks"})[0];fact(kitT("kind hooks"),hk?kitT(hk.block?"hooks stop":"hooks warn"):kitT("not installed"),false,hk?"":kitT("optional off help"));
var lp=kit.filter(function(it){return it.kind==="language"});fact(kitT("setup packs"),lp.map(function(it){return packName(it.code)}).join(", ")||kitT("unknown"));det.appendChild(dl)})},
feedback:feedbackPage,
about:function(p){sectionHead(p,kitT("cat about"),kitT("about lede"));
p.appendChild(row(kitT("kit version"),shown(st.version||kitT("unknown"))));
p.appendChild(row(kitT("language packs"),shown(kitT("packs installed",{n:kitNum(packList().length)}))));
(st.hosts||[]).forEach(function(h){p.appendChild(row(hostLabel(h.key),shown(tilde(h.file),true),h.version?kitT("file kit version",{v:h.version}):null))});
var g=group(p,kitT("saving heading"),kitT(live?"saving live help":"saving shortcut help"));
/* The way back after stopping is the shortcut only when the installer made one; else the assistant opens the hub. */
if(live)g.appendChild(row(kitT("service"),button(kitT("stop service"),function(){svc.api("POST","/api/stop",{}).then(function(){live=false;svc.live=false;say(kitT("service stopped"),"ok")})}),kitT(st.shortcut?"service help":"service help no shortcut")));
else g.appendChild(row(kitT("command"),lit("code","sp-cmd","python3 <tracker folder>/trail.py serve"),kitT("command help")))}};

/* Without the service, the view preferences kept in this browser apply over the ones the page was built with. */
(function(){if(live)return;var o=overlay(),any=false;for(var sec in o)for(var lab in o[sec])if(isView(sec,lab)&&S()[sec]){S()[sec][lab]=o[sec][lab];any=true}
if(any){applyLook();applyDash()}})();

var pov=document.getElementById("kit-psettings");
function closeP(btn){pov.hidden=true;document.body.classList.remove("kh-noscroll");if(btn)btn.focus()}
pov.addEventListener("click",function(ev){if(ev.target===pov)closeP(pov.kitBtn)});
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"&&!pov.hidden){ev.preventDefault();closeP(pov.kitBtn)}});
function openP(scope,btn){var d=scope.querySelector("[data-pset]");if(!d)return;var tpl=scope.querySelector("h1"),name=tpl?tpl.textContent:"";
var pid=d.getAttribute("data-pid"),have=d.getAttribute("data-have"),want=d.getAttribute("data-want")||have,folder=d.getAttribute("data-folder"),listed=d.getAttribute("data-listed")==="1";
pov.textContent="";pov.kitBtn=btn;var pb=el("div","sp psp");pb.setAttribute("role","dialog");pb.setAttribute("aria-modal","true");pb.setAttribute("aria-labelledby","ps-title");
var head=el("div","sp-head"),h=el("h2",null,kitT("project settings"));h.id="ps-title";var nm=el("span","sp-conn",name);nm.dir="auto";
head.appendChild(h);head.appendChild(nm);head.appendChild(button(kitT("close"),function(){closeP(btn)}));pb.appendChild(head);
var pg=el("section","sp-page");pb.appendChild(pg);
if(!live)pg.appendChild(copyNotice("copy cannot save"));
pg.appendChild(el("p","sp-lede",kitT("project settings help")));
var langRow=row(kitT("records language"),needs(select(packList(),want,function(v){curRow=langRow;send({kind:"project-language",project:pid,value:v},function(ok){if(ok){want=v;d.setAttribute("data-want",v);pending()}},langRow)})));
function pending(){langRow.help(want!==have?kitT("switch requested",{name:packName(want)}):kitT("records language project help"))}pending();pg.appendChild(langRow);
var showRow,sw=needs(toggle(true,function(on){send({kind:"project",folder:folder,hidden:!on},null,showRow)}));if(!listed)sw.disabled=true;
showRow=row(kitT("show in hub"),sw,listed?kitT("show project help"):kitT("hide needs list",{file:tilde((st.paths||{}).projects||"~/.builder/projects/projects.md")}));pg.appendChild(showRow);
pg.appendChild(row(kitT("project id"),shown(pid,true)));pg.appendChild(row(kitT("folder"),shown(folder,true)));
msgEl=el("p","sp-msg");msgEl.setAttribute("aria-live","polite");pg.appendChild(msgEl);
pov.appendChild(pb);pov.hidden=false;document.body.classList.add("kh-noscroll");var f=pb.querySelector("select:not([disabled])")||pb.querySelector("button");if(f)f.focus()}
/* Answers the hub saved since the page was built show as answered, here and in the list waiting on the home view.
   An answer taken back since the render, in another tab for example, opens its card again. */
function markAnswers(scope,key){var L=(st.live||{})[key];if(!L||!scope)return;var cs=scope.querySelectorAll("[data-answer-draft][data-akey]");
for(var i=0;i<cs.length;i++){var k=cs[i].getAttribute("data-akey"),on=L.answered.indexOf(k)>=0,was=cs[i].classList.contains("answered");
if(on&&!was)window.kitAnswered(cs[i],(L.choices||{})[k]||"");else if(!on&&was&&window.kitReopen)window.kitReopen(cs[i])}}
function markHome(akey){var rs=document.querySelectorAll(".wtable tr[data-akey]");for(var i=0;i<rs.length;i++){if(rs[i].getAttribute("data-akey")!==akey||rs[i].classList.contains("answered"))continue;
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
/* Reuse another plan's table frame when needed so the temporary task supports the usual filters. */
function standIn(pp,title){var plan=pp.querySelector('details.plan[data-plan="maintenance"]'),tb=plan?plan.querySelector("table.tasks tbody"):null;
if(!tb){var frame=pp.querySelector(".ptasks"),list=pp.querySelector(".plans");if(!frame||!list)return null;
plan=el("details","plan ep-standing");plan.setAttribute("data-plan","maintenance");var sm=el("summary");sm.appendChild(el("i","edot"));
var nm=el("span","pname");nm.appendChild(el("b",null,kitT("maintenance")));sm.appendChild(nm);plan.appendChild(sm);
var body=el("div","planbody"),fr=frame.cloneNode(true);var old=fr.querySelector("tbody");old.textContent="";tb=old;
var cs=fr.querySelectorAll("[data-tag]");for(var c=0;c<cs.length;c++){var tg=cs[c].getAttribute("data-tag"),has=tg==="open"||tg==="todo";cs[c].setAttribute("aria-pressed",tg==="open"?"true":"false");cs[c].disabled=!has;var n=cs[c].querySelector(".cnt");if(n)n.textContent=has?"1":"0"}
body.appendChild(fr);plan.appendChild(body);var needsPlan=list.querySelector("details.pneeds");list.insertBefore(plan,needsPlan);
window.kitInitFilter(fr)}
var cols=tb.closest("table").tHead.rows[0].cells,tr=el("tr","xr xm tnew"),dr=el("tr","xd");tr.setAttribute("data-card","");tr.setAttribute("data-tags","open|todo");
for(var i=0;i<cols.length;i++){var k=(cols[i].className.match(/c-(\w+)/)||[])[1],td=el("td");
if(k==="state"){td.className="ts";td.appendChild(el("span","st st-todo",kitT("state todo")))}else if(k==="prio"){td.className="tp";td.textContent="P0"}
else if(k==="task"){td.className="x tt";var b=el("button","xt",title);b.type="button";b.dir="auto";b.setAttribute("aria-expanded","false");td.appendChild(b)}tr.appendChild(td)}
dr.hidden=true;var dd=el("td");dd.colSpan=cols.length;dd.appendChild(el("p","muted",""));dr.appendChild(dd);
tb.insertBefore(dr,tb.firstChild);tb.insertBefore(tr,dr);var f=tb.closest("[data-filter]");if(f&&f.kitRun)f.kitRun();return tr}
window.kitProjectView=function(scope,key){
var b=scope.querySelector("[data-psettings]");if(b)b.addEventListener("click",function(){openP(scope,b)});
markAnswers(scope,key);
/* A file copy of the hub cannot answer a question or add a task: one notice under the project's header says so, in
   place of a line under each control that would save. */
var ph=scope.querySelector(".phead");if(!live&&ph&&!scope.querySelector(".sp-copy")&&scope.querySelector("[data-utility],[data-answer-draft]"))ph.parentNode.insertBefore(copyNotice("copy cannot save project"),ph.nextSibling);
/* A Compact button adds its own utility task at the top of Maintenance. While that task is open the button is off,
   and the note beside it links to the task in its plan. */
var us=scope.querySelectorAll("[data-utility]");for(var i=0;i<us.length;i++)(function(u){var form=u.parentElement,noteEl=form.querySelector(".cmpnote"),kind=u.getAttribute("data-utility");
function inTasks(title,added){u.disabled=true;u.textContent=kitT("compact in tasks");noteEl.textContent="";
noteEl.appendChild(document.createTextNode(kitT(added?"compact added note":"compact open note")+" "));
var a=el("a",null,kitT("show the task"));a.href="#";a.setAttribute("data-show-task",title||"");noteEl.appendChild(a)}
noteEl.addEventListener("click",function(ev){var a=ev.target.closest?ev.target.closest("a[data-show-task]"):null;if(!a)return;ev.preventDefault();pointAt(scope,a.getAttribute("data-show-task"),false)});
var L=(st.live||{})[key],open=L&&(L.utility||[]).filter(function(t){return t.kind===kind})[0];if(open&&!u.disabled)inTasks(open.title,false);
if(!live)u.disabled=true;
u.addEventListener("click",function(){if(!svc.live)return;noteEl.textContent=kitT("saving");u.disabled=true;
svc.project({kind:"utility",project:key,task:kind}).then(function(r){sync();
if(!r.ok){u.disabled=false;noteEl.textContent=svc.err(r.body);return}var info=(r.body.info||{}).utility||{};
inTasks(info.title,info.added);pointAt(scope,info.title,info.added)})})})(us[i])};
var pv0=document.getElementById("pview");if(pv0&&!pv0.hidden&&pv0.getAttribute("data-pkey"))window.kitProjectView(pv0,pv0.getAttribute("data-pkey"));
markAll();badge();if(window.kitRouteSettings)window.kitRouteSettings();
if(live)svc.load().then(function(r){if(r.ok){sync();markAll();if(!box.hidden)draw()}});
})();
