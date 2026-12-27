"""Local regression for the review controls and decoded media. No network requests."""
from playwright.sync_api import sync_playwright
from Run import DOC,LAB
with sync_playwright() as pw:
    app=pw.chromium.launch(channel='msedge',headless=True,args=['--disable-gpu','--disable-background-networking'])
    for w,h in [(1460,1000),(390,844)]:
        errors=[]
        page=app.new_page(viewport={'width':w,'height':h},offline=True)
        page.on('pageerror',lambda m:errors.append(str(m)))
        page.goto((DOC/'Review.html').as_uri())
        for i in range(3):
            page.locator('#positions button').nth(i).click()
            for j in range(5):
                page.locator('#power button').nth(j).click()
                page.wait_for_function("document.querySelector('#main').complete && document.querySelector('#main').naturalWidth>0")
                assert page.locator('#slider').is_visible()==(j==4)
                if j==4:
                    page.wait_for_function("document.querySelector('#old').naturalWidth===1280")
                    page.locator('#slider').press('ArrowRight')
        for j in (0,1,2,3,4,5,4):
            page.locator('#references button').nth(j).click()
            if j>=4:
                assert page.locator('#movie').is_visible()
                page.locator('#movie').evaluate('v=>v.load()')
                page.wait_for_function("w=>document.getElementById('movie').videoWidth===w",arg=1280 if j==4 else 2560)
                assert page.locator('#movie').get_attribute('src')==page.locator('#original').get_attribute('href')
            else:page.wait_for_function("document.getElementById('main').naturalWidth>0")
        page.locator('#positions button').nth(1).click()
        assert page.locator('#movie').is_hidden()
        assert page.locator('#details img').count()==18
        page.locator('#details img').evaluate_all("items=>items.forEach(x=>x.loading='eager')")
        page.wait_for_function("Array.from(document.querySelectorAll('#details img')).every(x=>x.complete && x.naturalWidth===2560)")
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not errors,errors
        print('Review PASS',w,h)
        page.close()
    app.close()
