"""Publish dated, materially relevant market headlines as an Atom subscription."""
import json,re,hashlib
from pathlib import Path
from xml.etree.ElementTree import Element,SubElement,ElementTree,register_namespace
from datetime import datetime,timezone
NS="http://www.w3.org/2005/Atom"
register_namespace("",NS)
q=lambda n:"{"+NS+"}"+n
BASE="https://heshamnaser207-ship-it.github.io/egypt-consumer-finance-monitor/"
positive=re.compile(r"اطلاق|إطلاق|تطلق|طرح|عرض جديد|خصم|تقسيط|شراكة|استحواذ|اندماج|توريق|سندات|ترخيص|توسع|launch|offer|partnership|merger|acquisition|bonds|securiti|installment|new product",re.I)
negative=re.compile(r"تهنئ|تكريم|جوائز|CSR|charity|congratulat|award|مسؤولية مجتمعية",re.I)
root=Element(q("feed"))
SubElement(root,q("title")).text="Egypt Consumer Finance Monitor - Market"
SubElement(root,q("id")).text=BASE+"data/market.xml"
SubElement(root,q("link"),{"href":BASE+"data/market.xml","rel":"self"})
SubElement(root,q("link"),{"href":BASE})
SubElement(root,q("updated")).text=datetime.now(timezone.utc).isoformat(timespec="seconds")
SubElement(SubElement(root,q("author")),q("name")).text="Consumer Finance Monitor"
items=[]
for name in ("market","press"):
    items.extend(json.loads(Path("data",name+".json").read_text(encoding="utf8"))["items"])
for x in sorted(items,key=lambda x:x.get("date") or "",reverse=True)[:200]:
    title=x.get("article_title") or x.get("title","")
    if not x.get("date") or x.get("tag") in ("رصد أولي","تغيير صفحة") or not positive.search(title) or negative.search(title):continue
    e=SubElement(root,q("entry"))
    SubElement(e,q("title")).text=title
    SubElement(e,q("id")).text="urn:sha256:"+hashlib.sha256(x["url"].encode()).hexdigest()
    SubElement(e,q("link"),{"href":x.get("direct_url") or x["url"]})
    SubElement(e,q("published")).text=x["date"]+"T00:00:00Z"
    SubElement(e,q("updated")).text=x.get("last_changed") or x.get("first_seen")
    SubElement(e,q("summary")).text="المصدر: "+x.get("source","غير محدد")
ElementTree(root).write("data/market.xml",encoding="utf-8",xml_declaration=True)
