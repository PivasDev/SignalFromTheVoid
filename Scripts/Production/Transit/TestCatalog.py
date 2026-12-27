"""Offline regression test for the authored local catalogue, using a fresh Edge context."""
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
from Run import DOC,LAB
from Delivery import read
source=DOC/'Catalog.html'
spec=read(DOC/'Checks/Summary.json')
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking'])
    for w,h in ((1512,982),(390,844)):
        page=browser.new_page(viewport={'width':w,'height':h},offline=True)
        issues=[]
        page.on('pageerror',lambda e:issues.append(str(e)))
        page.on('requestfailed',lambda r:issues.append(r.url) if r.failure!='net::ERR_ABORTED' else None)
        page.goto(source.as_uri(),wait_until='load')
        assert page.locator('.card').count()==spec['models'],issues
        assert page.locator('.mat').count()==9
        assert page.locator('#stills button').count()==21 and page.locator('#debug button').count()==20
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
        links=page.locator('[src],[href]').evaluate_all("els=>els.map(e=>e.getAttribute('src')||e.getAttribute('href'))")
        for s in links:
            if s.startswith('#'):
                assert page.locator(s).count()==1,s
            else:
                assert (DOC/unquote(s)).is_file(),s
        page.screenshot(path=str(LAB/f'Catalogue-{w}.png'))
        for k in (1,0):
            page.locator('[data-day="1"]').click()
            page.locator(f'[data-pose="{k}"]').click()
            assert page.locator('#main').get_attribute('src').startswith('UE/'+('11' if k else '06'))
        page.locator('#large').click()
        assert page.locator('dialog[open] img').count()==1
        page.keyboard.press('ArrowRight')
        assert '07_Portal' in page.locator('#content img').get_attribute('src')
        page.keyboard.press('Escape')
        for group,n in spec['groups'].items():
            page.locator(f'[data-filter="{group}"]').click()
            assert page.locator('.card').count()==n
        page.locator('[data-filter="All"]').click()
        page.locator('#q').fill('SM_FuseBank')
        assert page.locator('.card').count()==1
        page.locator('.card').click()
        assert page.locator('[download]').count()==2
        for link in page.locator('[download]').all():
            assert (DOC/link.get_attribute('href')).is_file()
        page.wait_for_function("document.querySelector('#content img').naturalWidth>0")
        page.screenshot(path=str(LAB/f'Bank-{w}.png'))
        page.locator('#close').click()
        page.locator('#q').fill('zzzzzz')
        page.locator('#reset').click()
        assert page.locator('.card').count()==66
        page.locator('#debug button').nth(10).click()
        assert '10_lit' in page.locator('#content img').get_attribute('src')
        page.locator('#close').click()
        assert not issues,issues
        print('PASS',w,len(links),'references')
        page.close()
    browser.close()
