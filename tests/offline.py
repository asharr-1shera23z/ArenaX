from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as api:
    browser=api.chromium.launch(channel="msedge",headless=True)
    page=browser.new_page(offline=True)
    errors=[]
    page.on('pageerror',lambda err:errors.append(str(err)))
    for name in ('ERD','EERD','relational_schema'):
        page.goto(Path('docs/design/'+name+'.html').resolve().as_uri())
        for label in page.locator('option').all_text_contents():
            page.select_option('select',label=label)
            assert page.locator('main svg').count()
        page.get_by_text('+',exact=True).click()
        assert 'scale(1.25)' in page.locator('main > svg').get_attribute('style')
        page.mouse.move(500,400)
        page.mouse.down()
        page.mouse.move(580,420)
        page.mouse.up()
        assert '80px' in page.locator('main > svg').get_attribute('style')
        page.get_by_text('Fit',exact=True).click()
        with page.expect_download() as download: page.get_by_text('SVG',exact=True).click()
        assert download.value.suggested_filename.endswith('.svg')
        assert page.pdf().startswith(b'%PDF')
        print(name,'offline OK')
    assert not errors,errors
    browser.close()
