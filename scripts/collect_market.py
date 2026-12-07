import json, hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import requests
from bs4 import BeautifulSoup
import re

# Public company pages only; expand after checking official licensing register.
SOURCES = {
    "Valu":"https://valugroup.com/investor-relations",
    "Contact":"https://contact.eg/en/media",
    "Souhoola":"https://www.souhoola.com/",
    "Aman":"https://aman.eg/",
    "Halan":"https://halan.com/personal-lending/",
    "One Finance":"https://onefinance.com.eg/",
    "Fawry (group)":"https://www.fawry.com/ar/about-2/news/",
    "Drive":"https://www.drive-finance.com/ar",
    "Seven":"https://seven.eg/",
    "Premium Card":"https://premiumcard.net/ar/",
    "Jameel Finance":"https://jameelfinance.com.eg/en/",
    "Jameel Finance - offers":"https://jameelfinance.com.eg/en/offers/",
    "Klivvr":"https://www.klivvr.com/ar",
    "Mogo":"https://mogo-eg.com/ar/",
    "Souhoola - offers FAQ":"https://souhoola.com/faq",
    "Seven - Beltone":"https://www.beltoneholding.com/en/business-line/consumer-finance-seven",
    "Lime":"https://www.lime.com.eg/ar/news",
    "Ollin":"https://ollin.com.eg/",
    "ADVA":"https://advaeg.com/",
    "2B - Souhoola offer":"https://2b.com.eg/en/souhoola-2b-offer23",
}
OUT = Path("data/market.json")
PATTERN = re.compile(r"offer|promotion|campaign|news|partnership|financ|installment|consumer|عرض|عروض|خصم|تقسيط|شراكة|أخبار", re.I)
def main():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    old = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"items":[]}
    archive = {i["url"]:i for i in old["items"]}
    status = {}
    snapshots = dict(old.get("snapshots",{}))
    for name, url in SOURCES.items():
        try:
            r = requests.get(url,timeout=25,headers={"User-Agent":"ConsumerFinanceMonitor/1.0"})
            r.raise_for_status()
            if urlsplit(r.url).hostname.removeprefix("www.") != urlsplit(url).hostname.removeprefix("www."):
                raise ValueError("Unexpected redirect")
            soup=BeautifulSoup(r.text,"html.parser")
            for n in soup.select("nav,header,footer,script,style"): n.decompose()
            found=0
            for a in soup.select("a[href]"):
                title=" ".join(a.get_text(" ",strip=True).split())
                if title.lower() in {"read more","learn more","view more","اقرأ المزيد","المزيد"}:
                    parent=a.parent
                    for _ in range(3):
                        if not parent: break
                        heading=parent.find(["h2","h3","h4","h5"])
                        if heading:
                            title=" ".join(heading.get_text(" ",strip=True).split()); break
                        parent=parent.parent
                link=urljoin(r.url,a["href"]).split("#")[0]
                p=urlsplit(link)
                if p.scheme!="https" or (p.hostname or "").removeprefix("www.")!=(urlsplit(r.url).hostname or "").removeprefix("www.") or len(title)<18 or not PATTERN.search(title): continue
                if link.rstrip("/")==r.url.rstrip("/"): continue
                previous=archive.get(link,{})
                digest=hashlib.sha256(title.encode()).hexdigest()
                archive[link]={"url":link,"title":title[:280],"desc":"مادة مرصودة من موقع الشركة؛ راجع المصدر لمعرفة الشروط والتاريخ.","source":name,"type":"سوق","tag":"مستجدات الشركات","first_seen":previous.get("first_seen",now),"last_changed":previous.get("last_changed",now) if previous.get("fingerprint")==digest else now,"fingerprint":digest}
                if previous.get("date") and previous.get("date_basis"):
                    archive[link].update({k:previous[k] for k in ("date","date_basis","article_title","source_excerpt","terms") if k in previous})
                found+=1
            if name=="2B - Souhoola offer":
                main=soup.select_one("main, article, .page-main") or soup
                body=" ".join(main.get_text(" ",strip=True).split())
                if "Souhoola" in body and "Offer Period" in body:
                    old_offer=archive.get(url,{})
                    digest=hashlib.sha256(body.encode()).hexdigest()
                    archive[url]={"url":url,"title":"عرض سهولة لدى 2B — شروط العرض المنشورة","source":"2B","company":"بي ام للتمويل الاستهلاكي سهوله","type":"سوق","tag":"عرض موثق","desc":"شروط العرض من الموقع الرسمي للتاجر؛ راجع مدة السريان قبل الاستخدام.","first_seen":old_offer.get("first_seen",now),"last_changed":old_offer.get("last_changed",now) if old_offer.get("fingerprint")==digest else now,"fingerprint":digest}
                    found+=1
            # Monitor relevant visible headings and text, including offers with no article URL.
            blocks=[]
            for el in soup.select("h1,h2,h3,h4,h5,p,li,td"):
                t=" ".join(el.get_text(" ",strip=True).split())
                if 10<=len(t)<=450 and (PATTERN.search(t) or ("offers" in url and re.search(r"\d",t))): blocks.append(t)
            blocks=sorted(set(blocks))
            if blocks:
                fingerprint=hashlib.sha256("\n".join(blocks).encode()).hexdigest()
                previous=snapshots.get(name)
                if not previous or previous!=fingerprint:
                    key=url+"#monitor-"+fingerprint[:16]
                    archive[key]={"url":url,"title":name+(" — رصد تغيير في محتوى التمويل والعروض" if previous else " — أول رصد لصفحة التمويل والعروض"),"desc":"تم رصد محتوى ذي صلة بالتمويل. راجع الصفحة للتحقق من تفاصيل التغيير وشروط العرض. هذا رصد للصفحة وليس إعلاناً مؤكداً عن عرض جديد.","source":name,"type":"سوق","tag":"تغيير صفحة" if previous else "رصد أولي","first_seen":now,"last_changed":now,"fingerprint":fingerprint}
                snapshots[name]=fingerprint
            status[name]={"ok":bool(found or blocks),"count":found,"url":url,"name":name,"page_monitored":bool(blocks)}
        except (requests.RequestException,ValueError) as exc:
            status[name]={"ok":False,"url":url,"name":name,"error":type(exc).__name__}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"checked_at":now,"sources":status,"snapshots":snapshots,"items":sorted(archive.values(),key=lambda i:i["last_changed"],reverse=True)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__": main()
