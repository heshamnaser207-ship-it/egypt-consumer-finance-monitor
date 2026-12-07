"""Enrich archived news with dates explicitly published by the source."""
import json,re,io
from pathlib import Path
from datetime import date,datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
import requests
from pypdf import PdfReader

MONTHS="يناير فبراير مارس ابريل مايو يونيو يوليو اغسطس سبتمبر اكتوبر نوفمبر ديسمبر".split()
EN="january february march april may june july august september october november december".split()
def valid(y,m,d,allow_future=False):
    try:
        v=date(int(y),int(m),int(d))
        return v.isoformat() if date(2000,1,1)<=v and (allow_future or v<=date.today()) else ""
    except (ValueError,TypeError): return ""
def parse(text,allow_future=False):
    t=str(text or "").lower().translate(str.maketrans("أإآ٠١٢٣٤٥٦٧٨٩","ااا0123456789"))
    t=re.sub(r"[\u064b-\u065f\u0670]", "", t)
    t=t.replace("،", ",").replace(" سنة ", " ")
    m=re.match(r"^\s*(20\d{2})-(\d{2})-(\d{2})(?:T|\s|$)",t,re.I)
    if m:return valid(*m.groups(),allow_future=allow_future)
    m=re.fullmatch(r"\s*(20\d{2})\s*/\s*(\d{1,2})\s*/\s*(\d{1,2})\s*",t)
    if m:return valid(*m.groups(),allow_future=allow_future)
    m=re.fullmatch(r"\s*(\d{1,2})\s*[/.-]\s*(\d{1,2})\s*[/.-]\s*(20\d{2})\s*",t)
    if m:return valid(m.group(3),m.group(2),m.group(1),allow_future=allow_future)
    names={n:i+1 for i,n in enumerate(MONTHS)}
    names.update({n:i+1 for i,n in enumerate(EN)})
    names.update({n[:3]:i+1 for i,n in enumerate(EN)})
    months="|".join(names)
    for pattern,rev in [(rf"\b(\d{{1,2}})\s+({months})\s*,?\s*(20\d{{2}})\b",False),(rf"\b({months})\s+(\d{{1,2}})\s*,?\s*(20\d{{2}})\b",True)]:
        m=re.search(pattern,t)
        if m:
            a,b,y=m.groups()
            return valid(y,names[a if rev else b],b if rev else a,allow_future=allow_future)
    return ""
def metadata(soup):
    dates=[]
    for e in soup.select('meta[property="article:published_time"],meta[name="datePublished"],meta[itemprop="datePublished"],[itemprop="datePublished"]'):
        d=parse(e.get("content") or e.get("datetime") or e.get_text(" ",strip=True))
        if d:dates.append(d)
    def walk(obj):
        if isinstance(obj,dict):
            typ=obj.get("@type",[])
            if isinstance(typ,str):typ=[typ]
            if any(t in ("Article","NewsArticle","BlogPosting","Report") for t in typ):
                d=parse(obj.get("datePublished"))
                if d:dates.append(d)
            for k in ("@graph","mainEntity"):
                if k in obj:walk(obj[k])
        elif isinstance(obj,list):
            for item in obj:walk(item)
    for e in soup.select('script[type="application/ld+json"]'):
        try:walk(json.loads(e.string or e.get_text()))
        except (ValueError,TypeError):pass
    for e in soup.select("time.published,time.entry-date:not(.updated),time[itemprop=datePublished]"):
        d=parse(e.get("datetime") or e.get_text(" ",strip=True))
        if d:dates.append(d)
    return dates[0] if dates and len(set(dates))==1 else ""
def compact(v):
    return " ".join(str(v or "").split())
def host(url):
    return (urlsplit(url).hostname or "").removeprefix("www.").lower()
def fetch_bytes(url, limit=5_000_000):
    with requests.get(url,timeout=(5,8),stream=True,headers={"User-Agent":"ConsumerFinanceMonitor/2.0"}) as r:
        r.raise_for_status()
        raw=bytearray()
        for chunk in r.iter_content(65536):
            raw.extend(chunk)
            if len(raw)>limit:return "", "", b""
        return r.url,r.headers.get("Content-Type","").lower(),bytes(raw)
