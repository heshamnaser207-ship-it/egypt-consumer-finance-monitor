import json,re
from pathlib import Path
from datetime import datetime,timezone
from urllib.parse import urljoin,urlsplit
import requests
from bs4 import BeautifulSoup

BASE="https://fra.gov.eg/سجلات-لشركات-التمويل/"
PARAMS={"description_search":"","filtered_type":"consumer-finance","taxonomy_filter":"financing_operating_companies"}
OUT=Path("data/companies.json")

def main():
    old=json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {"companies":[]}
    records=[]
    try:
        for page in range(1,11):
            url=BASE if page==1 else BASE+"page/"+str(page)+"/"
            r=requests.get(url,params=PARAMS,timeout=30)
            r.raise_for_status()
            soup=BeautifulSoup(r.text,"html.parser")
            rows=[]
            for tr in soup.select("tr"):
                cells=tr.find_all("td",recursive=False)
                if len(cells)<3: continue
                n,name,date=[" ".join(c.get_text(" ",strip=True).split()) for c in cells[:3]]
                if not n.isdecimal() or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",date): continue
                a=cells[1].find("a",href=True)
                link=urljoin(r.url,a["href"]) if a else BASE
                if urlsplit(link).hostname!="fra.gov.eg": link=BASE
                rows.append({"number":int(n),"name":name,"date":date,"url":link})
            if not rows or rows[0]["number"]!=len(records)+1: raise ValueError("Unexpected register pagination")
            records.extend(rows)
            if len(rows)<20: break
        else: raise ValueError("Pagination limit reached")
        if [x["number"] for x in records]!=list(range(1,len(records)+1)): raise ValueError("Incomplete register")
        old={"companies":records,"ok":True}
    except (requests.RequestException,ValueError) as exc:
        print("Registry error",exc)
        old["ok"]=False
    old["checked_at"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    old["source"]=BASE
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(old,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("Registry",old["ok"],len(old["companies"]))
if __name__=="__main__": main()
