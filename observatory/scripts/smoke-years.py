"""Test yearly chart selection, archive downloads, date drill-down and panning."""

import hashlib
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "data" / "years"
INDEX = json.loads((ROOT / "index.json").read_text())


def run(browser, base, width):
    page = browser.new_page(
        viewport={"width": width, "height": 920}, has_touch=width <= 390
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "response",
        lambda r: errors.append(f"{r.url} {r.status}") if r.status >= 400 else None,
    )
    page.route(
        "https://nckobs.hu/**",
        lambda route: route.fulfill(
            path=str(ROOT.parent.parent / "mark.svg"), content_type="image/svg+xml"
        ),
    )
    page.route(
        "https://gifs-api.bgs.ac.uk/**",
        lambda r: r.fulfill(
            json={"availability": {}}, headers={"access-control-allow-origin": "*"}
        ),
    )
    page.set_default_timeout(12000)
    page.goto(base + "#years")
    page.wait_for_selector("#plate img")
    assert page.locator(".year-list [download]").count() == 34
    assert page.input_value("#year-picker") == "2026"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for row in INDEX["years"]:
        y = str(row["year"])
        page.select_option("#year-picker", y)
        page.wait_for_function(
            """r=>{
            const img=document.querySelector('#plate img')
            return img.src.endsWith(r.file) && img.complete && img.naturalWidth===r.width &&
             img.naturalHeight===r.height && document.querySelector('#year-png').href.endsWith(r.file)
        }""",
            arg=row,
        )
        assert page.is_disabled("#year-prev") == (y == "1993")
        assert page.is_disabled("#year-next") == (y == "2026")
    page.click('[data-year="2020"]')
    page.wait_for_function("()=>document.querySelector('#plate img').complete")
    page.click('[data-zoom="native"]')
    assert page.locator(".plate-scroll").evaluate("s=>s.scrollWidth") == 3208
    page.click('[data-zoom="fit"]')
    assert page.locator(".plate-scroll").evaluate("s=>s.scrollWidth===s.clientWidth")
    if width > 900:
        for selector, file in [
            ("#year-png", "schumann-2020.png"),
            ('.heading a[href$=".zip"]', INDEX["archive"]),
        ]:
            with page.expect_download() as pending:
                page.click(selector)
            dl = pending.value
            assert dl.suggested_filename == file
            assert (
                hashlib.sha256(dl.path().read_bytes()).digest()
                == hashlib.sha256((ROOT / file).read_bytes()).digest()
            )
        # The middle of the 60th day of 2020 must resolve to February 29.
        box = page.locator("#plate").bounding_box()
        x = box["x"] + (172 + 59.5 * 8) / 3208 * box["width"]
        y = box["y"] + 500 / 3208 * box["width"]
        page.mouse.click(x, y)
    else:
        page.fill("#year-date", "2020-02-29")
        page.tap("#year-inspect")
    assert page.locator("dialog[open] h2").inner_text() == "29 Feb 2020"
    page.click('[data-daily="VER"]')
    page.wait_for_selector(".heat canvas")
    assert page.input_value("#date") == "2020-02-29"
    page.click('main a[href="#years/2020"]')
    page.wait_for_selector("#year-picker")
    page.select_option("#year-picker", "2021")
    assert "Fort Churchill" in page.inner_text("#year-summary")
    page.click("#year-inspect")
    assert page.locator("dialog[open] [data-daily]").count() == 0
    page.keyboard.press("Escape")
    page.click("#other-chart")
    page.wait_for_selector("#time-scroll")
    assert page.input_value("#year-picker") == "2021"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    scroll = page.locator("#time-scroll")
    page.click("#time-first")
    assert "01 Jan 1993" in page.inner_text("#span-dates")
    assert scroll.evaluate("s=>s.scrollLeft") == 0
    scroll.press("End")
    assert "31 Dec 2026" in page.inner_text("#span-dates")
    assert page.input_value("#year-picker") == "2026"
    scroll.press("Home")
    assert page.input_value("#year-picker") == "1993"
    page.select_option("#span-picker", "12418")
    assert scroll.evaluate("s=>s.scrollWidth===s.clientWidth")
    assert page.inner_text("#span-dates") == "01 Jan 1993 – 31 Dec 2026"
    page.wait_for_function(
        "()=>[...document.querySelectorAll('[data-tile]')].every(t=>t.complete && t.naturalWidth)"
    )
    page.select_option("#year-picker", "2016")
    page.select_option("#span-picker", "90")
    date_before = page.input_value("#year-date")
    scroll.press("ArrowRight")
    assert page.input_value("#year-date") != date_before
    scroll.press("Enter")
    page.wait_for_selector("dialog[open]")
    page.keyboard.press("Escape")
    initial = scroll.evaluate("s=>s.scrollLeft")
    pos = scroll.bounding_box()
    x, y = pos["x"] + pos["width"] * 0.75, pos["y"] + 75
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 93, y, steps=5)
    page.mouse.up()
    page.wait_for_function(
        "i=>document.querySelector('#time-scroll').scrollLeft>i+80", arg=initial
    )
    assert not page.locator("dialog").is_visible()
    page.fill("#year-date", "2026-03-28")
    page.click("#year-inspect")
    assert "7.865 Hz" in page.locator("dialog[open]").inner_text()
    page.keyboard.press("Escape")
    page.click("#other-chart")
    page.wait_for_selector("#plate")
    assert page.input_value("#year-picker") == "2026"
    page.click("#gallery-link")
    assert page.locator(".stacked figure").count() == 34
    for y in (1993, 2009, 2026):
        tile = page.locator(f'[data-row="{y}"] figure')
        tile.scroll_into_view_if_needed()
        tile.locator("img").wait_for()
        assert tile.locator("img").evaluate(
            "async el=>{await el.decode();return el.naturalWidth>=3200}"
        )
    page.click("#gallery-toggle")
    assert page.locator(".year-list figure").count() == 0
    page.click('[data-doc="docs/years.md"]')
    page.wait_for_selector("dialog[open] .prose")
    assert not errors, errors
    page.close()
    print(width, "passed", flush=True)


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=["--no-sandbox"],
        )
        for width in [1440, 390, 320]:
            run(browser, sys.argv[1], width)
        browser.close()
