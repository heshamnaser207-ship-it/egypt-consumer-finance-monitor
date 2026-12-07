"""Supplement official coverage with public indexed news, per FRA company."""
import json, re, hashlib, time
from pathlib import Path
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit, urlencode
from xml.etree import ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import requests

OUT=Path("data/press.json")
REG=Path("data/companies.json")
ALIASES={1:["منزل للتمويل"],2:["كوربليس"],3:["ملاذ للتمويل"],4:["تيلدا"],5:["الجو للتمويل","أورايون للتمويل"],6:["أدفا","ADVA"],7:["كليفر","Klivvr"],8:["برافو للتمويل","Bravo Finance"],9:["لايم للتمويل","Lima Consumer Finance"],10:["باي اند جو","Buy and Go"],11:["جلوبال كونتكت"],12:["بي تك للتمويل","BTECH Finance"],13:["معاك للتمويل"],14:["أوتو للتمويل"],15:["أمان للتمويل","Aman Consumer Finance"],16:["أور للتمويل"],17:["الكان فاينانس","Alkan Finance"],18:["خزنة للتمويل","Khazna"],19:["شهري للتمويل","Shahry","ترو للتمويل"],20:["وان فاينانس","One Finance"],21:["كونتكت كريدي تك","Contact Creditech"],22:["موجو للتمويل","Mogo Consumer Finance"],23:["بدايتي للتمويل"],24:["فوري للتمويل","Fawry Consumer Finance"],25:["ام ال اف للتمويل"],26:["جلوبال كورب","أولين للتمويل","Ollin"],27:["أبو ظبي الإسلامي للتمويل الاستهلاكي"],28:["درايف للتمويل","Drive Finance"],29:["حالا للتمويل","Halan"],30:["بلنك للتمويل","Blink Consumer Finance"],31:["جميل للتمويل","Jameel Finance"],32:["بريميوم انترناشيونال","Premium Card"],33:["رواج للتمويل","Rawaj Finance"],34:["فاليو","Valu"],35:["سهولة للتمويل","Souhoola"],36:["سكاي فاينانس","Sky Finance"],37:["سفن للتمويل","Beltone Consumer Finance"],38:["كونتكت للتمويل","Contact Financial"]}

def normalize(s):
    return re.sub(r"\s+"," ",s.translate(str.maketrans("أإآىة","ااايه")).casefold()).strip()

def relevant_headline(title):
    # Homonyms encountered in indexed business news.
    return not re.search(r"\bOllin\s+Biosciences\b|(?:فاليو|ڤاليو)\s+[اآ]ند\b", title, re.I)

def scan(company):
    name=company["name"]
    # Registry ordering may change; derive query from current legal name, not position.
    base=name.split("(")[0].strip()
    aliases=[base]
    for choices in ALIASES.values():
        if any(normalize(a) in normalize(name) for a in choices if len(a)>4):
            aliases+=choices
    # Include spelling variants and brand names found in the current legal name.
    aliases=list(dict.fromkeys(a for a in aliases if len(a)>3))[:5]
    query="("+" OR ".join('"'+a+'"' for a in aliases)+") (تمويل OR تقسيط OR عروض OR شراكة OR finance OR installments OR offer OR launch OR acquisition) when:30d"
    url="https://news.google.com/rss/search?"+urlencode({"q":query,"hl":"ar","gl":"EG","ceid":"EG:ar"})
    state={"name":name,"url":url,"ok":False,"count":0}
    result=[]
    try:
        r=requests.get(url,timeout=12,headers={"User-Agent":"ConsumerFinanceMonitor/1.0"})
        r.raise_for_status()
        if len(r.content)>3_000_000: raise ValueError("Large RSS")
        root=ET.fromstring(r.content)
        if root.tag!="rss": raise ValueError("Not RSS")
        for item in root.findall("./channel/item")[:35]:
            title=item.findtext("title","").strip()
            link=item.findtext("link","").strip()
            if not title or not relevant_headline(title) or urlsplit(link).scheme!="https": continue
            if not any(re.search(r"(?<![a-z0-9])"+re.escape(normalize(a))+r"(?![a-z0-9])", normalize(title)) for a in aliases): continue
            publisher=item.findtext("source","").strip()
            source_node=item.find("source")
            publisher_url=source_node.get("url","") if source_node is not None else ""
            guid=item.findtext("guid",link)
            key=hashlib.sha256(guid.encode()).hexdigest()
            date=""
            try: date=parsedate_to_datetime(item.findtext("pubDate","")).date().isoformat()
            except (ValueError,TypeError): pass
            result.append({"id":key,"url":link,"title":title[:350],"date":date,"date_basis":"rss" if date else "","publisher_url":publisher_url,"source":publisher or "Google News","company":name,"desc":"خبر صحفي مفهرس عن الشركة؛ ليس بياناً رسمياً بالضرورة. تحقق من المصدر قبل الاعتماد عليه.","type":"سوق","tag":"رصد صحفي","fingerprint":key})
        state.update(ok=True,count=len(result))
    except (requests.RequestException,ValueError,ET.ParseError) as exc:
        state["error"]=type(exc).__name__
    return state,result

def main():
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    old=json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"items":[]}
    reg=json.loads(REG.read_text(encoding="utf8"))
    archive={x["id"]:x for x in old["items"] if relevant_headline(x["title"])}
    statuses={}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for company,(state,items) in zip(reg["companies"],pool.map(scan,reg["companies"])):
            statuses[str(company["number"])]=state
            for item in items:
                previous=archive.get(item["id"],{})
                item["first_seen"]=previous.get("first_seen",now)
                item["last_changed"]=previous.get("last_changed",now)
                if previous.get("direct_url"):
                    item["direct_url"]=previous["direct_url"]
                if previous.get("date_basis")=="publisher" and previous.get("date"):
                    item.update(date=previous["date"],date_basis="publisher")
                archive[item["id"]]=item
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"checked_at":now,"sources":statuses,"items":sorted(archive.values(),key=lambda x:x.get("date") or x["first_seen"],reverse=True)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("Press coverage",sum(x["ok"] for x in statuses.values()),"/",len(statuses),"items",len(archive))
if __name__=="__main__":main()
