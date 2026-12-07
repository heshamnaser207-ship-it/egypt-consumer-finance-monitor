const test=require("node:test"),assert=require("node:assert/strict");
const {classify,groupItems,sortGroups,published,csvCell,sourceHTML}=require("../dashboard.js");
const registry=[{number:7,name:"كليفر للتمويل الاستهلاكي KLIVVR"},{number:34,name:"فاليو للتمويل الاستهلاكي VALU"}];
test("group different publishers of same financing event",()=>{
 const a={url:"https://a.example/1",title:"كليفر تنجح في إتمام أول إصدار لسندات التوريق بقيمة 301 مليون جنيه",date:"2026-11-18",tag:"رصد صحفي",source:"أ"};
 const b={url:"https://b.example/2",title:"EFG Hermes completes advisory on Klivvr Consumer Finance's EGP 301 million Securitized Bond Issuance",date:"2026-11-17",tag:"رصد صحفي",source:"ب"};
 const groups=groupItems([a,b],registry);assert.equal(groups.length,1);assert.equal(groups[0].items.length,2);assert.equal(groups[0].date,"2026-11-17");
});
test("separate application and issuance; exclude congratulations",()=>{
 const a={url:"https://a.example/1",title:"كليفر تتقدم بطلب لإطلاق سندات توريق بـ301 مليون جنيه",date:"2026-11-18"};
 const b={url:"https://b.example/2",title:"كليفر تصدر سندات توريق بقيمة 301 مليون جنيه",date:"2026-11-18"};
 assert.equal(groupItems([a,b],registry).length,2);assert.deepEqual(classify({title:"تهنئة بمناسبة العيد"}),[]);
});
test("do not use discovery date; unknown dates sort last",()=>{assert.equal(published({first_seen:"2026-12-07"}),"");assert.equal(published({date:"2026-02-31"}),"");assert.equal(sortGroups([{date:""},{date:"2025-01-01"}],true)[0].date,"2025-01-01")});
test("escape source and spreadsheet formula input",()=>{assert.equal(csvCell("=1+1"),"\"'=1+1\"");const out=sourceHTML({url:"javascript:alert(1)",source:"<script>",tag:"رصد صحفي"});assert.ok(!out.includes("<script>"));assert.ok(out.includes('href="#"'));assert.ok(out.includes("تاريخ النشر غير متاح"))});
