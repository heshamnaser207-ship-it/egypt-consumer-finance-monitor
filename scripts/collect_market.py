import json, hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import requests
from bs4 import BeautifulSoup
import re

# Public company pages only; expand after checking official licensing register.
SOURCES = {"Valu":"https://www.valugroup.com/", "Contact":"https://contact.eg/en/media", "Souhoola":"https://www.souhoola.com/", "Aman":"https://aman.eg/"}
OUT = Path("data/market.json")
PATTERN = re.compile(r"offer|promotion|campaign|news|partnership|financ|installment|consumer|عرض|عروض|خصم|تقسيط|شراكة|أخبار", re.I)
def main():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    old = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"items":[]}
    archive = {i["url"]:i for i in old["items"]}
    status = {}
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
                if p.scheme!="https" or p.hostname!=urlsplit(r.url).hostname or len(title)<18 or not PATTERN.search(title): continue
                if link.rstrip("/")==r.url.rstrip("/"): continue
                previous=archive.get(link,{})
                digest=hashlib.sha256(title.encode()).hexdigest()
                archive[link]={"url":link,"title":title[:280],"desc":"مادة مرصودة من موقع الشركة؛ راجع المصدر لمعرفة الشروط والتاريخ.","source":name,"type":"سوق","tag":"مستجدات الشركات","first_seen":previous.get("first_seen",now),"last_changed":previous.get("last_changed",now) if previous.get("fingerprint")==digest else now,"fingerprint":digest}
                found+=1
            status[name]={"ok":bool(found),"count":found,"url":url,"name":name}
        except (requests.RequestException,ValueError) as exc:
            status[name]={"ok":False,"url":url,"name":name,"error":type(exc).__name__}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"checked_at":now,"sources":status,"items":sorted(archive.values(),key=lambda i:i["last_changed"],reverse=True)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__": main()
