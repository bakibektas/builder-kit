/* ABOUTME: The kit hub's search across every project's records, and the small helpers the other scripts use.
   ABOUTME: Folds text so letter variants match, and builds the marked extracts of each result. */
/*search-core*/
/* The index is {p: [[key, name]], r: [[project, kind, date, ID, headline, text, keywords, link]]}, built at render time.
   Matching is plain substring search on folded text, every word of the query required. Text without spaces, such as
   Chinese, is found inside its words the same way. */
var KIT_ORDER={decision:0,question:1,lesson:2,task:3,research:4,journal:5};
/* Folding makes letters that writers use for one another match, for matching only: the page shows the text as written.
   Compatibility forms such as full-width Ａ and ０ become A and 0; Arabic alef forms, hamza seats, teh marbuta, alef
   maqsura, Persian and Urdu yeh, kaf and heh meet their Arabic letters, Arabic and Persian digits meet 0 to 9, and the
   Arabic vowel marks, tatweel and the Devanagari and Bengali nukta are left out. */
var KIT_LETTER={"أ":"ا","إ":"ا","آ":"ا","ٱ":"ا","ؤ":"و","ئ":"ي",
"ة":"ه","ۃ":"ه","ۀ":"ه","ہ":"ه","ە":"ه","ى":"ي","ی":"ي","ک":"ك"},KIT_FOLDED={};
function kitFoldChar(c){var f=KIT_FOLDED[c];if(f!==undefined)return f;f=c.normalize?c.normalize("NFKC"):c;
f=f.replace(/[ً-ٰٟـ़়]/g,"").replace(/[أإآٱؤئةۃۀہەىیک]/g,function(x){return KIT_LETTER[x]})
.replace(/[٠-٩۰-۹]/g,function(x){return String((x.charCodeAt(0)-0x0660)%0x90)});return KIT_FOLDED[c]=f.toLowerCase()}
/* Folding works one character at a time, so kitSnippet can map a match back to the text; record text arrives composed. */
function kitFold(s){s=String(s==null?"":s);if(s.normalize)s=s.normalize("NFC");return s.replace(/[^\x00-\x7f]/g,kitFoldChar).toLowerCase()}
function kitPrep(idx){var r=idx.r,low=new Array(r.length);
for(var i=0;i<r.length;i++)low[i]=kitFold(r[i][4]+"\n"+r[i][5]+"\n"+r[i][6]+"\n"+r[i][3]);idx.low=low;return idx}
function kitWords(q){var a=kitFold(q).split(/\s+/),out=[];for(var i=0;i<a.length;i++)if(a[i])out.push(a[i]);return out}
/* Returns [[text, marked]] around the first match. Folding can change a character's length (a vowel mark folds to
   nothing, the Turkish dotted I lower-cases to two), so positions are mapped back character by character. */
function kitSnippet(text,words,max){var low="",map=[],i,j;
for(i=0;i<text.length;i++){var c=kitFold(text.charAt(i));low+=c;for(j=0;j<c.length;j++)map.push(i)}map.push(text.length);
var marks=[],first=-1;
for(i=0;i<words.length;i++){var from=0,p;while((p=low.indexOf(words[i],from))>=0){marks.push([map[p],map[p+words[i].length]]);if(first<0||map[p]<first)first=map[p];from=p+words[i].length}}
marks.sort(function(x,y){return x[0]-y[0]||y[1]-x[1]});
var a=first>0?Math.max(0,first-Math.floor(max/3)):0,b=Math.min(text.length,a+max);if(b-a<max)a=Math.max(0,b-max);
var segs=[],at=a;if(a>0)segs.push(["…",false]);
for(i=0;i<marks.length;i++){var s=Math.max(marks[i][0],at),e=Math.min(marks[i][1],b);if(e<=s)continue;
if(s>at)segs.push([text.slice(at,s),false]);segs.push([text.slice(s,e),true]);at=e}
if(at<b)segs.push([text.slice(at,b),false]);if(b<text.length)segs.push(["…",false]);return segs}
/* scope is a project's place in idx.p, or -1 for every project. An exact ID match comes first, then newest first. */
function kitSearch(idx,q,scope,limit){var words=kitWords(q),r=idx.r,low=idx.low,hits=[],i,k;
if(!words.length)return{n:0,items:[]};
for(i=0;i<r.length;i++){if(scope>=0&&r[i][0]!==scope)continue;var s=low[i];for(k=0;k<words.length;k++)if(s.indexOf(words[k])<0)break;if(k===words.length)hits.push(i)}
function exact(row){var ids=kitFold(row[3]+" "+row[6]).split(/[\s,，、]+/);for(var w=0;w<words.length;w++)if(ids.indexOf(words[w])>=0&&/\d/.test(words[w]))return 0;return 1}
var ex={};for(i=0;i<hits.length;i++)ex[hits[i]]=exact(r[hits[i]]);
hits.sort(function(x,y){var a=r[x],b=r[y];return ex[x]-ex[y]||(a[2]<b[2]?1:a[2]>b[2]?-1:0)||(KIT_ORDER[a[1]]-KIT_ORDER[b[1]])||x-y});
var items=[];for(i=0;i<hits.length&&i<limit;i++){var row=r[hits[i]],text=kitRowText(row);
items.push({p:row[0],t:row[1],d:row[2],i:row[3],h:row[7],s:kitSnippet(row[4]+(text?(/[.?!:]$/.test(row[4])?" ":". ")+text:""),words,180)})}
return{n:hits.length,items:items}}
/* The text a result shows. A task row carries its state, what it waits for, its priority and its plan after its text,
   each behind a unit separator (trail.search_rows); they become sentences in the reader's language. */
function kitRowText(row){var parts=String(row[5]||"").split("\x1f");if(row[1]!=="task"||parts.length<5)return parts[0];
function t(k,a){return typeof kitT==="function"?kitT(k,a):k}
/* The task's own text follows its title as a new sentence, so it starts with a capital letter. */
var out=[],state=parts[1],why=parts[2],prio=parts[3],plan=parts[4],own=parts[0].replace(/[\s.]+$/,"");if(own)out.push(own.charAt(0).toUpperCase()+own.slice(1));
if(state==="blocked"&&why)out.push(t("blocked reason",{reason:why}).replace(/[\s.]+$/,""));else if(state)out.push(t("state "+state));
if(prio)out.push(t("search priority",{p:prio}));if(plan)out.push(t("search in plan",{plan:plan}));return out.length?out.join(". ")+".":""}
/*/search-core*/
function kitJSON(id){var el=document.getElementById(id);try{return JSON.parse(el?el.textContent:"")}catch(x){return null}}
function kitLs(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch(x){return null}}
function kitEl(tag,cls,text){var n=document.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n}
/* A count in the reader's own short form (16.8B in English, 16,8 Mrd. in German); the tooltip keeps the full number. */
function kitTok(n){n=+n||0;try{return new Intl.NumberFormat(typeof kitLang==="function"?kitLang():undefined,{notation:"compact",maximumFractionDigits:1}).format(n)}catch(x){}if(n>=1e9)return(n/1e9).toFixed(1)+"B";if(n>=1e6)return(n/1e6).toFixed(1)+"M";if(n>=1e3)return Math.round(n/1e3)+"k";return String(Math.round(n))}
