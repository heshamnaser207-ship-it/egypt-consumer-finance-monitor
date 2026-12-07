import sys,unittest
sys.path.insert(0,"scripts")
from enrich_dates import parse,terms,metadata
from collect_fra import own_context,decision_context
from bs4 import BeautifulSoup

class Quality(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(parse("الخميس 14 ديسمبر، 2023"),"2023-12-14")
        self.assertEqual(parse("سبتمبر 5, 2026"),"2026-09-05")
        self.assertEqual(parse("٢٠٢٣-١٢-١٤"),"2023-12-14")
        self.assertEqual(parse("قرار رقم 174 لسنة 2026"),"")
        self.assertEqual(parse("2026-02-31"),"")
    def test_metadata(self):
        soup=BeautifulSoup('<meta property="article:published_time" content="2026-11-23T01:00:00Z"><meta property="article:modified_time" content="2026-12-07T01:00:00Z">',"html.parser")
        self.assertEqual(metadata(soup),"2026-11-23")
    def test_decision(self):
        title="قرار رقم (3479) لسنة 2026"
        raw=title+" بشأن تجديد قيد شركة للتقييم العقاري. قرار رقم (3347) لسنة 2026 بشأن التمويل الاستهلاكي"
        self.assertNotIn("3347",own_context(title,raw))
        soup=BeautifulSoup('<li><a href="a">'+title+'</a><p>بشأن تجديد قيد شركة للتقييم العقاري.</p></li><li><a href="b">قرار رقم (3347) لسنة 2026</a><p>بشأن التمويل الاستهلاكي</p></li>',"html.parser")
        self.assertNotIn("التمويل الاستهلاكي",decision_context(soup.a,title))
    def test_terms(self):
        result=terms("تقسيط حتى 24 شهر بدون مقدم 0% فوائد")
        self.assertIn("مدة التقسيط",result)
        self.assertIn("المقدم",result)
        self.assertIn("الفائدة",result)
        self.assertNotIn("valid_until",result)
if __name__=="__main__":unittest.main()
