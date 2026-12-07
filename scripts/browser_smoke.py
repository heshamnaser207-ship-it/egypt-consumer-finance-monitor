"""Render the actual dashboard with its collected JSON, not a mock UI."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright

def main():
    server=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
    Thread(target=server.serve_forever,daemon=True).start()
    base="http://127.0.0.1:"+str(server.server_port)+"/"
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            try:
                for name,w,h in (("mobile",360,800),("desktop",1366,900)):
                    page=browser.new_page(viewport={"width":w,"height":h},device_scale_factor=1)
                    errors=[]
                    page.on("pageerror",lambda error:errors.append(str(error)))
                    page.goto(base,wait_until="networkidle")
                    page.wait_for_function("document.querySelector('#companyCount').innerText !== '—'")
                    assert "تعذر تحميل البيانات" not in page.locator("#monitorNotice").inner_text()
                    page.screenshot(path="/tmp/ecfm-browser-"+name+".png",full_page=False)
                    for tab in ("companies","compare","reg","watch","coverage","feed"):
                        page.locator("button[data-tab="+tab+"]").click()
                        assert page.locator("#"+tab).is_visible()
                        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth+2"),"Horizontal page overflow: "+name+" "+tab
                    page.locator("#period").select_option("all")
                    page.locator("#search").fill("zzzz-no-news-998")
                    assert "لا توجد نتائج" in page.locator("#items").inner_text()
                    page.locator("#resetFilters").click()
                    with page.expect_download() as download:
                        page.locator("#exportCsv").click()
                    assert download.value.suggested_filename.endswith(".csv")
                    assert not errors,errors
                    print("Browser test passed:",name,w,h)
                    page.close()
            finally:browser.close()
    finally:server.shutdown()
if __name__=="__main__":main()
