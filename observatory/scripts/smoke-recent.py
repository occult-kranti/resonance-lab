"""Exercise native data, date-linked originals, annual updates and pair exports.

Run with the mounted observatory URL as argument. --network uses a real
Nagycenk plot through a TLS-verified relay. No station data are republished.
"""

import argparse
import csv
import datetime
import io
import json
import os
from pathlib import Path

import requests
from PIL import Image
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATABASE = json.loads((ROOT / "data/years/index.json").read_text())
YEARS = DATABASE["years"]


def check_live(browser, base, source):
    page = browser.new_page(viewport={"width": 1420, "height": 965})
    page.clock.install(
        time=datetime.datetime.fromisoformat("2026-12-13T03:41:00+00:00")
    )
    calls = []
    uk = []

    def plot(route):
        calls.append(route.request.url)
        if len(calls) == 3:
            route.abort()
        else:
            route.fulfill(body=source[0], content_type=source[1])

    def listings(route):
        uk.append(route.request.url)
        dates = (
            ["2026-12-11"]
            if len(uk) == 1
            else ["2026-12-11", "2026-12-12", "2026-12-14"]
        )
        route.fulfill(
            json={"availability": {"CH1-North": dates}},
            headers={"Access-Control-Allow-Origin": "*"},
        )

    page.route("https://nckobs.hu/**", plot)
    page.route("https://gifs-api.bgs.ac.uk/**", listings)
    page.goto(base + "#years/2026")
    page.wait_for_selector(".annual-nck :is(img,canvas)")
    page.wait_for_selector(".annual-bgs a")
    assert len(calls) == len(uk) == 1
    assert page.locator(".annual-bgs a").get_attribute("href").endswith("2026-12-11")
    page.clock.fast_forward(610000)
    page.wait_for_function(
        "document.querySelector('.annual-bgs a').href.endsWith('2026-12-12')"
    )
    assert len(calls) == len(uk) == 2
    if source[1] == "image/png":
        assert page.locator(".annual-nck canvas").count() == 1
    # December 12 was not part of the UK inventory when the initial snapshot was made.
    if (
        json.loads((ROOT / "data/years/values.json").read_text())["2026"]["esk"][345]
        != 1
    ):
        page.wait_for_function(
            "document.querySelector('#year-png').href.startsWith('blob:')"
        )
        with page.expect_download() as pending:
            page.click("#year-png")
        f = pending.value
        assert f.suggested_filename == "schumann-2026.png"
        with Image.open(f.path()) as png:
            top = next(r["listingTop"] for r in YEARS if r["year"] == 2026)
            assert png.getpixel((172 + 345 * 8 + 3, top + 12))[:3] == (133, 190, 255)
            assert png.getpixel((172 + 347 * 8 + 3, top + 12))[:3] != (133, 190, 255)
    page.clock.fast_forward(610000)
    page.wait_for_function(
        "document.querySelector('.annual-state').textContent.includes('retained')"
    )
    page.select_option("#year-picker", "2022")
    page.clock.fast_forward(610000)
    assert len(calls) == 3
    page.close()
    print(
        "Annual feed interval, PNG update, failure recovery and cleanup passed",
        flush=True,
    )


def run(browser, base, width):
    page = browser.new_page(
        viewport={"width": width, "height": 980}, accept_downloads=True
    )
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.set_default_timeout(13000)

    def fit():
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1")
        assert not errors, errors

    def goto(d):
        page.goto(base + "#recent/" + str(d))
        page.wait_for_function(
            "d=>document.querySelector('#source-date')?.value.startsWith(d)", arg=str(d)
        )

    for year in range(2021, 2027):
        goto(year)
        page.wait_for_selector(".raw-spectrum")
        page.wait_for_selector(".wall-png:enabled")
        assert page.locator(".archive-years tr[aria-current=true] td a").count() >= 6
        assert page.locator(".wall-slot").count() >= 72
        page.locator("#source-channel button").last.click()
        page.locator(".raw-spectrum").press("ArrowUp")
        assert "dB" in page.inner_text(".raw-value")
        fit()
    for id in ["source-png", "wall-png"]:
        with page.expect_download() as pending:
            page.click("#" + id if id == "source-png" else "." + id)
        with Image.open(pending.value.path()) as img:
            assert img.width >= 848 and img.height > 500
            img.verify()
    goto("2023-06-01")
    page.wait_for_selector(".raw-spectrum")
    assert "verified blank" in page.inner_text(".station-urls")
    assert "20230601" in page.locator(".station-urls a").nth(2).get_attribute("href")
    goto("2023-06-02")
    page.wait_for_selector(".no-reading")
    goto("2022-01-15")
    page.wait_for_selector(".raw-spectrum")
    assert "20 seconds" in page.inner_text(".raw-view")
    fit()
    page.goto(base + "#year-compare/2025")
    page.wait_for_selector("#pair-png:enabled")
    expect(page.locator("#pair-picker option")).to_have_count(len(YEARS) - 1)
    page.wait_for_selector("#compare-months .wall-png:enabled")
    with page.expect_download() as pending:
        page.click("#pair-csv")
    rows = list(csv.DictReader(io.StringIO(pending.value.path().read_text())))
    assert len({r["year"] for r in rows}) == len(YEARS) - 1
    with page.expect_download() as pending:
        page.click("#pair-png")
    with Image.open(pending.value.path()) as img:
        img.verify()
    if width > 900:
        for year in YEARS[:-1]:
            page.select_option("#pair-picker", str(year["year"]))
            page.wait_for_selector("#pair-png:enabled")
            fit()
    fit()
    page.close()
    print("Station plots and pair tests passed at", width, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--network", action="store_true")
    args = parser.parse_args()
    if args.network:
        r = requests.get(
            "https://nckobs.hu/data/sr/SR_dynspec_codemo_latest.png", timeout=45
        )
        r.raise_for_status()
        source = (r.content, "image/png")
    else:
        source = ((ROOT / "mark.svg").read_bytes(), "image/svg+xml")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=["--no-sandbox"],
        )
        check_live(browser, args.url, source)
        for width in [1440, 390, 320]:
            run(browser, args.url, width)
        browser.close()
