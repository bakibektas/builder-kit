/* ABOUTME: The kit hub's link to its local service, through which every change is saved and changes on disk arrive.
   ABOUTME: Sends changes one after another, each naming the file versions the page read, and reloads on news. */
/* A saved file sends no requests. The live page includes each file's hash to guard against stale writes. */
(function(){
var live=!!document.querySelector('meta[name="kit-service"]'),st=kitJSON("kit-settings-data")||{},fresh=false;
function api(method,path,body){return fetch(path,{method:method,headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined,cache:"no-store"})
.then(function(r){return r.json().then(function(j){return{ok:r.ok,status:r.status,body:j}})},function(){return{ok:false,status:0,body:{key:"service not running"}}})}
function load(){if(!live)return Promise.resolve({ok:false,status:0,body:{}});return api("GET","/api/state").then(function(r){if(r.ok){st=r.body;fresh=true}return r})}
/* Changes go one after another, so each names the file versions the one before it left; two clicks in quick
   succession would otherwise name the same version and the second would be refused. */
var queue=Promise.resolve(),ver=null;
function send(c){return(fresh?Promise.resolve({ok:true}):load()).then(function(){return api("POST",c.kind==="feedback-images"?"/api/feedback":"/api/change",{change:c,base:st.hashes||{}})})
.then(function(r){if(r.ok){st=r.body.state;if(r.body.version)ver=r.body.version}else if(r.status===409)return load().then(function(){return r});return r})}
function change(c){var p=queue.then(function(){return send(c)});queue=p.then(function(){},function(){});return p}
/* An answer, a utility task or a view preference only adds to a file or sets one value, and the service checks the
   record itself, so a file that changed meanwhile is read again and the change tried once more. */
function project(c){return change(c).then(function(r){return r.status===409&&r.body&&r.body.file?load().then(function(){return change(c)}):r})}
function err(b){b=b||{};return b.key?kitT(b.key,b.args||{}):(b.error||kitT("not saved"))}
/* While the page is visible it asks the service every few seconds whether a file it shows changed, and on returning
   to the tab. On news it reloads in place: the address keeps the view and the scroll position comes back. It waits
   while the person types, has unsaved text or a question open, so nothing they wrote is lost. */
var EVERY=4000,timer=0,waiting=false;
function typing(a){return !!a&&(a.isContentEditable||a.tagName==="TEXTAREA"||a.tagName==="SELECT"||(a.tagName==="INPUT"&&!/^(button|submit|reset|checkbox|radio|range|color|file|image)$/i.test(a.type||"")))}
function busy(){if(typing(document.activeElement))return true;if(document.querySelector("[data-kit-ask]:not([hidden])"))return true;
var ts=document.querySelectorAll("textarea");for(var i=0;i<ts.length;i++){var t=ts[i];if(t.kitSeen!=null&&t.value!==t.kitSeen&&t.getClientRects().length)return true}return false}
function reload(){try{kitLs("kit-scroll",JSON.stringify({h:location.hash,y:Math.round(window.scrollY||0)}))}catch(x){}location.reload()}
function check(){clearTimeout(timer);timer=0;if(!live||document.visibilityState==="hidden")return Promise.resolve();
return api("GET","/api/changes").then(function(r){var v=r.ok&&r.body&&r.body.version;
if(v&&ver===null)ver=v;else if(v&&v!==ver){if(!busy()){reload();return}waiting=true}
if(document.visibilityState!=="hidden")timer=setTimeout(check,EVERY)})}
if(live){
document.addEventListener("focusin",function(ev){var t=ev.target;if(t&&t.tagName==="TEXTAREA"&&t.kitSeen==null)t.kitSeen=t.value},true);
/* News that arrived while the person typed is taken as soon as they leave the field. */
document.addEventListener("focusout",function(){if(waiting)setTimeout(function(){if(waiting&&!busy()){waiting=false;check()}},300)},true);
document.addEventListener("visibilitychange",function(){if(document.visibilityState==="visible")check();else{clearTimeout(timer);timer=0}});
check()}
window.kitService={live:live,api:api,load:load,change:change,project:project,err:err,check:check,busy:busy,state:function(){return st},fresh:function(){return fresh}};
var note=document.getElementById("kit-fileonly");if(note)note.hidden=live})();
