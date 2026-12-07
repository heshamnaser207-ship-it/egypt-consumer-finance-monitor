"""Enrich archived news with dates explicitly published by the source."""
import json,re
from pathlib import Path
from datetime import date,datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from bs4 import BeautifulSoup
import requests

MONTHS="يناير فبراير مارس ابريل مايو يونيو يوليو اغسطس سبتمبر اكتوبر نوفمبر ديسمبر".split()
EN="january february march april may june july august september october november december".split()
def valid(y,m,d):
    try:
        v=date(int(y),int(m),int(d))
        return v.isoformat() if date(2000,1,1)<=v<=date.today() else ""
    except (ValueError,TypeError): return ""
def parse(text):
    t=str(text or "").lower().translate(str.maketrans("أإآ٠١٢٣٤٥٦٧٨٩","ااا0123456789"))
    t=re.sub(r"[\u064b-\u065f\u0670]", "", t)
    t=t.replace("،", ",")
    m=re.match(r"^\s*(20\d{2})-(\d{2})-(\d{2})(?:T|\s|$)",t,re.I)
    if m:return valid(*m.groups())
    names={n:i+1 for i,n in enumerate(MONTHS)}
    names.update({n:i+1 for i,n in enumerate(EN)})
    names.update({n[:3]:i+1 for i,n in enumerate(EN)})
    months="|".join(names)
    for pattern,rev in [(rf"\b(\d{{1,2}})\s+({months})\s*,?\s*(20\d{{2}})\b",False),(rf"\b({months})\s+(\d{{1,2}})\s*,?\s*(20\d{{2}})\b",True)]:
        m=re.search(pattern,t)
        if m:
            a,b,y=m.groups()
            return valid(y,names[a if rev else b],b if rev else a)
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
def enrich(item):
    if item.get("date_basis")=="publisher" and item.get("date"):return item
    if item.get("tag")=="رصد صحفي":
        if item.get("date"):item["date_basis"]="rss"
        return item
    if item.get("tag") in ("رصد أولي","تغيير صفحة"):return item
    # Only parse clearly labelled listing dates; never use filenames, crawl time, or decision year.
    title=item.get("title","")
    d=""
    if item.get("source")=="FRA" and item.get("tag") in ("خبر الهيئة","تنويه"):
        d=parse(title)
    elif re.search(r"اقرا اكثر|اقرأ أكثر|read more",title,re.I):
        d=parse(title)
    if d:
        item.update(date=d,date_basis="official_listing")
        return item
    url=item.get("url","")
    if urlsplit(url).scheme!="https" or urlsplit(url).path.lower().endswith((".pdf",".jpg",".png",".jpeg")):
        return item
    try:
        with requests.get(url,timeout=8,stream=True,headers={"User-Agent":"ConsumerFinanceMonitor/1.0"}) as r:
            r.raise_for_status()
            if urlsplit(r.url).hostname!=urlsplit(url).hostname: return item
            if "html" not in r.headers.get("Content-Type","").lower():return item
            raw=b""
            for chunk in r.iter_content(65536):
                raw+=chunk
                if len(raw)>2_000_000:return item
            d=metadata(BeautifulSoup(raw,"html.parser"))
            if d:item.update(date=d,date_basis="publisher")
    except (requests.RequestException,ValueError):pass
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
