"""Test the built site with python tests/school_browser.py after running scripts/site.py."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import expect, sync_playwright


def verify(browser,base):
    page=browser.new_page(locale='ja-JP')
    page.set_default_navigation_timeout(90000)
    expect.set_options(timeout=30000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    for width in (360,1366):
        page.set_viewport_size({'width':width,'height':820})
        page.goto(base+'index.html')
        page.locator('a[href="school.html"]').click()
        expect(page.locator('#item option')).to_have_count(8)
        page.select_option('#mode','alternative')
        page.select_option('#mark1','2')
        page.select_option('#mark2','2')
        page.fill('#memo','測定表')
        expect(page.locator('#feedback')).to_contain_text('保留')
        page.select_option('#mode','full')
        expect(page.locator('#feedback')).to_contain_text('4 / 4')
        for area,n in [('mext-i',23),('mext-ii',23),('SDF',32),('SE',63),('IAS',16),('IS',19),('IM',15)]:
            page.select_option('#subject',area)
            expect(page.locator('#item option')).to_have_count(n)
            expect(page.locator('#task')).not_to_be_empty()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.locator('#festival,#checkout,#library').count()==0
        page.goto(base+'school.html#j17.SE.formal-methods.outcome2')
        page.click('#bad')
        expect(page.locator('#result')).to_contain_text('28通り')
        page.click('#good')
        expect(page.locator('#result')).to_contain_text('違反 0')
        page.fill('#memo','同じ作品')
        page.goto(base+'school.html#j17.SE.formal-methods.outcome4')
        expect(page.locator('#sources')).to_contain_text('参照項目　j17.SE.formal-methods.outcome4')
        expect(page.locator('#memo')).to_have_value('同じ作品')
        page.goto(base+'school.html#j17.IS.reasoning-under-uncertainty.outcome1')
        page.click('#reveal')
        expect(page.locator('#posterior')).not_to_be_empty()
        expect(page.locator('#case')).to_be_hidden()
        page.goto(base+'school.html#j17.IM.query-languages.outcome2')
        expect(page.locator('#results article')).to_have_count(1)
        expect(page.locator('#results')).to_contain_text('教材の扱い　C')
        expect(page.locator('#results a[href*="school.html"]')).to_have_count(0)
        page.goto(base+'audit.html')
        page.select_option('#category','B')
        expect(page.locator('#results article')).to_have_count(30)
        expect(page.locator('#results a[href*="school.html"]')).to_have_count(30)
        print(width,'OK')
    assert not errors,errors
    page.close()


if __name__=='__main__':
    folder=Path(__file__).resolve().parents[1]/'build/site'
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(folder)))
    Thread(target=server.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        verify(browser,'http://127.0.0.1:%d/'%server.server_port)
        browser.close()
