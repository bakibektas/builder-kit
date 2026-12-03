/* ABOUTME: The kit hub's shared page code: interface strings, dates, pop-ups, tabs, filters and the decision map.
   ABOUTME: Makes each view live when it opens, including question cards and the file viewer. */
/* Interface strings come from the pack of the interface language, embedded by the tracker; a key the pack lacks has
   its English string here. Numbers and dates use the same language, through the browser's Intl. */
var KIT_UI=(function(){try{return JSON.parse(document.getElementById("kit-ui").textContent)}catch(x){return null}})()||{lang:"en",dir:"ltr",s:{},en:[],packs:[]};
window.KIT_UI=KIT_UI;
window.kitT=function(k,a){var s=KIT_UI.s[k];if(s==null)s=k;return a?s.replace(/\{([a-z_]+)\}/g,function(m,n){return a[n]!=null?String(a[n]):m}):s};
window.kitLang=function(){return KIT_UI.lang==="en"?"en-GB":KIT_UI.lang||undefined};
window.kitNum=function(n){try{return Number(n).toLocaleString(kitLang())}catch(x){return String(n)}};
(function(){
/* Match trail.py's when_text. Date-only records use the viewer's calendar days,
   so their relative label stays the same throughout the day. */
var RTF=null,RTS=null;
function fmt(v,u,short){try{if(!RTF){RTF=new Intl.RelativeTimeFormat(kitLang(),{numeric:"auto"});RTS=new Intl.RelativeTimeFormat(kitLang(),{numeric:"auto",style:"short"})}
return(short?RTS:RTF).format(v,u)}catch(x){return null}}
function shortDate(then,now){try{var o={day:"numeric",month:"short"};if(then.getFullYear()!==now.getFullYear())o.year="numeric";return new Intl.DateTimeFormat(kitLang(),o).format(then)}
catch(x){return then.toISOString().slice(0,10)}}
window.kitDay=function(day,year){var p=/^(\d{4})-(\d{2})-(\d{2})/.exec(day||"");if(!p)return day||"";var d=new Date(+p[1],+p[2]-1,+p[3]);
return year?shortDate(d,new Date()):shortDate(d,d)};
window.kitLongDate=function(d){try{return new Intl.DateTimeFormat(kitLang(),{dateStyle:"long"}).format(d)}catch(x){return d.toDateString()}};
function rel(ts,day){var now=new Date(),then,p;
if(day){p=/^(\d{4})-(\d{2})-(\d{2})/.exec(day);if(!p)return null;then=new Date(+p[1],+p[2]-1,+p[3])}
else{var t=Date.parse(ts);if(isNaN(t))return null;then=new Date(t);var d=now-t;
if(d>=0){if(d<60000)return kitT("just now");if(d<3600000)return fmt(-Math.floor(d/60000),"minute",true);if(then.toDateString()===now.toDateString())return fmt(-Math.floor(d/3600000),"hour",true)}}
var a=new Date(now.getFullYear(),now.getMonth(),now.getDate()),b=new Date(then.getFullYear(),then.getMonth(),then.getDate()),n=Math.round((a-b)/86400000);
/* A date ahead, such as a plan's target, counts forward the same way: "tomorrow", "in 3 days", then its date. */
if(Math.abs(n)<=7)return fmt(-n,"day");
return shortDate(then,now)}
function lsGet(k){try{return localStorage.getItem(k)}catch(x){return null}}
function lsSet(k,v){try{localStorage.setItem(k,v)}catch(x){}}
/* Listeners on the document outlive a project view; the view's abort signal removes them when another view opens. */
function listen(t,type,fn,sig){t.addEventListener(type,fn,sig?{signal:sig}:false)}
function place(ev){var t=ev.target.closest?ev.target.closest(".tl"):null;if(!t)return;var p=t.querySelector(".pop");if(!p)return;
var r=t.getBoundingClientRect();p.style.display="block";var w=p.offsetWidth,h=p.offsetHeight;var l=Math.max(8,Math.min(r.left,window.innerWidth-w-8));
var tp=r.bottom+4;if(tp+h>window.innerHeight-8)tp=Math.max(8,r.top-h-4);p.style.left=l+"px";p.style.top=tp+"px";p.style.display=""}
document.addEventListener("mouseover",place);document.addEventListener("focusin",place);
/* A popover opens in the browser's top layer, above every panel, table or row that clips its overflow, and is placed
   under its button (above it when there is no room), aligned to the button's start edge and kept inside the window. */
window.kitPopOpen=function(p,b,gap){if(p.showPopover){if(!p.hasAttribute("popover"))p.setAttribute("popover","manual");try{if(!p.matches(":popover-open"))p.showPopover()}catch(x){}}
var r=b.getBoundingClientRect(),w=p.offsetWidth,h=p.offsetHeight,vw=document.documentElement.clientWidth||window.innerWidth,vh=window.innerHeight,
rtl=getComputedStyle(b).direction==="rtl",l=Math.max(8,Math.min((rtl?r.right-w+4:r.left-4),vw-w-8)),t=r.bottom+gap;
if(t+h>vh-8)t=Math.max(8,r.top-h-gap);p.style.left=l+"px";p.style.top=t+"px"};
window.kitPopClose=function(p){if(p.hidePopover&&p.hasAttribute("popover")){try{if(p.matches(":popover-open"))p.hidePopover()}catch(x){}}};
(function(){var cur=null,mode="";
/* An info button of Settings shares the look but opens its own popup on click, and has no aria-describedby. */
function ibOf(n){var b=n&&n.closest?n.closest(".ib"):null;return b&&b.hasAttribute("aria-describedby")?b:null}
function pop(b){return document.getElementById(b.getAttribute("aria-describedby"))}
function hide(){if(!cur)return;var p=pop(cur);if(p){p.classList.remove("on");kitPopClose(p)}cur.setAttribute("aria-expanded","false");cur=null;mode=""}
function show(b,m){if(cur&&cur!==b)hide();var p=pop(b);if(!p)return;cur=b;mode=m;p.classList.add("on");b.setAttribute("aria-expanded","true");kitPopOpen(p,b,2)}
window.infoHide=hide;
document.addEventListener("mouseover",function(ev){var b=ibOf(ev.target);
if(b){if(cur!==b)show(b,"hover");return}
if(cur&&mode==="hover"&&!(ev.target.closest&&ev.target.closest(".infop")))hide()});
document.addEventListener("click",function(ev){var b=ibOf(ev.target);
if(b){ev.preventDefault();if(cur===b&&mode==="pin")hide();else show(b,"pin");return}
if(cur&&!(ev.target.closest&&ev.target.closest(".infop")))hide()});
/* Escape that closes a popover is used up, so it does not also close the view behind it. */
document.addEventListener("keydown",function(ev){if(ev.key==="Escape"){if(cur){var b=cur;hide();ev.preventDefault();if(b.focus)b.focus()}return}
var b=ibOf(ev.target);if(b&&(ev.key==="Enter"||ev.key===" ")){ev.preventDefault();if(cur===b&&mode==="pin")hide();else show(b,"pin")}});
document.addEventListener("focusin",function(ev){var b=ibOf(ev.target);if(b){if(!cur||cur!==b)show(b,"focus")}});
document.addEventListener("focusout",function(ev){var b=ibOf(ev.target);if(b&&cur===b&&mode==="focus")hide()});
window.addEventListener("scroll",hide,{passive:true});window.addEventListener("resize",hide)})();


/* hk carries a view's state to the page: sel[group] selects a tab, cur[group] is the selected tab, onTab(group, tab)
   reports a tab the user picked, and the research view is reached through showView and rvCur. */
function initTabs(g,hk){var tl=null,panels=[];
for(var c=g.firstElementChild;c;c=c.nextElementSibling){var r=c.getAttribute("role");if(r==="tablist")tl=c;else if(r==="tabpanel")panels.push(c)}
if(!tl)return;var tabs=tl.querySelectorAll("[role=tab]");if(!tabs.length)return;tl.hidden=false;
var gid=g.getAttribute("data-tabgroup"),rem=g.getAttribute("data-remember");
function names(){var a=[];for(var i=0;i<tabs.length;i++)a.push(tabs[i].getAttribute("data-tab"));return a}
function sel(n,focus,save){if(names().indexOf(n)<0)n=tabs[0].getAttribute("data-tab");
for(var i=0;i<tabs.length;i++){var on=tabs[i].getAttribute("data-tab")===n;tabs[i].setAttribute("aria-selected",on?"true":"false");tabs[i].tabIndex=on?0:-1;if(on&&focus)tabs[i].focus()}
for(var j=0;j<panels.length;j++)panels[j].hidden=panels[j].getAttribute("data-panel")!==n;
var inf=tl.querySelectorAll("[data-infofor]");for(var q=0;q<inf.length;q++)inf[q].hidden=inf[q].getAttribute("data-infofor")!==n;if(window.infoHide)window.infoHide();
if(save&&rem)lsSet(rem,n);
hk.cur[gid]=n;if(save&&hk.onTab)hk.onTab(gid,n);
if(hk.mmScroll)hk.mmScroll();return n}
sel((rem&&lsGet(rem))||g.getAttribute("data-default")||tabs[0].getAttribute("data-tab"),false,false);hk.sel[gid]=sel;
for(var k=0;k<tabs.length;k++){(function(t){t.addEventListener("click",function(){sel(t.getAttribute("data-tab"),false,true)});
t.addEventListener("keydown",function(ev){var a=names(),i=a.indexOf(t.getAttribute("data-tab")),d=0;
if(ev.key==="ArrowRight")d=1;else if(ev.key==="ArrowLeft")d=-1;else if(ev.key==="Home")d=-i;else if(ev.key==="End")d=a.length-1-i;else return;
ev.preventDefault();sel(a[(i+d+a.length)%a.length],true,true)})})(tabs[k])}}

/* Only the maps inside .svgwrap turn and zoom; the legend's samples share their class and keep their own size. */
function initTrail(box,sig,hk){var svs=box.querySelectorAll(".svgwrap svg.mm"),wrap=box.querySelector(".svgwrap"),zl=box.querySelector(".zl"),zi=box.querySelector("[data-z=in]"),zo=box.querySelector("[data-z=out]"),zr=box.querySelector("[data-z=reset]"),fb=box.querySelector("[data-fs]"),ob=box.querySelector("[data-ob]"),pop=box.querySelector("#mmpop");
var z=1,base=[],ori="lr",scrolled=false,cur=null,pinned=false;
for(var si=0;si<svs.length;si++)base.push([parseFloat(svs[si].getAttribute("width")),parseFloat(svs[si].getAttribute("height"))]);
function zoom(v){z=Math.max(0.3,Math.min(3,Math.round(v*100)/100));
for(var i=0;i<svs.length;i++){svs[i].setAttribute("width",Math.round(base[i][0]*z));svs[i].setAttribute("height",Math.round(base[i][1]*z))}
if(zl)zl.textContent=Math.round(z*100)+"%";if(zi)zi.disabled=z>=3;if(zo)zo.disabled=z<=0.3}
if(zi)zi.addEventListener("click",function(){zoom(z+0.25)});if(zo)zo.addEventListener("click",function(){zoom(z-0.25)});if(zr)zr.addEventListener("click",function(){zoom(1)});
function scrollEnd(){if(!wrap||!wrap.clientWidth)return;if(ori==="lr"){wrap.scrollLeft=wrap.scrollWidth;wrap.scrollTop=0}else{wrap.scrollTop=wrap.scrollHeight;wrap.scrollLeft=0}scrolled=true}
hk.mmScroll=function(){if(!scrolled)scrollEnd()};
function applyO(save){for(var i=0;i<svs.length;i++){if(svs[i].getAttribute("data-o")===ori)svs[i].classList.remove("mmh");else svs[i].classList.add("mmh")}
if(ob){ob.hidden=false;ob.textContent=kitT(ori==="lr"?"top to bottom":"left to right")}
if(save)lsSet("trail-mm-orient",ori);hideP();scrollEnd()}
if(lsGet("trail-mm-orient")==="tb")ori="tb";
if(ob)ob.addEventListener("click",function(){ori=ori==="lr"?"tb":"lr";scrolled=false;applyO(true)});
function showP(t){var src=document.getElementById(t.getAttribute("data-p"));if(!src||!pop)return;pop.innerHTML=src.innerHTML;
var tm=pop.querySelectorAll("time[data-ts]");for(var i=0;i<tm.length;i++){var r=rel(tm[i].getAttribute("data-ts"),tm[i].getAttribute("data-day"));if(r)tm[i].textContent=r}
pop.style.display="block";var rc=t.getBoundingClientRect(),w=pop.offsetWidth,h=pop.offsetHeight,vw=window.innerWidth,vh=window.innerHeight;
var l=Math.max(8,Math.min(rc.left,vw-w-8)),tp=rc.bottom+6;if(tp+h>vh-8){tp=rc.top-h-6;if(tp<8)tp=Math.max(8,Math.min(vh-h-8,rc.top))}
pop.style.left=l+"px";pop.style.top=tp+"px";cur=t}
function hideP(){if(pop)pop.style.display="none";cur=null;pinned=false}
function pt(ev){return ev.target&&ev.target.closest?ev.target.closest("[data-p]"):null}
box.addEventListener("mouseover",function(ev){if(pinned)return;var t=pt(ev);if(t){if(t!==cur)showP(t)}else hideP()});
box.addEventListener("mouseleave",function(){if(!pinned)hideP()});
box.addEventListener("focusin",function(ev){var t=pt(ev);if(t&&!pinned)showP(t)});
box.addEventListener("focusout",function(){if(!pinned)hideP()});
box.addEventListener("click",function(ev){var t=pt(ev);if(!t){hideP();return}if(pinned&&cur===t){hideP();return}showP(t);pinned=true});
if(wrap)wrap.addEventListener("scroll",hideP);
/* A pan must not also open the node where the pointer is released. */
var drag=null,moved=false;
if(wrap){wrap.addEventListener("pointerdown",function(ev){if(ev.button!==0)return;drag={x:ev.clientX,y:ev.clientY,l:wrap.scrollLeft,t:wrap.scrollTop};moved=false;wrap.classList.add("grabbing")});
wrap.addEventListener("pointermove",function(ev){if(!drag)return;var dx=ev.clientX-drag.x,dy=ev.clientY-drag.y;if(!moved&&Math.abs(dx)+Math.abs(dy)<5)return;
if(!moved){moved=true;try{wrap.setPointerCapture(ev.pointerId)}catch(x){}hideP()}wrap.scrollLeft=drag.l-dx;wrap.scrollTop=drag.t-dy});
function endDrag(){drag=null;wrap.classList.remove("grabbing")}wrap.addEventListener("pointerup",endDrag);wrap.addEventListener("pointercancel",endDrag);
wrap.addEventListener("click",function(ev){if(moved){ev.stopPropagation();ev.preventDefault();moved=false}},true);
wrap.addEventListener("wheel",function(ev){if(ev.shiftKey)return;ev.preventDefault();var r=wrap.getBoundingClientRect(),fx=(ev.clientX-r.left+wrap.scrollLeft)/z,fy=(ev.clientY-r.top+wrap.scrollTop)/z;
zoom(z*(ev.deltaY<0?1.15:1/1.15));wrap.scrollLeft=fx*z-(ev.clientX-r.left);wrap.scrollTop=fy*z-(ev.clientY-r.top)},{passive:false});
wrap.addEventListener("keydown",function(ev){if(ev.target!==wrap)return;var st=60,k=ev.key;
if(k==="ArrowLeft")wrap.scrollLeft-=st;else if(k==="ArrowRight")wrap.scrollLeft+=st;else if(k==="ArrowUp")wrap.scrollTop-=st;else if(k==="ArrowDown")wrap.scrollTop+=st;
else if(k==="+"||k==="=")zoom(z+0.25);else if(k==="-")zoom(z-0.25);else return;ev.preventDefault()})}
listen(document,"keydown",function(ev){if(ev.key==="Escape")hideP()},sig);
function nat(){return document.fullscreenElement||document.webkitFullscreenElement}
function lab(){var on=box.classList.contains("fs");if(fb){fb.textContent=kitT(on?"close":"full screen");fb.setAttribute("aria-pressed",on?"true":"false")}}
function openFs(){box.classList.add("fs");var rq=box.requestFullscreen||box.webkitRequestFullscreen;
if(rq){try{var p=rq.call(box);if(p&&p.catch)p.catch(function(){box.classList.add("fx");lab()})}catch(x){box.classList.add("fx")}}else box.classList.add("fx");lab()}
function closeFs(){if(nat()){try{(document.exitFullscreen||document.webkitExitFullscreen).call(document)}catch(x){}}
box.classList.remove("fs");box.classList.remove("fx");lab()}
if(fb)fb.addEventListener("click",function(){if(box.classList.contains("fs"))closeFs();else openFs()});
function fsch(){if(!nat()&&!box.classList.contains("fx")){box.classList.remove("fs");lab()}}
listen(document,"fullscreenchange",fsch,sig);listen(document,"webkitfullscreenchange",fsch,sig);
listen(document,"keydown",function(ev){if(ev.key==="Escape"&&box.classList.contains("fx"))closeFs()},sig);
zoom(1);applyO(false)}

/* The page's search folding (kitFold) when it is there, so a filter matches letter variants as the search does. */
function fold(s){return window.kitFold?window.kitFold(s):String(s||"").toLowerCase()}
/* Rows inside a grouping that is not shown (data-gm) take no part in the count. */
function initFilter(f){
var q=f.querySelector("input[data-q]"),chips=f.querySelectorAll("[data-tag]"),all=f.querySelectorAll("[data-card]"),cnt=f.querySelector(".fcount"),none=f.querySelector(".fnone"),on={},txt=[];
for(var i=0;i<all.length;i++)txt.push(fold(all[i].textContent));
function any(){for(var t in on)if(on[t])return true;return false}
function run(){var s=q?fold(q.value).trim():"",words=s?s.split(/\s+/):[],n=0,tot=0;
var now=f.querySelectorAll("[data-card]");if(now.length!==all.length){all=now;txt=[];for(var a=0;a<all.length;a++)txt.push(fold(all[a].textContent))}
for(var i=0;i<all.length;i++){var gm=all[i].closest("[data-gm]");if(gm&&gm.hidden)continue;tot++;var ok=true;
for(var w=0;w<words.length;w++){if(txt[i].indexOf(words[w])<0){ok=false;break}}
if(ok){var tg="|"+(all[i].getAttribute("data-tags")||"")+"|";for(var t in on){if(on[t]&&tg.indexOf("|"+t+"|")<0){ok=false;break}}}
all[i].hidden=!ok;if(ok)n++}
var gh=f.querySelectorAll("tr.gh");for(var g=0;g<gh.length;g++){var tb=gh[g].parentNode;gh[g].hidden=!tb.querySelector("tr[data-card]:not([hidden])")}
if(cnt)cnt.textContent=(s||any())?kitT("n of m shown",{n:kitNum(n),m:kitNum(tot)}):"";if(none)none.hidden=n>0}
f.kitRun=run;
if(q)q.addEventListener("input",run);
/* With data-one the chips are alternatives, such as task states: choosing one clears the others, and the chosen one
   stays chosen, so a list such as a plan's tasks always shows one state. */
var one=f.hasAttribute("data-one");
function pick(b){var t=b.getAttribute("data-tag"),v=one?true:!on[t];
if(one){on={};for(var k=0;k<chips.length;k++)chips[k].setAttribute("aria-pressed","false")}
on[t]=v;b.setAttribute("aria-pressed",v?"true":"false");
/* A tag chosen from More tags joins the visible chips, so every chosen tag stays in view. */
var more=b.closest?b.closest(".moretags"):null;if(v&&more)more.parentNode.insertBefore(b,more);run()}
for(var c=0;c<chips.length;c++){if(chips[c].getAttribute("aria-pressed")==="true")on[chips[c].getAttribute("data-tag")]=true;
chips[c].addEventListener("click",function(){pick(this)})}
/* Show one row the filter hides, for a search result or a task the page points at: an open task among all open ones,
   any other row under its own chip, and no text filter. */
f.kitReveal=function(row){if(q)q.value="";var tg="|"+(row.getAttribute("data-tags")||"")+"|",b=null;
for(var i=0;i<chips.length;i++){var t=chips[i].getAttribute("data-tag");if(tg.indexOf("|"+t+"|")>=0&&(!b||t==="open"))b=chips[i]}
if(one&&b){b.disabled=false;pick(b)}else{on={};for(var j=0;j<chips.length;j++)chips[j].setAttribute("aria-pressed","false");run()}};
if(any())run()}

/* A table with data-sortable sorts by the column whose heading is selected: once ascending, again descending. A row
   keeps its details row under it. Cells sort by their data-v value when they have one, else by their text. */
var collate=window.Intl&&Intl.Collator?new Intl.Collator(kitLang(),{numeric:true,sensitivity:"base"}):{compare:function(x,y){return String(x).localeCompare(String(y))}};
function initSort(t){var head=t.tHead,body=t.tBodies[0];if(!head||!body)return;var ths=head.rows[0].cells;
function val(tr,i){var c=tr.cells[i];if(!c)return"";var v=c.getAttribute("data-v");if(v!==null)return/^-?\d+(\.\d+)?$/.test(v)?parseFloat(v):v;return c.textContent.trim()}
for(var i=0;i<ths.length;i++)(function(th,i){var b=th.querySelector("button[data-sort]");if(!b)return;b.addEventListener("click",function(){
var dir=th.getAttribute("aria-sort")==="ascending"?"descending":"ascending",pairs=[],r=body.firstElementChild;
while(r){var nx=r.nextElementSibling,d=nx&&nx.classList.contains("xd")?nx:null;pairs.push([r,d]);r=d?d.nextElementSibling:nx}
pairs.sort(function(a,z){var x=val(a[0],i),y=val(z[0],i),c=typeof x==="number"&&typeof y==="number"?x-y:collate.compare(String(x),String(y));return dir==="descending"?-c:c});
for(var p=0;p<pairs.length;p++){body.appendChild(pairs[p][0]);if(pairs[p][1])body.appendChild(pairs[p][1])}
for(var j=0;j<ths.length;j++)if(ths[j].hasAttribute("aria-sort"))ths[j].setAttribute("aria-sort",ths[j]===th?dir:"none")})})(ths[i],i)}
window.kitInitFilter=function(f){initFilter(f);var t=f.querySelector("table[data-sortable]");if(t)initSort(t)};

function toggleRow(tr,on){var d=tr.nextElementSibling;if(!d||!d.classList.contains("xd"))return;if(on===undefined)on=d.hidden;d.hidden=!on;
var b=tr.querySelector("button.xt");if(b)b.setAttribute("aria-expanded",on?"true":"false")}
window.kitToggleRow=toggleRow;

/* A question answered: its note says so and its controls stop, so the same answer is never sent twice. Served by
   trail.py serve, Undo answer stays usable to take the answer back. */
function answered(card,choice){card.classList.add("answered");var d=card.querySelector("[data-adone]");
if(d&&choice!==null){d.textContent=kitT("answered in hub",{choice:choice||kitT("your comment")});d.hidden=false}
var bs=card.querySelectorAll("button,textarea.acomment");for(var i=0;i<bs.length;i++)bs[i].disabled=true;
var u=card.querySelector("[data-undo-answer]"),svc=window.kitService;if(u&&svc&&svc.live){u.hidden=false;u.disabled=false}}
window.kitAnswered=answered;
function reopen(card){card.classList.remove("answered");var d=card.querySelector("[data-adone]");if(d){d.textContent="";d.hidden=true}
var bs=card.querySelectorAll("button,textarea.acomment");for(var i=0;i<bs.length;i++){bs[i].disabled=false;if(bs[i].hasAttribute("data-option-letter"))bs[i].setAttribute("aria-pressed","false")}
var u=card.querySelector("[data-undo-answer]");if(u)u.hidden=true;if(card.kitReady)card.kitReady()}
window.kitReopen=reopen;
function badgeBy(pk,d){var t=pk?pk.querySelector('[data-tab="questions"]'):null;if(!t)return;var b=t.querySelector(".obadge");
if(!b){b=document.createElement("span");b.className="obadge";var c=t.querySelector(".cnt");if(c)c.hidden=true;t.appendChild(document.createTextNode(" "));t.appendChild(b)}
var n=Math.max(0,(parseInt(b.textContent,10)||0)+d);b.textContent=String(n);b.hidden=n<1}

/* A saved copy disables answer controls because only the local service can write project records. */
function initDraft(card){
var options=card.querySelectorAll("[data-option-letter]"),comment=card.querySelector(".acomment"),
save=card.querySelector("[data-save-answer]"),undo=card.querySelector("[data-undo-answer]"),status=card.querySelector(".asnote"),
svc=window.kitService,live=!!(svc&&svc.live);
if(live){var help=document.createElement("p");help.className="ahelp";help.textContent=kitT(options.length?"answer how live":"answer how live text");comment.parentNode.insertBefore(help,comment)}
save.hidden=!live||options.length>0;
function ready(){if(save)save.disabled=!live||!comment.value.trim()}
card.kitReady=ready;
if(!live){comment.disabled=true;for(var k=0;k<options.length;k++)options[k].disabled=true}
function submit(letter){var pk=card.closest("[data-pkey]");status.textContent=kitT("saving");
for(var i=0;i<options.length;i++)options[i].disabled=true;
svc.project({kind:"answer",project:pk?pk.getAttribute("data-pkey"):"",choice:letter,comment:comment.value.trim(),
question:{src:card.getAttribute("data-src"),line:card.getAttribute("data-line"),n:card.getAttribute("data-n"),lead:card.getAttribute("data-lead")}})
.then(function(r){if(r.ok){var a=(r.body.info||{}).answer||{};answered(card,a.choice);status.textContent=kitT("answer saved");
if(window.kitMarkHome)window.kitMarkHome(card.getAttribute("data-akey"),a.choice);badgeBy(pk,-1)}
else{for(var i=0;i<options.length;i++)options[i].disabled=false;status.textContent=svc.err(r.body)}})}
if(undo)undo.addEventListener("click",function(){var pk=card.closest("[data-pkey]");status.textContent=kitT("saving");undo.disabled=true;
svc.project({kind:"undo",project:pk?pk.getAttribute("data-pkey"):"",akey:card.getAttribute("data-akey")}).then(function(r){
if(!r.ok){undo.disabled=false;status.textContent=svc.err(r.body);return}var u=(r.body.info||{}).undo||{};reopen(card);
status.textContent=kitT(u.how==="removed"?"undo removed":"undo withdrawn");if(window.kitUnmarkHome)window.kitUnmarkHome(card.getAttribute("data-akey"));badgeBy(pk,1)})});
for(var i=0;i<options.length;i++)(function(option){option.addEventListener("click",function(){if(!live)return;
for(var j=0;j<options.length;j++)options[j].setAttribute("aria-pressed",String(options[j]===option));submit(option.getAttribute("data-option-letter"))})})(options[i]);
comment.addEventListener("input",ready);
if(save)save.addEventListener("click",function(){if(comment.value.trim())submit("")});
ready();if(card.classList.contains("answered"))answered(card,null)}

/* A page served by the hub's service cannot open file links, so they go through the service, which serves only files
   inside a registered project's folder. Opened as a file, the page uses the file link itself. */
function svcLive(){return!!(window.kitService&&window.kitService.live)}
function fileLink(u){if(!svcLive()||!/^file:/i.test(u||""))return u;try{return"/files"+new URL(u).pathname}catch(x){return u}}
window.kitFileLink=fileLink;
function initArtifacts(scope,sig){var af=scope.querySelector("[data-afilter]");if(!af)return;
var q=af.querySelector("input[data-q]"),chips=af.querySelectorAll("button[data-atag]"),cards=af.querySelectorAll("[data-acard]"),cnt=af.querySelector(".fcount"),none=af.querySelector(".fnone"),cur="",txt=[];
for(var i=0;i<cards.length;i++)txt.push(fold(cards[i].textContent));
function run(){var s=q?fold(q.value).trim():"",words=s?s.split(/\s+/):[],n=0,now=af.querySelectorAll("[data-acard]");
if(now.length!==cards.length){cards=now;txt=[];for(var a=0;a<cards.length;a++)txt.push(fold(cards[a].textContent))}
for(var i=0;i<cards.length;i++){var ok=!cur||cards[i].getAttribute("data-type")===cur;
for(var w=0;ok&&w<words.length;w++){if(txt[i].indexOf(words[w])<0)ok=false}
cards[i].hidden=!ok;if(ok)n++}
if(cnt)cnt.textContent=(s||cur)?kitT("n of m shown",{n:kitNum(n),m:kitNum(cards.length)}):"";if(none)none.hidden=n>0}
af.kitRun=run;if(q)q.addEventListener("input",run);
for(var c=0;c<chips.length;c++)(function(b){b.addEventListener("click",function(){var t=b.getAttribute("data-atag"),was=cur===t;cur=was?"":t;
for(var k=0;k<chips.length;k++)chips[k].setAttribute("aria-pressed",chips[k]===b&&!was?"true":"false");run()})})(chips[c]);
var v=scope.querySelector("#aviewer");if(!v)return;
var vb=v.querySelector(".avbody"),vt=v.querySelector(".avt"),vo=v.querySelector(".avopen"),vf=v.querySelector("[data-avfs]"),vc=v.querySelector("[data-avclose]");
function nat(){return document.fullscreenElement||document.webkitFullscreenElement}
function flab(){if(vf)vf.textContent=kitT(nat()===v?"exit full screen":"full screen")}
function closeV(){if(nat()===v){try{(document.exitFullscreen||document.webkitExitFullscreen).call(document)}catch(x){}}
v.hidden=true;vb.textContent="";flab()}
function openV(card){var kind=card.getAttribute("data-kind"),name=card.getAttribute("data-name"),el;
vt.textContent=name;vb.textContent="";vo.href=fileLink(card.getAttribute("data-open"));
if(kind==="img"){el=document.createElement("img");el.src=fileLink(card.getAttribute("data-src"));el.alt=name}
/* Every preview frame is sandboxed: a page from the project shows, but its scripts never run. */
else{el=document.createElement("iframe");el.setAttribute("sandbox","");el.title=name;el.src=fileLink(card.getAttribute("data-src"))}
vb.appendChild(el);v.hidden=false;vc.focus()}
if(svcLive())af.querySelectorAll("a[data-open-file]").forEach(function(a){a.href=fileLink(a.getAttribute("href"))});
af.addEventListener("click",function(ev){var b=ev.target.closest?ev.target.closest("button[data-preview]"):null;if(!b)return;
var card=b.closest("[data-acard]");if(card)openV(card)});
vc.addEventListener("click",closeV);
if(vf)vf.addEventListener("click",function(){if(nat()===v){try{(document.exitFullscreen||document.webkitExitFullscreen).call(document)}catch(x){}}
else{var rq=v.requestFullscreen||v.webkitRequestFullscreen;if(rq){try{var p=rq.call(v);if(p&&p.catch)p.catch(function(){})}catch(x){}}}});
listen(document,"fullscreenchange",flab,sig);listen(document,"webkitfullscreenchange",flab,sig);
listen(document,"keydown",function(ev){if(ev.key==="Escape"&&!v.hidden&&!nat())closeV()},sig)}

/* The work ledger's log: a row shows when it matches every chosen plan, task, agent and role. The task list narrows to
   the tasks of the chosen plan, and a chosen task outside that plan is let go. */
function initLedger(f){var sel=f.querySelectorAll("select[data-lf]"),cnt=f.querySelector(".fcount"),none=f.querySelector(".fnone");
function pick(k){var s=f.querySelector('select[data-lf="'+k+'"]');return s?s.value:""}
function run(){var p=pick("plan"),ts=f.querySelector('select[data-lf="task"]'),rows=f.querySelectorAll("tr[data-lrow]"),i;
if(ts){for(i=1;i<ts.options.length;i++)ts.options[i].hidden=!!p&&ts.options[i].getAttribute("data-plan")!==p;
if(ts.selectedIndex>0&&ts.options[ts.selectedIndex].hidden)ts.value=""}
var t=pick("task"),w=pick("who"),r=pick("role"),n=0;
for(i=0;i<rows.length;i++){var x=rows[i],ok=(!p||x.getAttribute("data-lplan")===p)&&(!t||x.getAttribute("data-ltask")===t)&&(!w||x.getAttribute("data-lwho")===w)&&(!r||x.getAttribute("data-lrole")===r);
x.hidden=!ok;if(ok)n++}
if(cnt)cnt.textContent=(p||t||w||r)?kitT("n of m shown",{n:kitNum(n),m:kitNum(rows.length)}):"";if(none)none.hidden=n>0}
f.kitRun=run;for(var i=0;i<sel.length;i++)sel[i].addEventListener("change",run)}

/* A table box that scrolls inside its card is marked more-below while rows wait under its foot, and the stylesheet
   fades its last visible row. A box in a hidden tab measures nothing until shown, so a change of its size counts too. */
function scrollCues(scope,sig){var bs=scope.querySelectorAll(".scroll,.twrap");if(!bs.length)return;
function mark(b){b.classList.toggle("more-below",b.scrollHeight-b.clientHeight-b.scrollTop>1)}
/* The table inside is watched as well: a filter that hides rows changes it, not the box. */
var ro=window.ResizeObserver?new ResizeObserver(function(es){for(var i=0;i<es.length;i++)mark(es[i].target.closest(".scroll,.twrap"))}):null;
for(var i=0;i<bs.length;i++)(function(b){b.addEventListener("scroll",function(){mark(b)},{passive:true});
if(ro){ro.observe(b);if(b.firstElementChild)ro.observe(b.firstElementChild)}mark(b)})(bs[i]);
if(ro&&sig)sig.addEventListener("abort",function(){ro.disconnect()})}
window.kitScrollCues=scrollCues;
function times(scope){var els=scope.querySelectorAll("time[data-ts],tspan[data-ts]");
for(var i=0;i<els.length;i++){var r=rel(els[i].getAttribute("data-ts"),els[i].getAttribute("data-day"));if(r&&els[i].textContent!==r)els[i].textContent=r;var dd=els[i].getAttribute("data-day"),tt=dd?new Date(+dd.slice(0,4),+dd.slice(5,7)-1,+dd.slice(8,10)):new Date(Date.parse(els[i].getAttribute("data-ts")));if(!isNaN(tt))els[i].title=kitLongDate(tt)}}
function fileLinks(scope){if(!svcLive())return;var fl=scope.querySelectorAll('img[src^="file:"],a[href^="file:"]');for(var i=0;i<fl.length;i++){var at=fl[i].tagName==="IMG"?"src":"href";fl[i].setAttribute(at,fileLink(fl[i].getAttribute(at)))}}
window.kitInit=function(scope,sig,hk){
var i;times(scope);
listen(scope,"click",function(ev){var tr=ev.target.closest?ev.target.closest("tr.xm"):null;if(!tr||!scope.contains(tr))return;
if(ev.target.closest("a")||(ev.target.closest("button")&&!ev.target.closest("button.xt")))return;toggleRow(tr)},sig);
var b=scope.querySelector("#toggle-all");
if(b){b.hidden=false;b.addEventListener("click",function(){var ds=scope.querySelectorAll("details.sess");var open=b.getAttribute("data-open")!=="1";
for(var i=0;i<ds.length;i++)ds[i].open=open;b.setAttribute("data-open",open?"1":"0");b.textContent=kitT(open?"collapse all":"expand all")})}
var groups=scope.querySelectorAll("[data-tabgroup]");for(i=0;i<groups.length;i++)initTabs(groups[i],hk);
var dgc=scope.querySelector("[data-dgctl]");
if(dgc){var dgm=scope.querySelectorAll("[data-gm]"),dgb=dgc.querySelectorAll("button[data-g]");
var setG=function(m,save){var ok=false,i;for(i=0;i<dgb.length;i++)if(dgb[i].getAttribute("data-g")===m)ok=true;if(!ok)m="epic";
for(i=0;i<dgb.length;i++)dgb[i].setAttribute("aria-pressed",dgb[i].getAttribute("data-g")===m?"true":"false");
for(i=0;i<dgm.length;i++)dgm[i].hidden=dgm[i].getAttribute("data-gm")!==m;
if(save)lsSet("dec-group",m);var fq=dgc.closest("[data-filter]");if(fq&&fq.kitRun)fq.kitRun()};
for(i=0;i<dgb.length;i++)(function(b){b.addEventListener("click",function(){setG(b.getAttribute("data-g"),true)})})(dgb[i]);
setG(lsGet("dec-group")||"epic",false)}
var box=scope.querySelector("#trailbox");if(box)initTrail(box,sig,hk);
var fl=scope.querySelectorAll("[data-filter]");for(i=0;i<fl.length;i++)initFilter(fl[i]);
var lfs=scope.querySelectorAll("[data-lfilter]");for(i=0;i<lfs.length;i++)initLedger(lfs[i]);
var sts=scope.querySelectorAll("table[data-sortable]");for(i=0;i<sts.length;i++)initSort(sts[i]);
var rvs=scope.querySelectorAll(".rview"),rl=scope.querySelector("#research-list");
for(i=0;i<rvs.length;i++)rvs[i].hidden=true;
hk.showView=function(slug){var found=null;for(var i=0;i<rvs.length;i++){var on=!!slug&&rvs[i].getAttribute("data-slug")===slug;rvs[i].hidden=!on;if(on)found=rvs[i]}
if(rl)rl.hidden=!!found;hk.rvCur=found?slug:null;if(found){var tp=scope.querySelector("#proj-tab-research");if(tp&&tp.scrollIntoView)tp.scrollIntoView()}};
var backs=scope.querySelectorAll("a.rback");for(i=0;i<backs.length;i++)backs[i].addEventListener("click",function(ev){ev.preventDefault();hk.showView(null);if(hk.onResearchBack)hk.onResearchBack()});
var drafts=scope.querySelectorAll("[data-answer-draft]");for(i=0;i<drafts.length;i++)initDraft(drafts[i]);
/* Images and links to project files inside records (research documents, for example) go through the service too. */
fileLinks(scope);
initArtifacts(scope,sig);scrollCues(scope,sig)};
/* After the live refresh merged fresh records into a view: its times, filters and sums are worked out again, and the
   question cards and file links that arrived are made live like the ones the view opened with. */
window.kitRefresh=function(scope,added){times(scope);
for(var i=0;i<added.length;i++){var n=added[i];if(n.nodeType!==1||!scope.contains(n))continue;
var ds=n.matches("[data-answer-draft]")?[n]:n.querySelectorAll("[data-answer-draft]");for(var j=0;j<ds.length;j++)initDraft(ds[j]);
if(n.parentNode)fileLinks(n.parentNode)}
var fs=scope.querySelectorAll("[data-filter],[data-lfilter],[data-afilter]");for(i=0;i<fs.length;i++)if(fs[i].kitRun)fs[i].kitRun();
if(scope.kitFill)scope.kitFill()};
})();
