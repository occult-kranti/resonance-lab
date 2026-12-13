"""Exercise the globe with synthetic markers and real stations independently of the host."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def smoke():
    handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(executable_path=which("chromium"))
        try:
            page = browser.new_page(viewport={"width": 430, "height": 320})
            errors = []
            page.on("pageerror", lambda error: errors.append(error))
            page.route("**/__test__", lambda route: route.fulfill(
                content_type="text/html",
                body='<link rel="icon" href="data:,"><body style="margin:0;background:#0a1421">'
                     '<div id="globe" style="width:100vw;height:100vh"></div>'))
            page.goto(f"http://127.0.0.1:{server.server_port}/__test__")
            page.evaluate("""async () => {
                const {mountGlobe} = await import('/globe.js')
                window.view = mountGlobe(document.getElementById('globe'), {
                    stations: [
                        {id: 1, name:'Near',lat:38,lon:26},
                        {id: 2, name:'Far',lat:-38,lon:-154},
                        {id: 3, name:'Broken',lat:null,lon:26}
                    ], onSelect:id=>window.station=id
                })
            }""")
            page.wait_for_selector('canvas[aria-label*="Near."]')
            canvas = page.locator("canvas")
            assert "Far" not in canvas.get_attribute("aria-label")
            assert "Broken" not in canvas.get_attribute("aria-label")
            page.mouse.click(215, 160)
            assert page.evaluate("window.station") == 1
            page.evaluate("view.setMode(4)")
            page.wait_for_selector('canvas[aria-label*="degree 4"]')
            page.evaluate("view.select(2)")
            page.wait_for_selector('canvas[aria-label*="Far."]')
            assert "Near" not in canvas.get_attribute("aria-label")
            canvas.press("Home")
            page.wait_for_selector('canvas[aria-label*="Near."]')
            page.mouse.move(15, 160)
            page.mouse.down()
            page.mouse.move(414, 160, steps=8)
            page.mouse.up()
            page.wait_for_selector('canvas[aria-label*="Far."]')
            assert page.evaluate("window.station") == 1
            page.set_viewport_size({"width": 360, "height": 300})
            page.wait_for_selector('canvas[width="360"]')
            page.evaluate("view.destroy()")
            assert canvas.count() == 0
            assert not errors, errors
            print("Passed globe marker visibility, navigation, mode, resize and cleanup.")
            phone = browser.new_page(viewport={"width":360,"height":600},
                                     is_mobile=True,has_touch=True,device_scale_factor=2)
            phone.on("pageerror",lambda error: errors.append(error))
            phone.route("**/__test__", lambda route: route.fulfill(
                content_type="text/html",
                body='<meta name="viewport" content="width=device-width">'
                     '<body style="margin:0;background:#0a1421"><div style="height:300px"></div>'))
            phone.goto(page.url)
            x, y = phone.evaluate("""async () => {
                const {mountGlobe,camera} = await import('/globe.js')
                const stations = await (await fetch('data/stations.json')).json()
                const site = stations.find(p=>p.id==='SOU')
                const [x,y] = camera(38,26).project(site.lat,site.lon)
                window.choices=[]
                window.view=mountGlobe(document.querySelector('div'),{
                    stations, onSelect:id=>choices.push(id)
                })
                return [180+x*300*.437,150+y*300*.437]
            }""")
            phone.wait_for_selector('canvas[aria-label*="Hornsund"]')
            for _ in range(2):
                phone.touchscreen.tap(x,y)
            assert sorted(phone.evaluate("choices")) == ["HRN","SOU"]
            for _ in range(11):
                phone.locator("canvas").press("PageDown")
            assert len(set(phone.evaluate("choices.slice(2)"))) == 11
            phone.evaluate("view.destroy()")
            assert not errors, errors
            print("Passed 360 px mobile touch selection of both Arctic sites and all 11 station keys.")
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    smoke()
