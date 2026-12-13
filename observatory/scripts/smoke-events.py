"""Run against a local mount. Use --network for a fresh TLS-verified Nagycenk image."""

import argparse
import csv
import io
import os
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parents[1]
URL = "https://nckobs.hu/data/sr/SR_dynspec_codemo_latest.png"


def station_payload(network):
    if network:
        res = requests.get(URL, timeout=30)
        res.raise_for_status()
        assert res.content.startswith(b"\x89PNG")
        return res.content, "image/png"
    # The offline success fixture is a site icon, never a synthetic signal.
    return (BASE / "mark.svg").read_bytes(), "image/svg+xml"


def run(browser, base, width, payload):
    page = browser.new_page(viewport={"width": width, "height": 960})
    page.set_default_timeout(14000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def visit(route):
        page.goto(base + "#" + route, wait_until="domcontentloaded")

    def show(q):
        page.wait_for_selector(q)

    def change(id, value):
        page.select_option("#" + id, value)
        page.wait_for_function(
            "x=>document.getElementById(x[0])?.value===x[1]", arg=[id, value]
        )

    def text(q):
        return page.locator(q).inner_text()

    def check():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        assert not errors, errors

    def csv_export(id):
        with page.expect_download() as d:
            page.click("#" + id)
        return list(csv.DictReader(io.StringIO(d.value.path().read_text())))

    calls = []

    def relay(route):
        assert route.request.url.startswith(URL + "?")
        calls.append(route.request.url)
        if len(calls) in (1, 3):
            route.fulfill(status=503, body="test offline")
        else:
            route.fulfill(body=payload[0], content_type=payload[1])

    page.route("https://nckobs.hu/**", relay)
    page.clock.install(time="2026-12-13T12:17:00Z")
    visit("live")
    page.get_by_text("Unavailable", exact=True).wait_for()
    assert "does not establish" in text("#feed-status")
    page.click("#fetch-now")
    show("#live-chart canvas, #live-chart img")
    if payload[1] == "image/png":
        assert page.locator(".field-data canvas").count() == 3
        assert "00:00 – 12:10" in text(".fit-clock")
        assert page.locator(".field-data canvas").first.evaluate(
            "c=>c.clientWidth>0.85*c.closest('#live-chart').clientWidth"
        )
        page.click("#follow")
        assert "09:46 – 12:10" in text(".fit-clock")
        change("feed-lag", "1")
        assert "09:36 – 12:00" in text(".fit-clock")
        change("feed-lag", "0")
        if width > 760:
            page.click("#wide-live")
            assert page.locator(".wide-chart").count() == 1
            page.click("#wide-live")
        page.click("#original")
        show("#live-chart img")
        assert page.eval_on_selector(
            "#live-chart img", "im=>im.naturalWidth===600&&im.naturalHeight===900"
        )
        page.click("#fit")
        show(".field-data canvas")
    else:
        assert "layout changed" in text("#feed-status")
    assert len(calls) == 2
    check()
    page.click("#toggle-auto")
    page.clock.fast_forward(1300000)
    assert len(calls) == 2
    page.get_by_text("Stale load", exact=True).wait_for()
    page.click("#toggle-auto")
    page.get_by_text("Stale chart", exact=True).wait_for()
    assert len(calls) == 3
    show("#live-chart canvas, #live-chart img")
    if payload[1] == "image/png":
        assert "12:10" in text(".fit-clock")
    page.clock.fast_forward(603000)
    page.get_by_text("Chart loaded", exact=True).wait_for()
    assert len(calls) == 4
    if payload[1] == "image/png":
        assert "12:40" in text(".fit-clock")
        assert "12:10" not in text(".fit-clock")
    visit("events")
    show("#event-curve svg")
    page.clock.fast_forward(650000)
    assert len(calls) == 4
    check()
    rows = csv_export("event-export")
    assert len(rows) == 19 and sum(r["status"] == "Flagged" for r in rows) == 1
    change("event-show", "none")
    assert "Archive absent" in text("#event-detail")
    assert page.locator("#event-curve").count() == 0
    change("event-show", "flag")
    show("#event-curve svg")
    assert "25 Dec 2019" in text("#event-detail") and "11:00" in text("#event-story")
    assert len(csv_export("trace-export")) == 24
    change("event-family", "Solar flares")
    show("#peak-effect svg")
    change("peak-subset", "isolated")
    show("#peak-effect svg")
    change("event-type", "X class")
    change("event-date", "2017-09-06")
    show("#event-curve svg")
    change("pick-instant", "1")
    show("#event-curve svg")
    assert "12:02" in text("#event-story")
    assert "X9.3" in text(".event-info")
    check()
    change("event-lag", "1")
    assert "07 Sep 2017" in text("#event-detail")
    change("event-lag", "0")
    change("event-family", "Lunar cycle")
    change("event-type", "New Moon")
    change("event-series", "2")
    assert "0.02567" in text("main") or "0.02566" in text("main")
    change("event-controls", "nonweekly")
    assert "0.29340" in text("main")
    change("event-year", "2017")
    show("#event-trend svg")
    assert "month comparison" in text("main")
    change("event-family", "Planetary alignments")
    change("event-year", "span")
    assert "Alignment" in text("#event-detail")
    change("event-family", "Lunar years")
    change("event-basis", "chinese")
    change("event-year", "2017")
    assert len(csv_export("event-export")) == 384
    change("event-basis", "hijri")
    change("event-year", "1440")
    assert 354 <= len(csv_export("event-export")) <= 355
    change("event-basis", "greg")
    change("event-series", "4")
    show("#event-curve svg")
    assert "Unscored" in text("#event-detail")
    change("event-series", "10")
    show("#event-curve svg")
    assert "Daily peak" in text("#event-detail")
    assert len(csv_export("trace-export")) == 1
    change("event-series", "11")
    change("event-date", "2017-03-03")
    show("#event-curve")
    page.get_by_text("No usable observation", exact=False).wait_for()
    assert "No valid data" in text("#event-detail")
    change("event-family", "Repeated dates")
    change("event-type", "3/3")
    change("event-date", "2017-03-03")
    href = page.locator("#day-link").get_attribute("href")
    page.goto(base + href)
    show("#event-curve")
    assert "03 Mar 2017" in text("#event-detail")
    check()
    page.close()
    print(
        width,
        "passed live status, scheduling, event joins, plots, CSV, links",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("--network", action="store_true")
    args = parser.parse_args()
    source = station_payload(args.network)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
            args=["--no-sandbox"],
        )
        for w in (1440, 390):
            run(browser, args.url, w, source)
        browser.close()
