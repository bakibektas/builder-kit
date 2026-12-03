/* ABOUTME: The kit hub's home view: the totals, the project table, the questions waiting and the token chart.
   ABOUTME: Sums every figure again for the time window on screen and draws the chart. */
(function(){
var H=kitJSON("kit-home")||{series:[],p:{},window:30,sort:"last active",columns:[],show:"active"};
var table=document.getElementById("ptable"),body=table?table.tBodies[0]:null,chart=document.getElementById("kit-chart"),asTable=false,win=kitWinParse(H.window)||30;
var sortKey=kitLs("kit-sort")||H.sort,sortDir=kitLs("kit-sort-dir")||"",markCtl=null,cols=null,showing=H.show;
var DESC={"waiting":1,"tasks":1,"decisions":1,"lessons":1,"tokens":1,"last active":1},MAP={decisions:"d",lessons:"l",tokens:"t"};
function today(){return kitDayStr(new Date())}
function pmap(key,m){var p=(H.p||{})[key];return p&&p[m]||{}}
/* Project names sort in the order of the page's language, with numbers in a name compared as numbers. */
var names=window.Intl&&Intl.Collator?new Intl.Collator(kitLang(),{numeric:true,sensitivity:"base"}):{compare:function(x,y){return x.localeCompare(y)}};
function rowVal(tr,k){if(k==="project")return tr.getAttribute("data-v-project")||"";
if(MAP[k])return kitWinSum(pmap(tr.getAttribute("data-key"),MAP[k]),win,today());return parseFloat(tr.getAttribute("data-v-"+k.replace(" ","-")))||0}
function sortRows(k,dir,save){if(!body)return;sortKey=k;sortDir=dir||(DESC[k]?"descending":"ascending");
var rs=[].slice.call(body.rows);rs.sort(function(a,b){var x=rowVal(a,k),y=rowVal(b,k),c=typeof x==="string"?names.compare(x,y):x-y;
if(sortDir==="descending")c=-c;return c||rowVal(b,"last active")-rowVal(a,"last active")});
for(var i=0;i<rs.length;i++)body.appendChild(rs[i]);cap();
var ths=table.tHead.rows[0].cells;for(var j=0;j<ths.length;j++){var b=ths[j].querySelector("button[data-sort]");if(b)ths[j].setAttribute("aria-sort",b.getAttribute("data-sort")===k?sortDir:"none")}
if(save){kitLs("kit-sort",k);kitLs("kit-sort-dir",sortDir)}}
function fill(scope,keys){var t=today(),els=scope.querySelectorAll("[data-wsum]");
for(var i=0;i<els.length;i++){var m=els[i].getAttribute("data-wsum"),tr=els[i].closest("tr[data-key]"),list=tr?[tr.getAttribute("data-key")]:keys,v=0;
for(var j=0;j<list.length;j++)v+=kitWinSum(pmap(list[j],m),win,t);
els[i].textContent=m==="t"?kitTok(v):kitNum(v);if(m==="t")els[i].title=kitT("n tokens",{n:kitNum(v)});
if(!els[i].classList.contains("fnum"))els[i].classList.toggle("zero",!v);var wf=els[i].closest(".fwin");if(wf)wf.hidden=!v}
var ls=scope.querySelectorAll("[data-wlabel]");for(var k=0;k<ls.length;k++)ls[k].textContent=kitWinLabel(win)}
function setWindow(n){n=kitWinParse(n);if(!n)return;win=n;fill(document.getElementById("home"),Object.keys(H.p||{}));
drawChart();if(MAP[sortKey])sortRows(sortKey,sortDir,false);if(markCtl)markCtl()}
function setColumns(list){if(!table)return;cols=list;var all=["now","waiting","tasks","decisions","lessons","tokens","last active","assistants"];
for(var i=0;i<all.length;i++){var on=list.indexOf(all[i])>=0,cs=table.querySelectorAll(".c-"+all[i].replace(" ","-"));for(var j=0;j<cs.length;j++)cs[j].hidden=!on}emptyCols()}
/* A column with nothing in any listed project, such as Assistants before any assistant's log is read, takes no room,
   so the columns that do say something have it. It is marked apart from hidden, which records the person's choice. */
function emptyCols(){if(!body||!table.tHead)return;var ths=table.tHead.rows[0].cells,shown=[],i,j;
for(j=0;j<body.rows.length;j++)if(body.rows[j].getAttribute("data-in")!=="0")shown.push(body.rows[j]);if(!shown.length)return;
for(i=0;i<ths.length;i++){var k=(/(?:^|\s)(c-[a-z-]+)/.exec(ths[i].className)||[])[1];if(!k||k==="c-project")continue;var empty=true;
for(j=0;j<shown.length;j++){var c=shown[j].querySelector("."+k);if(c&&c.textContent.trim()){empty=false;break}}
var cs=table.querySelectorAll("."+k);for(j=0;j<cs.length;j++){if(empty)cs[j].setAttribute("data-empty","");else cs[j].removeAttribute("data-empty")}}}
function setShow(v){if(!body)return;showing=v;var bs=document.querySelectorAll("[data-show]"),n=0;
for(var i=0;i<bs.length;i++)bs[i].setAttribute("aria-pressed",bs[i].getAttribute("data-show")===v?"true":"false");
for(var j=0;j<body.rows.length;j++){var on=v==="all"||body.rows[j].getAttribute("data-active")==="1";body.rows[j].setAttribute("data-in",on?"1":"0");if(on)n++}
var none=document.getElementById("ptable-none");if(none)none.hidden=n>0;cap();emptyCols()}
/* Only the first CAP listed projects show, so the table stays short; the button lists the rest. */
var CAP=8,capOff=false,pmore=document.querySelector("[data-pmore]");
function cap(){if(!body)return;var n=0;for(var i=0;i<body.rows.length;i++){var r=body.rows[i],on=r.getAttribute("data-in")!=="0";if(on)n++;r.hidden=!on||(!capOff&&n>CAP)}
if(pmore){pmore.hidden=n<=CAP;pmore.textContent=kitT(capOff?"show fewer projects":"show all projects");pmore.setAttribute("aria-expanded",capOff?"true":"false")}}
if(pmore)pmore.addEventListener("click",function(){capOff=!capOff;cap()});
/* The chart's bars: one per day, or one per week when the window holds more than WEEKS_AFTER days. */
var WEEKS_AFTER=120;
function bins(){var t=today(),first=t;for(var s=0;s<H.series.length;s++)for(var k in H.series[s].days)if(k<first)first=k;
var d=kitDayOf(win==="all"?first:kitWinStart(t,win)),end=kitDayOf(t),days=[];while(d<=end){days.push(kitDayStr(d));d.setDate(d.getDate()+1)}
var size=days.length>WEEKS_AFTER?7:1,out=[];for(var i=days.length;i>0;i-=size)out.unshift(days.slice(Math.max(0,i-size),i));
return{size:size,list:out}}
function binVal(ser,b){var t=0;for(var i=0;i<b.length;i++)t+=+ser.days[b[i]]||0;return t}
function totals(bs){var out=[];for(var i=0;i<bs.list.length;i++){var t=0;for(var s=0;s<H.series.length;s++)t+=binVal(H.series[s],bs.list[i]);out.push(t)}return out}
function binLabel(bs,b){return bs.size>1?kitT("week of",{day:kitDay(b[0],true)}):kitDay(b[0],false)}
function nice(mx){if(mx<=0)return 1;var p=Math.pow(10,Math.floor(Math.log10(mx))),f=mx/p;return(f<=1?1:f<=2?2:f<=5?5:10)*p}
function drawChart(){if(!chart)return;chart.textContent="";var bs=bins(),n=bs.list.length,ser=[];
for(var s=0;s<H.series.length;s++){for(var i=0;i<n;i++)if(binVal(H.series[s],bs.list[i])){ser.push(H.series[s]);break}}
if(!ser.length){chart.appendChild(kitEl("p","empty",kitT("no tokens window",{window:kitWinLabel(win)})));return}
var lg=kitEl("div","clegend");for(var a=0;a<ser.length;a++){var sp=kitEl("span"),dot=kitEl("i",ser[a].swatch);sp.appendChild(dot);sp.appendChild(document.createTextNode(ser[a].label));lg.appendChild(sp)}
chart.appendChild(lg);var tot=totals(bs);
if(asTable){var wrap=kitEl("div","ctable scroll"),t=kitEl("table"),hr=t.createTHead().insertRow();hr.appendChild(kitEl("th",null,kitT(bs.size>1?"week":"day")));
for(var h=0;h<ser.length;h++)hr.appendChild(kitEl("th","n",ser[h].label));hr.appendChild(kitEl("th","n",kitT("all")));var tb=t.createTBody();
for(var d=n-1;d>=0;d--){var r=tb.insertRow();r.appendChild(kitEl("td",null,binLabel(bs,bs.list[d])));for(var c=0;c<ser.length;c++)r.appendChild(kitEl("td","n",kitNum(binVal(ser[c],bs.list[d]))));r.appendChild(kitEl("td","n",kitNum(tot[d])))}
wrap.appendChild(t);chart.appendChild(wrap);return}
var W=Math.max(240,chart.clientWidth||480),Hh=parseFloat(getComputedStyle(chart).getPropertyValue("--kh-chart-height"))||85,L=40,B=20,T=6,iw=W-L,ih=Hh-B-T,top=nice(Math.max.apply(null,tot)),band=iw/n,gap=band>8?2:band>3?1:0,bw=Math.max(0.5,band-gap);
var NS="http://www.w3.org/2000/svg",svg=document.createElementNS(NS,"svg");svg.setAttribute("viewBox","0 0 "+W+" "+Hh);svg.setAttribute("role","img");
svg.setAttribute("aria-label",kitT("chart window label",{window:kitWinLabel(win)}));
function E(tag,at){var x=document.createElementNS(NS,tag);for(var k in at)x.setAttribute(k,at[k]);svg.appendChild(x);return x}
for(var g=0;g<=2;g++){var y=T+ih-ih*g/2;E("line",{"class":g?"grid":"axis",x1:L,x2:W,y1:y,y2:y});var tx=E("text",{"class":"tick",x:L-6,y:y+4,"text-anchor":"end"});tx.textContent=kitTok(top*g/2)}
for(var i2=0;i2<n;i2++){var base=T+ih,x=L+i2*band+gap/2;for(var q=0;q<ser.length;q++){var v=binVal(ser[q],bs.list[i2]);if(!v)continue;var hgt=Math.max(1,ih*v/top);base-=hgt;
E("rect",{x:x.toFixed(1),y:base.toFixed(1),width:bw.toFixed(1),height:Math.max(0.5,hgt-(q<ser.length-1?1:0)).toFixed(1),"class":ser[q].swatch})}}
var labs=[[0,"start"],[Math.floor((n-1)/2),"middle"],[n-1,"end"]];for(var l=0;l<labs.length;l++){if(l===1&&n<3)continue;var lx=L+labs[l][0]*band+band/2,t2=E("text",{"class":"tick",x:lx,y:Hh-4,"text-anchor":labs[l][1]});
t2.textContent=labs[l][0]===n-1&&bs.size===1?kitT("today"):binLabel(bs,bs.list[labs[l][0]])}
var tip=kitEl("div","ctip");tip.hidden=true;
for(var i3=0;i3<n;i3++)(function(i){var hv=E("rect",{"class":"hov",x:(L+i*band).toFixed(1),y:T,width:band.toFixed(1),height:ih,tabindex:"-1"});
function show(){var tt=kitEl("table"),tb=tt.createTBody(),r0=tb.insertRow();r0.appendChild(kitEl("td",null,binLabel(bs,bs.list[i])));r0.appendChild(kitEl("td","n",""));
for(var s=0;s<ser.length;s++){var r=tb.insertRow(),c=kitEl("td"),dd=kitEl("i","dot "+ser[s].swatch);c.appendChild(dd);c.appendChild(document.createTextNode(ser[s].label));r.appendChild(c);r.appendChild(kitEl("td","n",kitNum(binVal(ser[s],bs.list[i]))))}
var rt=tb.insertRow();rt.appendChild(kitEl("td",null,kitT("all")));rt.appendChild(kitEl("td","n",kitNum(tot[i])));tip.textContent="";tip.appendChild(tt);tip.hidden=false;
var px=(L+i*band)/W*chart.clientWidth,w=tip.offsetWidth;tip.style.left=Math.max(0,Math.min(chart.clientWidth-w,px-w/2))+"px";tip.style.top="24px"}
hv.addEventListener("mouseenter",show);hv.addEventListener("mouseleave",function(){tip.hidden=true})})(i3);
chart.appendChild(svg);chart.appendChild(tip)}
if(body){body.addEventListener("click",function(ev){if(ev.target.closest&&ev.target.closest("a"))return;var tr=ev.target.closest?ev.target.closest("tr"):null;
if(tr&&tr.getAttribute("data-key"))location.hash="#project/"+tr.getAttribute("data-key")});
var sbs=table.querySelectorAll("button[data-sort]");for(var i=0;i<sbs.length;i++)(function(b){b.addEventListener("click",function(){var k=b.getAttribute("data-sort");
sortRows(k,k===sortKey?(sortDir==="ascending"?"descending":"ascending"):"",true)})})(sbs[i])}
var shows=document.querySelectorAll("[data-show]");for(var s=0;s<shows.length;s++)(function(b){b.addEventListener("click",function(){setShow(b.getAttribute("data-show"));kitLs("kit-show",b.getAttribute("data-show"))})})(shows[s]);
var more=document.querySelector("[data-wmore]");if(more)more.addEventListener("click",function(){var l=document.querySelector(".wtable"),on=!l.classList.contains("all");l.classList.toggle("all",on);more.setAttribute("aria-expanded",on?"true":"false");more.textContent=kitT(on?"show fewer questions":"show all questions")});
var ct=document.querySelector("[data-chart-table]");if(ct)ct.addEventListener("click",function(){asTable=!asTable;ct.setAttribute("aria-pressed",asTable?"true":"false");ct.textContent=kitT(asTable?"show as chart":"show as table");drawChart()});
var rz=0;window.addEventListener("resize",function(){clearTimeout(rz);rz=setTimeout(drawChart,150)});
markCtl=kitWinCtl(document.querySelector('#home [data-wctl="home"]'),function(){return win},setWindow);
setShow(kitLs("kit-show")||H.show);fill(document.getElementById("home"),Object.keys(H.p||{}));sortRows(sortKey,sortDir,false);
window.kitHome={setWindow:setWindow,setColumns:setColumns,setShow:setShow,sort:function(k){sortRows(k,"",false)},draw:drawChart,view:H.view,
/* A project's view has its own window, starting at the default; its figures are that project's own. */
project:function(scope,key){var pw=kitWinParse(H.window)||30;
function apply(){var keep=win;win=pw;fill(scope,[key]);win=keep}
scope.kitFill=apply;kitWinCtl(scope.querySelector('[data-wctl="project"]'),function(){return pw},function(n){if(n){pw=n;apply()}});apply()},
setDefault:function(n){n=kitWinParse(n);if(n)H.window=n}};
/* Fresh data from the live refresh: the figures, the sort, the rows shown and the chart follow it, while the window,
   sort, columns and choice of projects on screen stay. */
document.addEventListener("kit-live",function(){H=kitJSON("kit-home")||H;if(cols)setColumns(cols);setShow(showing);
fill(document.getElementById("home"),Object.keys(H.p||{}));sortRows(sortKey,sortDir,false);drawChart()});
setTimeout(drawChart,0)})();
