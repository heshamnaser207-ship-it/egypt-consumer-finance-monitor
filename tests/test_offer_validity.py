import sys,unittest
sys.path.insert(0,"scripts")
from enrich_dates import parse
from collect_market import offer_records
from bs4 import BeautifulSoup
class Offers(unittest.TestCase):
    def test_future_date_only_for_expiry(self):
        self.assertEqual(parse("31 December 2099"),"")
        self.assertEqual(parse("31 December 2099",allow_future=True),"2099-12-31")
    def test_offers_do_not_borrow_neighboring_terms(self):
        s=BeautifulSoup('<div><h5>Shop A</h5><p>Install up to 12 months 0% admin fees</p><p>Expires 31 December 2099</p></div><div><h5>Shop B</h5><p>Install up to 24 months 0% interest</p><p>Expires 15 December 2099</p></div>',"html.parser")
        offers=offer_records(s,"https://example.org/offers","2026-12-07T00:00:00Z",{})
        self.assertEqual(len(offers),2)
        for item in offers.values():
            self.assertEqual(item["date"],"")
            self.assertTrue(item["terms"]["valid_until"].startswith("2099"))
if __name__=="__main__":unittest.main()
