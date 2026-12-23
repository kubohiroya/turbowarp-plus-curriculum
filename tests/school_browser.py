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
        for subject,n in [('mext-i',24),('mext-ii',25),('mext-jhs-d',8)]:
            page.select_option('#subject',subject)
            expect(page.locator('#item option')).to_have_count(n)
            for i in range(n):
                key=page.select_option('#item',index=i)[0]
                expect(page.locator('#id')).to_contain_text('school-'+key+'　')
                assert page.locator('#task').inner_text()
                assert page.evaluate('document.documentElement.scrollWidth')<=width
                if key=='mext-jhs-d-1-a':
                    expect(page.locator('#memo')).to_have_value('測定表')
                else:
                    expect(page.locator('#memo')).to_have_value('')
        page.emulate_media(media='print')
        expect(page.locator('#note')).to_be_visible()
        page.emulate_media(media='screen')
        page.goto(base+'audit.html#mext-i')
        expect(page.locator('#status')).to_contain_text('部分対応 12')
        page.locator('a[href="school.html#mext-i-3-a-2"]').click()
        expect(page.locator('#task')).to_contain_text('空の作品')
        page.locator('#sourceInfo summary').click()
        expect(page.locator('#sources')).to_contain_text('固定版')
        page.goto(base+'index.html#items')
        page.select_option('select','mext-ii')
        page.fill('input','mext-ii-5')
        with page.expect_popup() as opened:
            page.locator('a[href="school.html#mext-ii-5"]').click()
        expect(opened.value.locator('#task')).to_contain_text('自分で発見')
        opened.value.close()
        print(width,'57 items OK',flush=True)
        page.goto(base+'school.html#SDF')
        for subject,n in [('SDF',39),('SE',127)]:
            page.select_option('#subject',subject)
            expect(page.locator('#item option')).to_have_count(n)
            for i in range(n):
                key=page.select_option('#item',index=i)[0]
                expect(page.locator('#id')).to_contain_text('dev-'+key+'　')
                assert page.evaluate('document.documentElement.scrollWidth')<=width,key
        for button,count in [('bad',4),('good',0)]:
            page.click('#'+button)
            expect(page.locator('#result')).to_contain_text(f'28通り中、違反 {count} 件')
        print(width,'166 items OK',flush=True)
        page.goto(base+'index.html')
        page.locator('a[href="school.html#IAS"]').click()
        expect(page.locator('#item option')).to_have_count(99)
        expect(page.locator('#case')).to_be_hidden()
        page.click('#inspect')
        expect(page.locator('#findings')).to_contain_text('不一致 4 件')
        for i in [1,4,5,9]:
            page.locator('#matrix input').nth(i).click()
        page.click('#inspect')
        expect(page.locator('#findings')).to_contain_text('12通りが一致')
        page.click('#restore')
        for i in range(99):
            key=page.select_option('#item',index=i)[0]
            expect(page.locator('#id')).to_contain_text('ias-'+key+'　')
            assert page.evaluate('document.documentElement.scrollWidth')<=width,key
            if key=='j17.IAS.digital-forensics.outcome9':
                expect(page.locator('#events li')).to_have_count(12)
                page.fill('#query','拒否')
                expect(page.locator('#events li')).to_have_count(2)
                expect(page.locator('#events li').first).to_have_attribute('value','6')
                page.fill('#query','')
        page.goto(base+'audit.html#IAS')
        key='j17.IAS.foundational-concepts-in-security.outcome3'
        page.fill('input',key)
        page.locator('a[href="school.html#'+key+'"]').click()
        expect(page.locator('#name')).to_have_text('本人確認と権限')
        print(width,'99 IAS items OK',flush=True)
        page.goto(base+'index.html')
        page.locator('a[href="school.html#IS"]').click()
        expect(page.locator('#item option')).to_have_count(80)
        expect(page.locator('#festival')).to_be_hidden()
        expect(page.locator('#case')).to_be_hidden()
        for i in range(80):
            key=page.select_option('#item',index=i)[0]
            expect(page.locator('#id')).to_contain_text('is-'+key+'　')
            if key=='j17.IS.basic-machine-learning.outcome5':
                expect(page.locator('#links a[href$="/pose/"]')).to_be_visible()
            if key=='j17.IS.basic-search-strategies.outcome1':
                expect(page.locator('#links a[href$="/map/"]')).to_be_visible()
            if key=='j17.IS.reasoning-under-uncertainty.outcome1':
                for n,answer in [('10','47.1%'),('50','88.9%'),('0','0.0%'),('100','100.0%')]:
                    page.select_option('#prior',n)
                    page.click('#reveal')
                    expect(page.locator('#posterior')).to_contain_text(answer)
            assert page.evaluate('document.documentElement.scrollWidth')<=width,key
        page.goto(base+'audit.html#IS')
        key='j17.IS.basic-search-strategies.outcome4'
        page.fill('input',key)
        page.locator('a[href="school.html#'+key+'"]').click()
        expect(page.locator('#name')).to_have_text('情報なし探索')
        print(width,'80 IS items OK',flush=True)
        page.goto(base+'index.html')
        page.locator('a[href="school.html#IM"]').click()
        expect(page.locator('#item option')).to_have_count(95)
        expect(page.locator('#guideAI')).to_be_hidden()
        for i in range(95):
            key=page.select_option('#item',index=i)[0]
            expect(page.locator('#id')).to_contain_text('im-'+key+'　')
            if key=='j17.IM.transaction-processing.outcome1':
                for mode,reason,after in [('duplicate','主キー','3件、日数あり 2件、合計 7日'),
                                          ('missing','外部キー','3件、日数あり 2件、合計 7日'),
                                          ('valid','COMMIT','4件、日数あり 4件、合計 14日')]:
                    page.select_option('#insert',mode)
                    page.click('#runLoan')
                    expect(page.locator('#loanReport')).to_contain_text(reason)
                    expect(page.locator('#loanReport')).to_contain_text('処理後　B2の貸出 '+after)
            assert page.evaluate('document.documentElement.scrollWidth')<=width,key
        page.goto(base+'audit.html#IM')
        key='j17.IM.query-languages.outcome2'
        page.fill('input',key)
        page.locator('a[href="school.html#'+key+'"]').click()
        expect(page.locator('#name')).to_have_text('表作成と集計')
        print(width,'95 IM items OK',flush=True)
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