def terms(text):
    t=compact(text).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩","0123456789"))
    out={}
    pats={
      "مدة التقسيط":r"(?:(?:تقسيط|تمويل|سداد|اقساط|أقساط)\s*(?:على|لمدة|لفترة|تصل مدته إلى)?\s*(?:حتى|تصل إلى|لمدة)?\s*\d{1,3}\s*(?:شهرًا|شهراً|شهر|أشهر|اشهر|سنة|سنوات)|(?:install(?:ments?)?|repay(?:ment)?|financing)\s+(?:over |up to |for )?\d{1,3}\s*months?\b|\d{1,3}\s*monthly installments\b)",
      "المقدم":r"(?:بدون مقدم|دون مقدم|0\s*%\s*(?:مقدم|down payment)|no down payment|\d{1,2}\s*%\s*(?:مقدم|down payment))",
      "الفائدة":r"(?:بدون فوائد|دون فوائد|0\s*%\s*(?:فوائد|interest)|zero interest|interest.free|(?:\d+(?:\.\d+)?)\s*%\s*(?:monthly interest|annual interest|فائدة|فوائد))",
      "الرسوم":r"(?:بدون مصاريف(?: إدارية)?|دون مصاريف(?: إدارية)?|0\s*%\s*(?:مصاريف(?: إدارية)?|(?:admin(?:istrative)?\s+)?fees)|no (?:administrative |admin )?fees)",
      "الخصم / الكاش باك":r"(?:خصم|كاش باك|discount|cashback)\s*(?:يصل إلى|حتى|up to)?\s*\d{1,3}\s*[%٪]|(?:\d{1,3})\s*[%٪]\s*(?:خصم|كاش باك|discount|cashback)"
    }
    for label,p in pats.items():
        m=re.search(p,t,re.I)
        if m:out[label]=m.group()[:90]
    # Explicit offer validity only; no assumptions based on publication.
    m=re.search(r"(?:offer is valid (?:on|until|through)|offer valid (?:on|until)|العرض (?:ساري|سار|صالح) (?:حتى|يوم)|ينتهي العرض (?:يوم|في))\s*([^.!؟\n]{3,75})",t,re.I)
    if m:
        d=parse(m.group(1),allow_future=True)
        if d:out["valid_until"]=d
    return out
def document_dates(raw):
    out={}
    try:
        reader=PdfReader(io.BytesIO(raw),strict=False)
        text="\n".join((p.extract_text() or "") for p in reader.pages[:3])
        if len(reader.pages)>3:text+="\n"+(reader.pages[-1].extract_text() or "")
        t=compact(text).translate(str.maketrans("أإآ٠١٢٣٤٥٦٧٨٩","ااا0123456789"))
        # Publication date only when explicitly in the Official Gazette heading.
        m=re.search(r"(?:الوقائع المصري[هة]|الجريد[هة] الرسمي[هة]).{0,100}?(?:في|فى)\s+(.{4,70})",t)
        if m:
            d=parse(m.group(1))
            if d:out.update(date=d,date_basis="official_gazette")
        # Issuance is a separate field; use a labelled header, not a date in a recital.
        header=t[:350]
        m=re.search(r"بتاريخ\s+(20\d{2}\s*/\s*\d{1,2}\s*/\s*\d{1,2}|\d{1,2}\s*[/]\s*\d{1,2}\s*[/]\s*20\d{2})",header)
        if m:
            value=m.group(1);p=[int(x.strip()) for x in value.split("/")]
            d=valid(*p) if p[0]>=2000 else valid(p[2],p[1],p[0])
            if d:out["issued_date"]=d
        if re.search(r"يعمل بهذا القرار\s+(?:اعتبارا\s+)?من تاريخ صدوره",t):
            out["effective_rule"]="من تاريخ صدوره"
        elif re.search(r"يعمل بهذا القرار\s+(?:اعتبارا\s+)?من اليوم التالي لتاريخ نشره",t):
            out["effective_rule"]="اليوم التالي لتاريخ نشره"
    except Exception:
        # Image-only, encrypted or malformed documents remain explicitly undated.
        pass
    return out
