"""Exercise the local comparison page in a clean browser, including the narrow layout."""
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[3]
gallery=ROOT/'docs/Production/Environment/Checkpoint/Review.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',headless=True)
    for width,height in ((1440,900),(395,856)):
        page=browser.new_page(viewport={'width':width,'height':height})
        errors=[]
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto(gallery.as_uri())
        def check(name):
            page.locator('#picture').evaluate('i=>i.decode()')
            assert name in page.locator('#picture').get_attribute('src'),name
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        check('01_Wide')
        for n in range(1,10):
            page.keyboard.press(str(n))
            check('0'+str(n)+'_')
        page.keyboard.press('Space')
        check('Reserve')
        page.keyboard.press('b')
        check('Views/Landing')
        page.keyboard.press('b')
        check('07_Landing')
        for button,source in [('hall','ConceptHall'),('phone','ConceptCall'),('eco','Eco720'),('live','01_Wide')]:
            page.locator('#'+button).click()
            check(source)
        page.locator('a[href="Compare.html"]').click()
        for mode in page.locator('button[data-shot]').all():
            mode.click()
            assert mode.get_attribute('aria-pressed')=='true'
            for key in ('before','after'):
                img=page.locator('#'+key)
                img.evaluate('i=>i.decode()')
                assert img.evaluate('i=>i.naturalWidth')==(1280 if mode.get_attribute('data-shot').startswith('08') else 2560)
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        page.locator('button[data-shot]').first.click()
        page.locator('#zoom').click()
        assert page.locator('#zoom').get_attribute('aria-pressed')=='false'
        page.locator('#split').focus()
        page.keyboard.press('Home')
        assert page.locator('#screen').evaluate("e=>e.style.getPropertyValue('--pos')")=='0%'
        page.keyboard.press('End')
        assert page.locator('#screen').evaluate("e=>e.style.getPropertyValue('--pos')")=='100%'
        page.locator('video').evaluate('v=>v.play()')
        page.wait_for_function("document.querySelector('video').currentTime>0.1")
        assert page.locator('video').evaluate('v=>v.duration')==6
        assert not errors,errors
        print(width,height,'OK')
        page.close()
    browser.close()
