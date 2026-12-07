"""Collect public FRA listings; keep archive on partial failures."""
import json, re, hashlib
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit, urlunsplit
from bs4 import BeautifulSoup
import requests

SOURCES = {
    "news": "https://fra.gov.eg/news/",
    "notices": "https://fra.gov.eg/تعميمات-ومنشورات/",
    "legislation": "https://fra.gov.eg/تشريعات-أنشطة-التمويلي-غير-المصرفي-2/?description_search=&filtered_type=all&filtered_year=all&taxonomy_filter=%25d8%25aa%25d8%25b4%25d8%25b1%25d9%258a%25d8%25b9%25d8%25a7%25d8%25aa-%25d8%25a7%25d9%2584%25d8%25aa%25d9%2585%25d9%2588%25d9%258a%25d9%2584-%25d8%25a7%25d9%2584%25d8%25a7%25d8%25b3%25d8%25aa%25d9%2587%25d9%2584%25d8%25a7%25d9%2583%25d9%258a",
    "licenses": "https://fra.gov.eg/قرارات-سجلات-التمويل/",
}
OUT = Path("data/fra.json")
KEY = re.compile(r"تمويل\s+(?:ال)?ا[ل]?ستهلاك[يى]|تمويل\s+غير\s+المصرف[يى]|تمويل\s+غير\s+مصرف[يى]|consumer finance|أنشطة التمويل غير المصرف", re.I)
def clean(s):
    return " ".join(s.split())
def official(url):
    p = urlsplit(url)
    return p.scheme == "https" and p.hostname in {"fra.gov.eg", "www.fra.gov.eg"}
def canonical(url):
    p = urlsplit(url)
    return urlunsplit(("https", "fra.gov.eg", p.path.rstrip("/"), p.query, ""))
DECISION = re.compile(r"(?:قرار\s+(?:(?:مجلس\s+إدارة|رئيس)\s+الهيئة\s+)?(?:رقم\s*)?|كتاب\s+دوري\s+رقم\s*)\(?\s*[\d٠-٩]+\s*\)?\s*لسن[هة]\s*[\d٠-٩]+", re.I)
def own_context(title, text):
    # A listing must never borrow another decision's subject.
    matches=list(DECISION.finditer(text))
    if len(matches)>1:
        first=matches[0].group()
        for m in matches[1:]:
            if m.group()!=first:
                text=text[:m.start()]
                break
    if title in text:
        text=text[text.index(title):]
    parts=text.split(title)
    if len(parts)>2:
        text=title+parts[1]
    return clean(text)
def decision_context(a,title):
    best=title
    for parent in list(a.parents)[:4]:
        if len(parent.select("a[href]"))!=1: break
        t=clean(parent.get_text(" ",strip=True))
        if len(t)<=850 and len(t)>len(best):
            best=t
        if parent.name=="li": break
    if len(best)<=len(title)+4:
        for sib in (a.find_next_sibling(),a.parent.find_next_sibling()):
            if sib is None or sib.select_one("a[href]") or sib.name=="a":continue
            t=clean(sib.get_text(" ",strip=True))
            if t and len(t)<=700 and not DECISION.search(t) and re.match(r"^(?:بشأن|بشان|الموافقة|تجديد|منح|قيد|مد|إلغاء|الغاء|وقف|ضوابط|تعديل|الزام|إلزام|الترخيص)",t):
                best=title+" "+t
                break
    return own_context(title,best)
def extract(html, url, kind, now):
    soup = BeautifulSoup(html, "html.parser")
    if "request rejected" in soup.get_text(" ", strip=True).lower() or "not authorized to access" in soup.get_text(" ", strip=True).lower():
        raise ValueError("Access rejected")
    for tag in soup.select("nav, header, footer, script, style, .menu, .mobile-menu"):
        tag.decompose()
    items, candidates = {}, 0
    for a in soup.select("a[href]"):
        link = urljoin(url, a["href"])
        if not official(link) or canonical(link) == canonical(url):
            continue
        title = clean(a.get_text(" ", strip=True))
        if not title or len(title) < 12:
            continue
        if kind in {"legislation", "licenses"}:
            if not ((".pdf" in urlsplit(link).path.lower() or "/regulations/" in urlsplit(link).path or "/financing/" in urlsplit(link).path) or re.search(r"قرار|كتاب دوري|تعميم|قانون", title)):
                continue
            if not re.search(r"قرار|كتاب دوري|تعميم|قانون", title):
                continue
            candidates += 1
            context = decision_context(a,title)
        else:
            if kind == "news" and "/fra_news/" not in urlsplit(link).path:
                continue
            if kind == "notices" and len(title) < 30:
                continue
            candidates += 1
            context = title
        if not KEY.search(context.replace("أ", "ا").replace("إ", "ا")) and not KEY.search(context):
            continue
        # Never infer publication date from discovery or the year of a decision.
        key = canonical(link)
        digest = hashlib.sha256(context.encode()).hexdigest()
        items[key] = dict(url=link, title=title[:280], desc=(context[:350] if context != title else "راجع المصدر الرسمي للتفاصيل."), source="FRA", type="تنظيمي", tag={"news":"خبر الهيئة","notices":"تنويه","legislation":"تشريع","licenses":"ترخيص"}[kind], first_seen=now, fingerprint=digest)
    if not candidates:
        raise ValueError("No matching entries; listing may have changed or access failed")
    return items

def main():
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}
    archive = {}
    for x in old["items"]:
        if x.get("tag") in {"تشريع","ترخيص"}:
            x["desc"]=own_context(x["title"],x.get("desc",""))
            if not KEY.search(x["desc"]) and x.get("tag")=="ترخيص":
                continue
        archive[canonical(x["url"])]=x
    status = {}
    for kind, url in SOURCES.items():
        try:
            response = requests.get(url, timeout=25, headers={"User-Agent":"ConsumerFinanceMonitor/1.0 (public listings)"})
            response.raise_for_status()
            if not official(response.url):
                raise ValueError("Unexpected redirect")
            entries = extract(response.text, response.url, kind, now)
            for key, item in entries.items():
                previous = archive.get(key, {})
                item["first_seen"] = previous.get("first_seen", now)
                item["last_changed"] = previous.get("last_changed", now) if previous.get("fingerprint") == item["fingerprint"] else now
                if previous.get("date") and previous.get("date_basis") in {"publisher","official_listing","official_gazette"}:
                    item.update({k:previous[k] for k in ("date","date_basis") if k in previous})
                archive[key] = item
            status[kind] = {"ok": True, "count":len(entries), "url":url}
        except (requests.RequestException, ValueError) as exc:
            print(kind, str(exc))
            status[kind] = {"ok":False, "url":url, "error":type(exc).__name__}
    OUT.parent.mkdir(exist_ok=True)
    data = {"checked_at":now, "sources":status, "items":sorted(archive.values(),key=lambda x:x.get("last_changed",""),reverse=True)}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(status,ensure_ascii=False))
    return any(s["ok"] for s in status.values())

if __name__ == "__main__":
    main()
