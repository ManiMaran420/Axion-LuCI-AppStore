from playwright.sync_api import sync_playwright
def exercise(url,key):
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1200,height=800))
        page.goto(url)
        page.fill('#key',key)
        page.click('form button')
        page.wait_for_selector('article')
        assert page.locator('article').count()==24
        assert page.locator('.art').count()==24
        assert page.request.get(url+'/categories.webp').ok
        page.screenshot(path='out/store.png')
        page.click('#more')
        assert page.locator('article').count()>=40
        page.fill('#search','Modem Manager')
        assert page.locator('article').count()==1
        assert page.locator('article button').count()==0
        page.fill('#search','')
        page.select_option('#scope',label='Ports')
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
        page.screenshot(path='out/installed-port.png')
        browser.close()
