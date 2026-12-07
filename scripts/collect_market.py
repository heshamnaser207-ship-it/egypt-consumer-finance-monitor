import json, hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import quote
from enrich_dates import parse, terms
from playwright.sync_api import sync_playwright, Error as BrowserError

# Public company pages only; expand after checking official licensing register.
SOURCES = {
    "Valu":"https://valugroup.com/investor-relations",
    "Contact":"https://contact.eg/en/media",
    "Souhoola":"https://www.souhoola.com/",
    "Aman":"https://aman.eg/",
    "Halan":"https://halan.com/personal-lending/",
    "One Finance":"https://onefinance.com.eg/",
    "Fawry (group)":"https://www.fawry.com/investor-relations/press-releases/",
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
    "One Finance - news":"https://onefinance.com.eg/about-us/news",
    "Jameel Finance - news":"https://jameelfinance.com.eg/en/posts/",
    "Forsa - offers":"https://forsaegypt.com/en/offers",
    "Valu - EFG announcements":"https://www.efgholding.com/en/media/news",
}
OUT = Path("data/market.json")
PATTERN = re.compile(r"offer|promotion|campaign|news|partnership|financ|install|consumer|securiti|bonds|launch|عرض|عروض|خصم|تقسيط|شراكة|أخبار|تمويل|توريق|سندات|إطلاق", re.I)
def hostname(u):
    return (urlsplit(u).hostname or "").lower().removeprefix("www.")
def useful(html):
    s=BeautifulSoup(html,"html.parser")
    for n in s.select("nav,header,footer,script,style"):n.decompose()
    return bool(PATTERN.search(s.get_text(" ",strip=True)))
def browser_html(browser,url):
    page=browser.new_page(java_script_enabled=True)
    try:
        response=page.goto(url,wait_until="domcontentloaded",timeout=15000)
        if not response or response.status>=400 or hostname(page.url)!=hostname(url):
            raise ValueError("Browser HTTP or domain error")
        try:page.wait_for_function("""() => document.body && document.body.innerText.length > 600""",timeout=6000)
        except BrowserError:pass
        html=page.content()
        if not useful(html):raise ValueError("No relevant visible content")
        return page.url,html
    finally:page.close()
def offer_records(soup,url,now,old):
    result={}
    for h in soup.select("h5,h4,h3"):
        merchant=" ".join(h.get_text(" ",strip=True).split())
        if not merchant or len(merchant)>80:continue
        for parent in list(h.parents)[:5]:
            if len(parent.select("h5,h4,h3"))!=1:break
            t=" ".join(parent.get_text(" ",strip=True).split())
            match=re.search(r"\bExpires\s+(\d{1,2}\s+[A-Za-z]+\s+20\d{2})",t,re.I)
            phrase=re.search(r"\bInstall\s+(?:up to|over)?\s*\d{1,3}\s+months?\b.{0,100}?(?=\bExpires\b)",t,re.I)
            if not match or not phrase:continue
            until=parse(match.group(1),allow_future=True)
            if not until:continue
            detail=phrase.group().strip()
            key=hashlib.sha256((merchant+"|"+detail+"|"+until).encode()).hexdigest()
            identity=url+"#offer-"+key[:16]
            prev=old.get(identity,{})
            offer_terms=terms(detail)
            offer_terms["valid_until"]=until
            if re.search(r"triple zero",detail,re.I):
                offer_terms["المقدم"]="Triple zero — راجع شروط العرض"
            result[identity]={"url":url,"offer_id":key,"archive_key":identity,"title":"عرض فرصة لدى "+merchant+" — "+detail,"source":"Forsa - offers","type":"سوق","tag":"عرض موثق","desc":"عرض منشور في قائمة عروض فرصة؛ تاريخ النشر غير معلن. تاريخ الانتهاء مستقل.","date":"","terms":offer_terms,"first_seen":prev.get("first_seen",now),"last_changed":prev.get("last_changed",now),"fingerprint":key}
            break
    return result
def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        try:collect(browser)
        finally:browser.close()
def collect(browser):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    old = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"items":[]}
    archive = {i.get("archive_key",i["url"]):i for i in old["items"]}
    status = {}
    snapshots = dict(old.get("snapshots",{}))
    for name, url in SOURCES.items():
        try:
            method="html"
            try:
                r=requests.get(url,timeout=(6,10),headers={"User-Agent":"ConsumerFinanceMonitor/2.0"})
                r.raise_for_status()
                if hostname(r.url)!=hostname(url):raise ValueError("Unexpected redirect")
                page_url,html=r.url,r.text
                if not useful(html):
                    page_url,html=browser_html(browser,url)
                    method="browser"
            except (requests.exceptions.ConnectionError,requests.exceptions.Timeout):
                # Retry ordinary connection problems using the browser, never bypass TLS or login.
                page_url,html=browser_html(browser,url)
                method="browser"
            soup=BeautifulSoup(html,"html.parser")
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
                link=urljoin(page_url,a["href"]).split("#")[0]
                p=urlsplit(link)
                if p.scheme!="https" or (p.hostname or "").removeprefix("www.")!=(urlsplit(page_url).hostname or "").removeprefix("www.") or len(title)<18 or not PATTERN.search(title): continue
                if link.rstrip("/")==page_url.rstrip("/"): continue
                if name=="Valu - EFG announcements" and not re.search(r"valu|فاليو|ڤاليو",title,re.I):continue
                previous=archive.get(link,{})
                digest=hashlib.sha256(title.encode()).hexdigest()
                archive[link]={"url":link,"title":title[:280],"desc":"مادة مرصودة من موقع الشركة؛ راجع المصدر لمعرفة الشروط والتاريخ.","source":name,"type":"سوق","tag":"مستجدات الشركات","first_seen":previous.get("first_seen",now),"last_changed":previous.get("last_changed",now) if previous.get("fingerprint")==digest else now,"fingerprint":digest}
                if previous.get("date") and previous.get("date_basis"):
                    archive[link].update({k:previous[k] for k in ("date","date_basis","article_title","source_excerpt","terms") if k in previous})
                found+=1
            if name=="Forsa - offers":
                # The individual offer cards have no separate public URL; preserve stable identities.
                offers=offer_records(soup,page_url,now,archive)
                archive.update(offers)
                found+=len(offers)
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
            status[name]={"ok":bool(found or blocks),"count":found,"url":url,"name":name,"page_monitored":bool(blocks),"method":method}
        except (requests.RequestException,ValueError,BrowserError) as exc:
            status[name]={"ok":False,"url":url,"name":name,"error":type(exc).__name__, "http_status":exc.response.status_code if isinstance(exc,requests.HTTPError) and exc.response is not None else None}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"checked_at":now,"sources":status,"snapshots":snapshots,"items":sorted(archive.values(),key=lambda i:i["last_changed"],reverse=True)},ensure_ascii=False,indent=2)+"\n",encoding="utf8")
if __name__=="__main__": main()
