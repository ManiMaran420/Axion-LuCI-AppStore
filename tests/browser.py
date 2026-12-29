from playwright.sync_api import sync_playwright, expect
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
        assert page.locator('article').get_by_text('TEST · native observer').count()==1
        page.locator('article button',has_text='Open ').click()
        expect(page.locator("#report")).to_contain_text("ModemManager.service")
        page.screenshot(path='out/native-observer.png')
        page.fill('#search','')
        page.select_option('#scope',label='Ports')
        assert page.locator('article').count()==2
        page.select_option('#scope',label='All applications')
        count=int(page.locator('#message').inner_text().split(' of ')[1].split(' ')[0])
        assert count>=200
        page.select_option('#scope',label='Native observers')
        assert page.locator('article').count()==24
        page.fill('#search','modemmanager')
        assert page.locator('article').count()>=1
        page.fill('#search','')
        page.select_option('#scope',label='Ports')
        page.click('#theme')
        page.fill('#search','hd-idle')
        assert page.locator('article').count()==1
        page.fill('#search','')
        page.select_option('#category',label='Monitoring')
        assert page.locator('article').count()==1
        page.select_option('#category',index=0)
        page.locator('article button',has_text='Open ').first.click()
        expect(page.locator("#report")).not_to_be_empty()
        page.screenshot(path='out/installed-port.png')
        page.fill('#search','irqbalance')
        page.get_by_role('button',name='Configure IRQbalance').click()
        expect(page.locator('#control-panel')).to_contain_text('Interval (seconds)')
        expect(page.locator('#control-panel')).to_contain_text('Excluded CPU IDs')
        page.screenshot(path='out/native-control.png')
        page.locator('#control-panel').get_by_role('button',name='Close').click()
        browser.close()
