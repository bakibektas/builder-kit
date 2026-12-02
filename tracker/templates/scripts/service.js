/* ABOUTME: The kit hub's link to its local service, through which every change is saved.
   ABOUTME: Sends changes one after another, each naming the file versions the page read. */
/* The local service, when trail.py serve sent this page: every change goes through it. Opened as a file, live is false
   and nothing is ever sent. The state holds each file's hash as the page read it, so the service can refuse a file that
   changed since. */
(function(){
var live=!!document.querySelector('meta[name="kit-service"]'),st=kitJSON("kit-settings-data")||{},fresh=false;
function api(method,path,body){return fetch(path,{method:method,headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined,cache:"no-store"})
.then(function(r){return r.json().then(function(j){return{ok:r.ok,status:r.status,body:j}})},function(){return{ok:false,status:0,body:{key:"service not running"}}})}
function load(){if(!live)return Promise.resolve({ok:false,status:0,body:{}});return api("GET","/api/state").then(function(r){if(r.ok){st=r.body;fresh=true}return r})}
/* Changes go one after another, so each names the file versions the one before it left; two clicks in quick
   succession would otherwise name the same version and the second would be refused. */
var queue=Promise.resolve();
function send(c){return(fresh?Promise.resolve({ok:true}):load()).then(function(){return api("POST",c.kind==="feedback-images"?"/api/feedback":"/api/change",{change:c,base:st.hashes||{}})})
.then(function(r){if(r.ok)st=r.body.state;else if(r.status===409)return load().then(function(){return r});return r})}
function change(c){var p=queue.then(function(){return send(c)});queue=p.then(function(){},function(){});return p}
/* An answer, a utility task or a view preference only adds to a file or sets one value, and the service checks the
   record itself, so a file that changed meanwhile is read again and the change tried once more. */
function project(c){return change(c).then(function(r){return r.status===409&&r.body&&r.body.file?load().then(function(){return change(c)}):r})}
function err(b){b=b||{};return b.key?kitT(b.key,b.args||{}):(b.error||kitT("not saved"))}
window.kitService={live:live,api:api,load:load,change:change,project:project,err:err,state:function(){return st},fresh:function(){return fresh}};
var note=document.getElementById("kit-fileonly");if(note)note.hidden=live})();
