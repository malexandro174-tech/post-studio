"""Optional browser acceptance. Run after starting server.py."""
import sys
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

before = '--before' in sys.argv
shots = '--capture' in sys.argv
with sync_playwright() as api:
    browser = api.chromium.launch(executable_path=os.getenv('BROWSER_PATH'))
    page = browser.new_page(viewport={'width':1320,'height':940})
    errors=[]
    page.on('pageerror', lambda ex: errors.append(str(ex)))
    page.goto('http://127.0.0.1:8874/')
    def loc(name): return page.locator('#'+name)
    def shot(name):
        if shots: page.screenshot(path='images/'+name+'.png',full_page=True)
    def wait(): page.wait_for_selector('#make:enabled')
    page.keyboard.press('Tab')
    assert loc('reset').evaluate("e=>e===document.activeElement && getComputedStyle(e).outlineStyle=='solid'")
    page.keyboard.press('Tab')
    page.keyboard.press('Enter')
    expect(loc("topic")).to_have_value("Ночной книжный клуб")
    loc('mode').select_option('local')
    shot('01-input')
    loc('make').click()
    wait()
    txt=loc('draft').input_value()
    points=loc('points').input_value().splitlines()
    assert all(x in txt for x in points)
    shot('02-draft')
    loc('draft').fill(txt.replace('19:30','19:00'))
    assert ('19:30' in loc('check').inner_text()) != before
    shot('before' if before else 'after')
    if before:
        print('Изменение времени не замечено в первоначальной версии')
        sys.exit()
    page.once('dialog', lambda dialog: dialog.dismiss())
    loc('txt').click()
    edited=txt.replace('Что ещё вы хотели бы узнать?', 'Какую книгу вы взяли бы на следующую встречу?')
    loc('draft').fill(edited)
    assert '3 из 3' in loc('check').inner_text()
    for ext in ('txt','md'):
        with page.expect_download(timeout=3000) as download:
            loc(ext).click()
        assert Path(download.value.path()).read_text(encoding='utf8')==('# ' if ext=='md' else '')+edited
    shot('03-edit')
    loc('fail').click()
    wait()
    assert 'сбой API' in loc('error').inner_text() and loc('draft').input_value()==edited
    shot('04-failure')
    page.reload()
    assert loc('draft').input_value()==edited
    loc('topic').fill(' ')
    loc('make').click()
    wait()
    assert 'тему' in loc('error').inner_text() and loc('draft').input_value()==edited
    loc('topic').fill('Клуб')
    loc('channel').select_option('VK')
    loc('make').click()
    wait()
    assert '1. ' in loc('draft').input_value()
    loc('undo').click()
    assert loc('draft').input_value()==edited
    page.set_viewport_size({'width':375,'height':812})
    assert page.evaluate("document.documentElement.scrollWidth<=375")
    shot('05-mobile')
    page.route('**/api/draft',lambda route:route.abort())
    loc('make').click()
    wait()
    assert 'сервер' in loc('error').inner_text() and loc('draft').input_value()==edited
    assert not errors,errors
    print('UI OK')
