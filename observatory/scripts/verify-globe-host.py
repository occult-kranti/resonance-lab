"""End-to-end checks for the three observatory pages with a globe.

Run with an HTTP URL pointing to the served observatory directory.
"""
import sys
from shutil import which
from playwright.sync_api import sync_playwright


def run(browser, url, width, height, scale, mobile, colors='none'):
    page = browser.new_page(viewport={"width": width, "height": height},
                            device_scale_factor=scale, is_mobile=mobile, has_touch=mobile,
                            forced_colors=colors, reduced_motion='reduce')
    page.set_default_timeout(12000)
    errors = []
    page.on('pageerror', lambda err: errors.append(str(err)))
    canvas = page.locator('#globe canvas')

    def ready(route, label):
        page.wait_for_selector(f'nav a.active[href="#{route}"]', state='attached')
        page.wait_for_selector(f'#globe canvas[aria-label*="{label}"]')
        assert page.evaluate('document.body.scrollWidth <= window.innerWidth')
        assert canvas.count() == 1

    try:
        page.goto(url+'#overview')
        ready('overview', 'Selected: Nagycenk')
        if mobile:
            canvas.scroll_into_view_if_needed()
            # The two Svalbard markers overlap within four CSS pixels.
            for route, name in [('overview', 'SOUSY'), ('stations', 'Hornsund')]:
                assert page.url.endswith('#'+route)
                canvas.scroll_into_view_if_needed()
                x, y = canvas.evaluate("""async c => {
                    const {camera} = await import('./globe.js')
                    const [x,y] = camera(38,26).project(78.15,16.05)
                    const r = c.getBoundingClientRect()
                    const radius = Math.min(r.height,r.width)*.437
                    return [r.x + r.width/2+x*radius, r.y+r.height/2+y*radius]
                }""")
                page.touchscreen.tap(x,y)
                ready('stations', 'Selected: '+name)
            assert 'pinch-zoom' in canvas.evaluate("c=>getComputedStyle(c).touchAction")
        else:
            page.select_option('#locate','VER')
            ready('overview', 'Selected: Akademik')
            page.goto(url+'#stations')
            ready('stations', 'Selected: Akademik')
        page.select_option('#degree','4')
        ready('stations', 'degree 4')
        page.locator('#degree').focus()
        page.keyboard.press('Tab')
        assert canvas.evaluate('c => document.activeElement===c && parseFloat(getComputedStyle(c).outlineWidth)>=2')
        canvas.press('ArrowRight')
        canvas.press('Home')
        page.select_option('#locate', 'SN')
        ready('stations','Selected: Sierra Nevada')
        page.locator('#locTOM').click()
        ready('stations','Selected: Tomsk')
        page.goto(url+'#physics')
        ready('physics','degree 1.')
        assert "PageDown" not in canvas.get_attribute("aria-keyshortcuts")
        for degree, frequency in [('3','25.94'), ('10','78.55')]:
            page.select_option('#degree',degree)
            ready('physics', 'degree '+degree+'.')
            assert frequency in page.locator('#model').inner_text()
        page.fill('#hz','0')
        assert page.locator('#values [role="alert"]').count() == 1
        page.fill('#hz','15')
        page.fill('#width','2')
        assert '7.50' in page.locator('#values').inner_text()
        assert not errors, errors
        print('Passed overview, station and model routes:', width, height, scale, mobile, colors, flush=True)
    finally:
        page.close()


if __name__ == '__main__':
    base = sys.argv[1].rstrip('/')+'/'
    with sync_playwright() as p:
        chromium = p.chromium.launch(executable_path=which("chromium"))
        try:
            for profile in [(390,844,2,True), (320,256,4,False), (720,450,2,False),
                            (1440,900,1,False), (320,256,4,False,'active')]:
                run(chromium,base,*profile)
        finally:
            chromium.close()
