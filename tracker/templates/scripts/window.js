/* ABOUTME: The kit hub's time window: the sums the figures show and the control that sets them.
   ABOUTME: Counts days the way hub_service.window_total does, today included. */
/*window-core*/
/* A time window of n days ends today and counts today: 7 is today and the six days before it; "all" counts every day.
   hub_service.window_total makes the same sum when the page is built. Days are counted in the viewer's calendar. */
function kitDayStr(d){function z(n){return(n<10?"0":"")+n}return d.getFullYear()+"-"+z(d.getMonth()+1)+"-"+z(d.getDate())}
function kitDayOf(s){var p=/^(\d{4})-(\d{2})-(\d{2})/.exec(s||"");return p?new Date(+p[1],+p[2]-1,+p[3]):null}
function kitWinStart(today,n){if(n==="all")return"";var d=kitDayOf(today);d.setDate(d.getDate()-(n-1));return kitDayStr(d)}
function kitWinSum(map,n,today){var s=kitWinStart(today,n),t=0;for(var k in map)if(k>=s)t+=+map[k]||0;return t}
function kitWinParse(v){v=String(v==null?"":v).trim().toLowerCase();if(v==="all")return"all";if(/^[1-9][0-9]{0,3}$/.test(v)&&+v<=3650)return +v;return null}
/*/window-core*/
function kitWinLabel(n){return n==="all"?kitT("all time"):n===1?kitT("one day window"):kitT("days window",{n:kitNum(n)})}
/* A time window control: the quick buttons, a box for any number of days and All time. get returns the window shown,
   set(n) changes it. The quick button of the window on screen is pressed; another number stays in the box. */
function kitWinCtl(box,get,set){if(!box)return null;var bs=box.querySelectorAll("[data-win]"),inp=box.querySelector("[data-wnum]");
function mark(){var w=get(),quick=w==="all"||w===7||w===30||w===90;for(var i=0;i<bs.length;i++)bs[i].setAttribute("aria-pressed",bs[i].getAttribute("data-win")===String(w)?"true":"false");
if(inp){if(document.activeElement!==inp)inp.value=quick?"":String(w);inp.classList.toggle("on",!quick)}}
for(var i=0;i<bs.length;i++)(function(b){b.addEventListener("click",function(){set(kitWinParse(b.getAttribute("data-win")));mark()})})(bs[i]);
if(inp){var take=function(){var n=kitWinParse(inp.value);inp.setCustomValidity("");if(n&&n!=="all"){set(n);inp.blur();mark()}
else if(inp.value.trim()){inp.setCustomValidity(kitT("window range"));if(inp.reportValidity)inp.reportValidity();inp.select()}else mark()};
inp.addEventListener("change",take);inp.addEventListener("keydown",function(ev){if(ev.key==="Enter"){ev.preventDefault();take()}})}
mark();return mark}