def enrich(item):
    tag=item.get("tag","")
    if tag in ("رصد أولي","تغيير صفحة") or item.get("offer_id"):return item
    title=item.get("title","")
    saved_terms=item.get("terms",{}).copy()
    duration=saved_terms.get("مدة التقسيط","")
    if duration and "مدة التقسيط" not in terms(duration):
        saved_terms.pop("مدة التقسيط")
    item["terms"]={**saved_terms,**terms(title)}
    url=item.get("url","")
    is_press=tag=="رصد صحفي"
    if is_press and item.get("date") and not item.get("date_basis"):item["date_basis"]="rss"
    if urlsplit(url).scheme!="https":return item
    if item.get("source")=="FRA" and tag in ("خبر الهيئة","تنويه"):
        d=parse(title)
        if d and item.get("date_basis")!="publisher":item.update(date=d,date_basis="official_listing")
    elif re.search(r"اقرا اكثر|اقرأ أكثر|read more",title,re.I):
        d=parse(title)
        if d and item.get("date_basis")!="publisher":item.update(date=d,date_basis="official_listing")
    if urlsplit(url).path.lower().endswith((".jpg",".png",".jpeg")):return item
    # Cache successful source extraction; retry when article changes or has no date.
    if item.get("enriched_fingerprint")==item.get("fingerprint") and item.get("date_basis") in {"publisher","official_gazette"}:
        return item
    try:
        requested=item.get("direct_url") or url
        target,ctype,raw=fetch_bytes(requested)
        if not raw:return item
        allowed=host(item.get("publisher_url","")) if is_press else host(url)
        if not allowed or host(target)!=allowed:return item
        if is_press and host(target)!="news.google.com":item["direct_url"]=target
        if "pdf" in ctype or urlsplit(target).path.lower().endswith(".pdf"):
            if item.get("source")=="FRA":
                item.update(document_dates(raw))
            return item
        if "html" not in ctype:return item
        soup=BeautifulSoup(raw,"html.parser")
        d=metadata(soup)
        if d:item.update(date=d,date_basis="publisher")
        elif item.get("date_basis")!="publisher":
            for e in soup.select("article time[datetime],.publish-date,.published-date,.entry-date:not(.updated)"):
                d=parse(e.get("datetime") or e.get_text(" ",strip=True))
                if d:
                    item.update(date=d,date_basis="publisher");break
        # Do not replace official decision number or trusted headlines with generic site branding.
        if item.get("source")!="FRA" and not is_press:
            h=soup.select_one('meta[property="og:title"]')
            headline=compact(h.get("content","")) if h else ""
            if not headline:
                h=soup.select_one("article h1,main h1,h1")
                headline=compact(h.get_text(" ",strip=True)) if h else ""
            if 15<=len(headline)<=300 and not re.search(r"^(?:news|home|media|الرئيسية|اخبار|أخبار)$",headline,re.I):
                item["article_title"]=headline
        main=soup.select_one("article,main,.entry-content")
        excerpt=soup.select_one('meta[name="description"],meta[property="og:description"]')
        if excerpt and len(compact(excerpt.get("content","")))>=30:
            item["source_excerpt"]=compact(excerpt.get("content",""))[:180]
        if main and item.get("source")!="FRA":
            t=compact(main.get_text(" ",strip=True))
            if tag=="عرض موثق" or re.search(r"عرض|offer|تقسيط|installment|cashback|خصم",item.get("article_title",title),re.I):
                item["terms"]={**item.get("terms",{}),**terms(t[:8000])}
        item["enriched_fingerprint"]=item.get("fingerprint")
    except (requests.RequestException,ValueError,TypeError):
        pass
    return item
def main():
    for name in ("fra","market","press"):
        p=Path("data")/(name+".json")
        data=json.loads(p.read_text(encoding="utf8"))
        with ThreadPoolExecutor(max_workers=5) as pool:
            data["items"]=list(pool.map(enrich,data["items"]))
        p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        print(name,"dated",sum(bool(i.get("date")) for i in data["items"]),"/",len(data["items"]))
if __name__=="__main__":main()
