from playwright.sync_api import sync_playwright
def exercise(url,key):
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1200,height=800))
        page.goto(url)
        page.fill('#key',key)
        page.click('form button')
        page.wait_for_selector('article')
        assert page.locator('article').count()==2
        page.click('#theme')
        page.fill('#search','hd-idle')
        assert page.locator('article').count()==1
        page.fill('#search','')
        page.select_option('#category',label='Monitoring')
        assert page.locator('article').count()==1
        page.select_option('#category',index=0)
        page.locator('article button',has_text='Open ').first.click()
        page.wait_for_function("document.querySelector('#report').textContent.length > 0")
        page.screenshot(path='out/store.png')
        browser.close()
