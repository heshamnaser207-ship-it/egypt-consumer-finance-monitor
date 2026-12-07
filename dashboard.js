"use strict";
const $=id=>document.getElementById(id);
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function url(v){try{const u=new URL(v);return u.protocol==="https:"?esc(u.href):"#"}catch{return "#"}}
function norm(v){return String(v||"").toLowerCase().replace(/[\u064b-\u065f\u0670\u0640]/g,"").replace(/[أإآ]/g,"ا").replace(/ى/g,"ي").replace(/ة/g,"ه").replace(/ڤ/g,"ف").replace(/چي/g,"جي").replace(/[٠-٩]/g,c=>"٠١٢٣٤٥٦٧٨٩".indexOf(c)).replace(/\s+/g," ").trim()}
function published(n){const d=String(n.date||"");if(!/^\d{4}-\d{2}-\d{2}$/.test(d))return "";const ms=Date.parse(d+"T00:00:00Z");return Number.isFinite(ms)&&new Date(ms).toISOString().slice(0,10)===d?d:""}
const title=n=>n.article_title||n.title||"";
const dateBasis=n=>({rss:"تاريخ مفهرس من Google News",publisher:"تاريخ منشور على موقع الناشر",official_listing:"تاريخ ظاهر في القائمة الرسمية",official_gazette:"تاريخ النشر في الوقائع المصرية"}[n.date_basis]||"تاريخ من المصدر");
const sourceType=n=>n.source==="FRA"||n.type==="تنظيمي"?"fra":n.tag==="رصد صحفي"?"press":"official";
const sourceName=n=>n.source==="FRA"?"الهيئة العامة للرقابة المالية (FRA)":n.source||"الناشر غير محدد";
const categories=["رقابة وتشريعات","منتجات وخدمات جديدة","عروض وتقسيط","شراكات","اندماج واستحواذ","تمويل واستثمار","توسع وتراخيص","نتائج مالية مهمة"];
function classify(n){
 const t=norm(title(n)),text=t+" "+norm(n.desc);
 const consumer=/تمويل استهلاك|تمويل الاستهلاك|تقسيط|شراء الان.{0,30}دفع لاحق|consumer financ|bnpl|installment|buy now.{0,15}pay later|valu shift/;
 if(sourceType(n)==="fra"){
   if(n.tag==="ترخيص"&&!consumer.test(text)&&!/تحصيل (?:المستحقات|الديون)|شركات تحصيل/.test(text))return [];
   if(/القائمه النهائيه لاعضاء|انتخابات اعضاء|تهنئه|احتفاليه/.test(t))return [];
   return [categories[0]];
 }
 if(["رصد أولي","تغيير صفحة"].includes(n.tag))return [];
 if(/fawry \(group\)/i.test(n.source||"")&&!consumer.test(t)&&!/تمويل مرن|حلول.{0,25}تمويل|valu|فاليو/.test(t))return [];
 if(/تهنئ|عيد سعيد|كل عام|ذكري|يوم عالمي|تكريم|جائزه|جوائز|award|congratulat|csr|مسووليه مجتمعيه|مسؤوليه مجتمعيه|مبادره خيريه|charity|news that matters|ماذا حدث لاسهم|موجه الهبوط|stock price/.test(t))return [];
 if(/^(this partnership|in line with|drawing on|in a strategic move)/.test(t)&&/\.{3}|…/.test(t))return [];
 let c=[];
 if(/اندماج|استحواذ|تستحوذ|استحوذت|دمج|تدمج|توحيد|توحد.{0,30}(?:خدمات|نشاط|عمليات)|merger|acquisition|acquires?|consolidat/.test(t))c.push(categories[4]);
 if(/سندات|توريق|زياده راس المال|رفع راس المال|جوله تمويل|استثمار بقيمه|securiti[sz]|bond issuance|issues? .{0,50}bonds|capital increase|funding round|raises? .{0,30}(?:million|billion)/.test(t))c.push(categories[5]);
 if(n.tag==="عرض موثق"||/خصم|كاش باك|cashback|بدون فوائد|دون فوائد|بدون مقدم|دون مقدم|بدون مصاريف|0\s*%|zero interest|interest.free|discount|limited.time offer|عرض جديد|عروض جديده|عرض حصري|عروض حصريه|تمويل يصل|تقسيط يصل|تقسيط حتي|خطط تمويل تصل/.test(t))c.push(categories[2]);
 if(/شراكه|تعاون.{0,30}(?:لتقديم|لاتاحه|لاطلاق)|اتفاقيه|بروتوكول|partnership|partners with|partnering with|signs? .{0,30}agreement|alliance/.test(t))c.push(categories[3]);
 if(/تطلق|يطلق|اطلاق|طرح|تطرح|تدشن|تتيح|تستحدث|منتج جديد|خدمه جديده|ميزه جديده|برنامج جديد|منصه جديده|launch(?:es|ed|ing)?|introduc(?:es|ed|ing)|new (?:product|service|feature|platform|card)|rolls out|unveils/.test(t)&&!c.includes(categories[5]))c.push(categories[1]);
 if(/افتتاح.{0,30}فرع|تفتتح.{0,30}فرع|دخول سوق|دخول السوق|توسع جغرافي|فرع جديد|new branch|enters .{0,25}market|expands? into|ترخيص جديد|تحصل علي ترخيص/.test(t))c.push(categories[6]);
 if(/صافي ارباح|نتائج ماليه|التمويل يرتفع الي|ارباح.{0,20}(?:مليون|مليار|%|بالمئه)|ايرادات.{0,25}(?:مليون|مليار|%)|net profit|financial results|quarterly results|revenue.{0,20}(?:million|billion|%)/.test(t))c.push(categories[7]);
 return [...new Set(c)]
}
// Alias matching only supports identifiable brands, never assumes all news on a group site is consumer-finance news.
const aliasSets=[
["منزل للتمويل","منزل فين","manzel"],["كوربليس","corp lease"],["ملاذ للتمويل","malaz"],["تيلدا","telda"],["الجو للتمويل","اورايون للتمويل","orion finance"],["ادفا","adva"],["كليفر","klivvr"],["برافو","bravo finance"],["لايم","lime consumer finance","lime","swing"],["باي اند جو","buy and go"],["جلوبال كونتكت","global contact"],["بي تك للتمويل","btech finance","بي تك"],["معاك للتمويل","maak finance"],["اوتو للتمويل","auto finance"],["امان للتمويل","aman","امان القابضه"],["اور للتمويل"],["الكان فاينانس","alkan finance"],["خزنه","khazna"],["شهري","shahry","ترو للتمويل"],["وان فاينانس","one finance"],["كونتكت كريدي تك","contact creditech"],["موجو","mogo"],["بدايتي للتمويل"],["فوري للتمويل","fawry consumer finance","فوري","fawry"],["ام ال اف للتمويل"],["اولين","ollin","جلوبال كورب"],["ابو ظبي الاسلامي للتمويل الاستهلاكي","adib consumer finance"],["درايف للتمويل","drive finance","درايف"],["حالا للتمويل","halan","حالا"],["بلنك للتمويل","blink consumer finance"],["جميل للتمويل","jameel finance"],["بريميوم انترناشيونال","premium card"],["رواج للتمويل","rawaj finance"],["فاليو","valu","يو للتمويل"],["سهوله","souhoola"],["سكاي فاينانس","sky finance"],["سفن للتمويل","بلتون للتمويل","seven - beltone","seven"],["كونتكت للتمويل","contact financial","contact","كونتكت"]
];
function aliases(c){let n=norm(c.name||c);let found=aliasSets.filter(set=>set.some(a=>n.includes(norm(a))&&norm(a).length>3)).flat();return [...new Set([n,...found.map(norm)])]}
function wordMatch(t,a){if(!a)return false;if(/^[a-z0-9 -]+$/.test(a)){const words=t.replace(/[^a-z0-9 -]/g," ").replace(/\s+/g," ");return (" "+words+" ").includes(" "+a+" ")}return t.includes(a)}
function companyIds(n,companies){const text=norm([title(n),n.company,n.source].filter(Boolean).join(" "));const exact=norm(n.company||"");return companies.filter(c=>exact===norm(c.name)||aliases(c).some(a=>wordMatch(text,a))).map(c=>String(c.number))}
function canonical(n){if(n.offer_id)return (n.url||'')+'#offer-'+n.offer_id;try{const u=new URL(n.direct_url||n.url);u.hash="";for(const k of [...u.searchParams.keys()])if(/^utm_|^(fbclid|gclid)$/i.test(k))u.searchParams.delete(k);return u.href.replace(/\/$/,"")}catch{return n.url}}
function amount(n){const m=norm(title(n)).match(/(\d+(?:[.,]\d+)?)\s*(مليار|مليون|billion|million|bn\b|mn\b|m\b|b\b)/);if(!m)return "";const x=Number(m[1].replace(",","."));return String(x*(/مليار|billion|bn|^b$/.test(m[2])?1000:1))}
function stage(n){const t=norm(title(n));return /تتقدم|تقدم.{0,20}طلب|appl(?:ies|ied)|seeks approval|طلب للرقابه/.test(t)?"application":/موافقه|approv/.test(t)?"approval":/اتمام|تصدر|اصدار|completes|issues|issuance/.test(t)?"issuance":""}
function words(n){return new Set(norm(title(n)).replace(/[^a-z0-9\u0600-\u06ff ]/g," ").split(/\s+/).filter(x=>x.length>2&&!["شركة","شركه","التمويل","تمويل","الاستهلاكي","المالية","الماليه","مصر","جنيه","egypt","finance","company","million","billion","جريده"].includes(x)))}
function similar(a,b){const x=words(a),y=words(b),both=[...x].filter(w=>y.has(w)).length;return both/Math.max(1,x.size+y.size-both)}
function sameEvent(a,b){if(canonical(a)===canonical(b))return true;if(a.offer_id||b.offer_id)return false;if(sourceType(a)==="fra"||sourceType(b)==="fra")return false;
 const x=published(a),y=published(b);if(!x||!y||Math.abs(Date.parse(x)-Date.parse(y))>3*86400000)return false;
 if(!a.companyIds.some(c=>b.companyIds.includes(c))||!a.categories.some(c=>b.categories.includes(c)))return false;
 const at=norm(title(a)),bt=norm(title(b));
 if(a.categories.includes(categories[5])&&b.categories.includes(categories[5])&&amount(a)&&amount(a)===amount(b)&&stage(a)===stage(b)&&stage(a))return true;
 if(/valu shift/.test(at)&&/valu shift/.test(bt)&&/نيسان|nissan/.test(at)&&/نيسان|nissan/.test(bt))return true;
 return similar(a,b)>=.55
}
function priority(n){return (sourceType(n)==="fra"?5:sourceType(n)==="official"?4:0)+(n.date_basis==="publisher"||n.date_basis==="official_gazette"?2:0)+(n.direct_url?1:0)}
function groupItems(items,companies){
 const unique=new Map();for(const n of items){if(!n||!n.title||!n.url)continue;const c=classify(n);if(!c.length)continue;const copy={...n,categories:c,companyIds:companyIds(n,companies)};const key=canonical(copy);if(!unique.has(key)||priority(copy)>priority(unique.get(key)))unique.set(key,copy)}
 const ordered=[...unique.values()].sort((a,b)=>published(b).localeCompare(published(a)));
 const groups=[];
 for(const n of ordered){let g=groups.find(g=>g.items.some(x=>sameEvent(x,n)));if(!g){g={items:[]};groups.push(g)}g.items.push(n)}
 return groups.map(g=>{g.items.sort((a,b)=>priority(b)-priority(a)||published(a).localeCompare(published(b)));g.primary=g.items[0];g.date=g.items.map(published).filter(Boolean).sort()[0]||"";g.lastSeen=g.items.map(n=>n.first_seen||"").sort().pop()||"";g.categories=[...new Set(g.items.flatMap(n=>n.categories))];g.companyIds=[...new Set(g.items.flatMap(n=>n.companyIds))];return g})
}
function sortGroups(g,old=false){return [...g].sort((a,b)=>a.date&&b.date?(old?a.date.localeCompare(b.date):b.date.localeCompare(a.date)):a.date?-1:b.date?1:0)}
function localDate(){const parts=new Intl.DateTimeFormat("en-CA",{timeZone:"Africa/Cairo",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());const get=t=>parts.find(p=>p.type===t).value;return get("year")+"-"+get("month")+"-"+get("day")}
function pastDays(date,n){const now=localDate();return !!date&&date<=now&&Date.parse(date)>=Date.parse(now)-(n-1)*86400000}
function sourceHTML(n){let domain="";try{domain=new URL(n.publisher_url||n.direct_url||n.url).hostname.replace(/^www\./,"")}catch{}const press=sourceType(n)==="press";const direct=n.direct_url||n.url;const label=n.offer_id?"عرض صفحة العروض الرسمية":press&&!n.direct_url?"عرض الخبر عبر Google News":"عرض المصدر الأصلي";
 return '<div class="story-source"><a href="'+url(direct)+'" target="_blank" rel="noopener noreferrer">'+label+' ↗</a><span>المصدر: '+esc(sourceName(n))+(domain&&domain!=="news.google.com"?" · "+esc(domain):"")+(press&&!n.direct_url?" — عبر Google News":press?" — الناشر الصحفي":" — موقع رسمي")+'</span><span>'+esc(published(n)?"تاريخ النشر: "+published(n)+" · "+dateBasis(n):"تاريخ النشر غير متاح")+'</span></div>'
}
const termLabels=["مدة التقسيط","المقدم","الفائدة","الرسوم","الخصم / الكاش باك"];
function termHtml(n){const t=n.terms||{};const pairs=termLabels.filter(k=>t[k]).map(k=>'<span><strong>'+esc(k)+'</strong>'+esc(t[k])+'</span>');if(t.valid_until)pairs.push('<span><strong>انتهاء العرض</strong>'+esc(t.valid_until)+(t.valid_until<localDate()?' · منتهي':' · حسب المصدر')+'</span>');return pairs.length?'<div class="terms">'+pairs.join("")+'</div>':""}
function story(g,compact=false){
 const n=g.primary,reg=sourceType(n)==="fra",label=g.categories[0],badge=reg?"reg":g.categories.includes(categories[2])?"offer":"";
 const date=g.date?"أول نشر معروف: "+g.date:"تاريخ النشر غير متاح";
 let detail="";
 if(reg){if(n.desc&&n.desc!=="راجع المصدر الرسمي للتفاصيل.")detail+='<div class="reg-subject">'+esc(n.desc)+'</div>';if(n.issued_date)detail+='<p>تاريخ الإصدار: '+esc(n.issued_date)+'</p>';if(n.effective_rule)detail+='<p>السريان حسب نص المستند: '+esc(n.effective_rule)+'</p>';if(n.effective_date)detail+='<p>تاريخ السريان: '+esc(n.effective_date)+'</p>'}
 else if(n.source_excerpt)detail+='<p><b>نبذة من المصدر:</b> '+esc(n.source_excerpt)+'</p>';
 if(!compact)detail+=termHtml(n);
 const primary=sourceHTML(n),other=g.items.slice(1).map(sourceHTML).join("");
 return '<article class="story"><div class="meta">'+g.categories.map(c=>'<span class="tag '+badge+'">'+esc(c)+'</span>').join("")+'<span>'+esc(date)+'</span>'+(previousVisit&&g.lastSeen>previousVisit?'<span class="tag new-mark">مرصود منذ زيارتك</span>':"")+'</div><h3>'+esc(title(n))+'</h3>'+detail+primary+(other?'<details><summary class="muted">مصادر إضافية لنفس الحدث ('+(g.items.length-1)+')</summary>'+other+'</details>':"")+'</article>'
}
function readStore(k,fallback){try{const v=localStorage.getItem(k);return v===null?fallback:JSON.parse(v)}catch{return fallback}}
function store(k,v){try{localStorage.setItem(k,JSON.stringify(v));return true}catch{return false}}
let companies=[],groups=[],statuses=[],registry={},missingFiles=[],previousVisit="",shown=[],compareShown=[];
function watchList(){const v=readStore("ecfm-watch",[]);return Array.isArray(v)?v.filter(x=>typeof x==="string"):[]}
function searchable(g){return norm(g.items.map(n=>[title(n),n.desc,n.source,n.company,n.source_excerpt,...Object.values(n.terms||{})].join(" ")).join(" "))}
function matchesWatch(g){return watchList().some(w=>searchable(g).includes(norm(w)))}
function renderList(target,list,compact=false){$(target).innerHTML=list.length?list.map(g=>story(g,compact)).join(""):'<div class="empty">لا توجد نتائج مطابقة. جرّب تغيير الفترة أو فتح الأرشيف.</div>'}
function updateFeed(){
 const query=norm($("search").value),kind=$("kind").value,co=$("companyFilter").value,period=$("period").value,type=$("sourceFilter").value,only=$("watchOnly").value;
 document.querySelectorAll("#quickFilters button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.category===kind)));
 const inPeriod=g=>period==="currentOffers"?g.items.some(n=>n.terms?.valid_until&&n.terms.valid_until>=localDate()):period==="all"|| (period==="undated"?!g.date:period==="since"?!!previousVisit&&g.lastSeen>previousVisit:period==="today"?g.date===localDate():pastDays(g.date,Number(period)));
 shown=sortGroups(groups.filter(g=>(!query||searchable(g).includes(query))&&(!kind||g.categories.includes(kind))&&(!co||g.companyIds.includes(co))&&(!type||g.items.some(n=>sourceType(n)===type))&&(only!=="watch"||matchesWatch(g))&&inPeriod(g)),$("sort").value==="old");
 $("filterStats").textContent="يعرض "+shown.length+" حدثاً من "+groups.length+" حدث مهم في الأرشيف بعد تجميع المصادر."+(period==="since"&&!previousVisit?" لا توجد زيارة سابقة مسجلة على هذا الجهاز.":"");
 renderList("items",shown)
}
function updateReg(){const q=norm($("regSearch").value);renderList("regItems",sortGroups(groups.filter(g=>g.categories.includes(categories[0])&&(!q||searchable(g).includes(q)))))}
function populateCompanyFilters(){for(const id of ["companyFilter","compareCompany"]){const el=$(id);el.innerHTML='<option value="">كل الشركات</option>'+companies.map(c=>'<option value="'+esc(c.number)+'">'+esc(c.name)+'</option>').join("")}}
function renderCompanies(){const q=norm($("companySearch").value);$("companiesList").innerHTML=companies.filter(c=>aliases(c).some(a=>a.includes(q))).map(c=>{const count=groups.filter(g=>g.companyIds.includes(String(c.number))).length;return '<div class="company"><strong>'+esc(c.name)+'</strong><small>تاريخ الترخيص في السجل: '+esc(c.date||"غير متاح")+'</small><small>مستجدات مرصودة: '+count+'</small><a href="'+url(c.url)+'" target="_blank" rel="noopener noreferrer">سجل الهيئة ↗</a><div class="page-actions"><button class="ghost" data-open-company="'+esc(c.number)+'">ملف الأخبار</button><button class="ghost" data-watch-company="'+esc(c.number)+'">+ متابعة</button></div></div>'}).join("")||'<div class="empty">لا توجد شركات مطابقة.</div>'}
function updateCompare(){const co=$("compareCompany").value;compareShown=sortGroups(groups.filter(g=>g.categories.some(c=>[categories[1],categories[2]].includes(c))&&(!co||g.companyIds.includes(co))&&($("offerValidity").value!=="active"||g.items.some(n=>n.terms?.valid_until&&n.terms.valid_until>=localDate()))));const val=(n,k)=>esc((n.terms||{})[k]||"غير مذكور");$("compareRows").innerHTML=compareShown.length?'<table class="compare-table"><thead><tr><th>المنتج / العرض</th><th>تاريخ النشر</th><th>مدة التقسيط</th><th>المقدم</th><th>الفائدة</th><th>الرسوم</th><th>خصم / كاش باك</th><th>السريان</th><th>المصدر</th></tr></thead><tbody>'+compareShown.map(g=>{const n=g.primary,t=n.terms||{};return '<tr><td>'+esc(title(n))+'</td><td>'+esc(g.date||"غير متاح")+'</td>'+termLabels.map(k=>'<td>'+val(n,k)+'</td>').join("")+'<td>'+esc(t.valid_until?t.valid_until+(t.valid_until<localDate()?" (منتهي)":" (حسب المصدر)"):"غير مؤكد")+'</td><td>'+sourceHTML(n)+'</td></tr>'}).join("")+'</tbody></table>':'<div class="empty">لم تُرصد عروض أو منتجات مطابقة لهذه الشركة.</div>'}
function switchTab(tab){document.querySelectorAll(".tab").forEach(b=>{b.classList.toggle("active",b.dataset.tab===tab);if(b.dataset.tab===tab)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current")});for(const id of ["feed","reg","companies","compare","watch","coverage"])$(id).classList.toggle("hidden",id!==tab)}
function showWatch(){$("watchList").innerHTML=watchList().map((w,i)=>'<div class="item">'+esc(w)+' <button class="ghost" data-remove-watch="'+i+'">حذف</button></div>').join("")||'<div class="empty">لم تضف شركات أو كلمات بعد.</div>'}
function addWatch(w){w=w.trim();if(!w)return;const a=watchList();if(!a.some(x=>norm(x)===norm(w)))a.push(w);store("ecfm-watch",a);showWatch();updateFeed()}
function csvCell(v){let s=String(v??"");if(/^[\s\uFEFF]*[=+\-@\t\r]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'}
function downloadCSV(name,rows){const blob=new Blob(["\uFEFF"+rows.map(r=>r.map(csvCell).join(",")).join("\r\n")],{type:"text/csv;charset=utf-8"});const link=document.createElement("a"),u=URL.createObjectURL(blob);link.href=u;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function exportNews(list,name){downloadCSV(name,[["الخبر","التصنيف","تاريخ النشر","أساس التاريخ","المصدر","الرابط","تاريخ الإصدار","السريان","الوصف"],...list.flatMap(g=>g.items.map(n=>[title(n),n.categories.join(" / "),published(n),dateBasis(n),sourceName(n),n.direct_url||n.url,n.issued_date||"",n.effective_rule||n.effective_date||"",n.source_excerpt||n.desc||""]))])}
function exportOffers(){downloadCSV("consumer-finance-offers.csv",[["الخبر","تاريخ النشر",...termLabels,"انتهاء العرض","المصدر","الرابط"],...compareShown.map(g=>{const n=g.primary,t=n.terms||{};return [title(n),published(n),...termLabels.map(k=>t[k]||"غير مذكور"),t.valid_until||"غير مؤكد",sourceName(n),n.direct_url||n.url]})])}
const labels={fra:"الرقابة المالية",market:"المواقع الرسمية والتجار",press:"البحث الصحفي المفهرس"};
function coverage(){const names={news:"أخبار الهيئة",notices:"التعميمات والتنويهات",legislation:"التشريعات",licenses:"قرارات التراخيص"};
 const sums=["fra","market","press"].map(key=>{const a=statuses.filter(s=>s.group===key);return {key,a,ok:a.filter(s=>s.ok).length}});
 const market=sums.find(x=>x.key==="market");
 $("coverageCount").textContent=market.a.length?market.ok+" من "+market.a.length+" صفحة شركات وتجار رُصدت":"فحص صفحات الشركات غير متاح";
 $("summaryCoverage").innerHTML=sums.map(x=>'<div class="source-line"><b>'+labels[x.key]+'</b><br>'+x.ok+' / '+x.a.length+' ناجحة</div>').join("")+'<p class="muted">نجاح البحث لا يعني تغطية جميع المنشورات.</p>';
 $("sourceStatus").innerHTML=sums.map(x=>'<details class="source-group" '+(x.key==="fra"?"open":"")+'><summary>'+labels[x.key]+' — '+x.ok+' / '+x.a.length+'</summary>'+x.a.map(s=>'<div class="source-line"><a href="'+url(s.url)+'" target="_blank" rel="noopener noreferrer">'+esc(s.name||names[s.key]||s.key)+'</a><div class="'+(s.ok?"status-ok":"status-warn")+'">'+esc(s.ok?(s.count?("روابط مرصودة: "+s.count):"تم الفحص دون روابط جديدة/مطابقة"):s.http_status?"تعذر الوصول · HTTP "+s.http_status:/timeout/i.test(s.error||"")?"انتهت مهلة الاتصال":s.page_monitored===false?"فُحصت الصفحة دون العثور على محتوى مطابق":"تعذر التحقق من المصدر")+'</div><span class="muted">آخر محاولة: '+esc(s.checked_at||"غير متاح")+'</span></div>').join("")+'</details>').join("")+(missingFiles.length?'<p class="notice danger-note">تعذر تحميل ملفات: '+esc(missingFiles.join(", "))+'</p>':"")
}
async function load(){
 const keys=["fra","market","press","companies"];const results=await Promise.allSettled(keys.map(async k=>{const r=await fetch("data/"+k+".json",{cache:"no-store"});if(!r.ok)throw Error(k);return r.json()}));let all=[],checks=[];
 const selectedCompanies=["companyFilter","compareCompany"].map(id=>$(id).value);
 if(groups.length && results.some(r=>r.status!=="fulfilled")){
   $("monitorNotice").textContent="تعذر تحديث بعض البيانات. تُعرض نتائج آخر تحميل.";
   return;
 }
 statuses=[];missingFiles=[];
 results.forEach((r,i)=>{const key=keys[i];if(r.status!=="fulfilled"){missingFiles.push(key);return}const d=r.value;if(key==="companies"){registry=d;companies=Array.isArray(d.companies)?d.companies:[];return}if(d.checked_at)checks.push(d.checked_at);all.push(...(Array.isArray(d.items)?d.items:[]));for(const [k,v] of Object.entries(d.sources||{}))statuses.push({key:k,group:key,checked_at:d.checked_at,...v})});
 groups=groupItems(all,companies);const check=checks.sort().pop(),stale=!check||Date.now()-Date.parse(check)>36*3600000,ok=statuses.filter(s=>s.ok).length;
 $("companyCount").textContent=companies.length||"—";$("registryStat").textContent=registry.ok?"آخر سجل متاح":"تعذر تأكيد تحديث السجل";$("registryStatus").textContent=registry.ok?"تم تحديث السجل: "+String(registry.checked_at||"").slice(0,10):"تعذر التحقق من تحديث السجل؛ القائمة قد تكون قديمة.";
 $("recentCount").textContent=groups.filter(g=>pastDays(g.date,30)).length;
 $("checkedAt").textContent=check?new Date(check).toLocaleString("ar-EG",{timeZone:"Africa/Cairo",dateStyle:"short",timeStyle:"short"}):"—";
 $("monitorState").textContent=stale?"بيانات غير حديثة":missingFiles.length||ok!==statuses.length?"تغطية جزئية":"نجح الفحص";$("monitorState").className=stale?"status-bad":missingFiles.length||ok!==statuses.length?"status-warn":"status-ok";$("coverageCount").textContent=ok+" / "+statuses.length+" مصادر ناجحة";
 $("monitorNotice").textContent="تظهر المستجدات المهمة المنشورة حديثاً أولاً، والأخبار القديمة في الأرشيف. تغطية المصادر جزئية ولا تعني حصر كل الأخبار."+(stale?" آخر بيانات متاحة قديمة أو لم تُحمّل.":"")+(missingFiles.length?" تعذر تحميل بعض البيانات.":"");
 $("undatedNotice").textContent=groups.filter(g=>!g.date).length+" حدث بلا تاريخ نشر مؤكد؛ متاح من فلتر «بدون تاريخ نشر»، بما فيه بعض القرارات الرقابية.";
 populateCompanyFilters();["companyFilter","compareCompany"].forEach((id,i)=>{if(companies.some(c=>String(c.number)===selectedCompanies[i]))$(id).value=selectedCompanies[i]});renderCompanies();updateFeed();updateReg();updateCompare();coverage();
 renderList("alerts",sortGroups(groups.filter(g=>g.categories.includes(categories[0])&&pastDays(g.date,30))).slice(0,3),true);
 if(!missingFiles.length&&check)store("ecfm-last-visit",new Date().toISOString())
}
function boot(){
 previousVisit=readStore("ecfm-last-visit","")||"";
 document.querySelectorAll(".tab").forEach(b=>b.addEventListener("click",()=>switchTab(b.dataset.tab)));
 document.querySelectorAll("#quickFilters button").forEach(b=>b.addEventListener("click",()=>{$("kind").value=b.dataset.category;updateFeed()}));
 for(const id of ["search","kind","companyFilter","period","sourceFilter","sort","watchOnly"])$(id).addEventListener("input",updateFeed);
 $("regSearch").addEventListener("input",updateReg);$("companySearch").addEventListener("input",renderCompanies);$("compareCompany").addEventListener("input",updateCompare);$("offerValidity").addEventListener("input",updateCompare);
 $("resetFilters").addEventListener("click",()=>{for(const k of ["search","kind","companyFilter","sourceFilter"])$(k).value="";$("period").value="30";$("sort").value="new";$("watchOnly").value="all";updateFeed()});
 $("exportCsv").addEventListener("click",()=>exportNews(shown,"consumer-finance-news.csv"));$("exportReg").addEventListener("click",()=>exportNews(groups.filter(g=>g.categories.includes(categories[0])),"regulatory-decisions.csv"));$("exportCompare").addEventListener("click",exportOffers);
 $("showCoverage").addEventListener("click",()=>switchTab("coverage"));$("addWatch").addEventListener("click",()=>{addWatch($("watchInput").value);$("watchInput").value=""});$("openWatchNews").addEventListener("click",()=>{$("watchOnly").value="watch";$("period").value="all";switchTab("feed");updateFeed()});
 $("companiesList").addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;const co=companies.find(c=>String(c.number)===(b.dataset.openCompany||b.dataset.watchCompany));if(!co)return;if(b.dataset.openCompany){$("companyFilter").value=String(co.number);$("period").value="all";$("kind").value="";$("search").value="";$("sourceFilter").value="";$("watchOnly").value="all";switchTab("feed");updateFeed()}else{addWatch(co.name);b.textContent="تمت المتابعة"}});
 $("watchList").addEventListener("click",e=>{const b=e.target.closest("button[data-remove-watch]");if(!b)return;const a=watchList();a.splice(Number(b.dataset.removeWatch),1);store("ecfm-watch",a);showWatch();updateFeed()});
 async function refresh(){
   try { await load(); }
   catch(e){$("monitorNotice").textContent="تعذر تحميل البيانات. ستتم إعادة المحاولة تلقائياً.";console.error(e)}
   finally {setTimeout(refresh, 10*60*1000)}
 }
 showWatch();refresh()
}
if(typeof module!=="undefined"&&module.exports)module.exports={classify,groupItems,sortGroups,companyIds,published,csvCell,sourceHTML};
if(typeof document!=="undefined")boot();
