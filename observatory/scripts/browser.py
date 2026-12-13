"""Run against a static HTTP mount with the observatory directory at the given URL."""

import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

base = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "http://127.0.0.1:4191/resonance-lab/observatory/"
)
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
        args=["--no-sandbox"],
    )
    for w in (1440, 390):
        page = b.new_page(viewport={"width": w, "height": 960})
        page.on(
            "console",
            lambda msg: errors.append(msg.text[:420]) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda msg: errors.append(str(msg)))
        page.on(
            "response",
            lambda res: (
                errors.append(str(res.status) + " " + res.url)
                if res.status >= 400
                else None
            ),
        )
        # Keep the full route sweep offline. smoke-events.py separately checks
        # station errors, real image decoding and the ten-minute timer.
        page.route(
            "https://nckobs.hu/**",
            lambda route: route.fulfill(
                path=str(Path(__file__).resolve().parents[1] / "mark.svg"),
                content_type="image/svg+xml",
            ),
        )
        page.route(
            "https://gifs-api.bgs.ac.uk/**",
            lambda r: r.fulfill(
                json={"availability": {}}, headers={"access-control-allow-origin": "*"}
            ),
        )
        page.goto(base)
        page.wait_for_selector("main h1", timeout=15000)
        routes = page.locator("nav a").evaluate_all("(links)=>links.map(t=>t.hash)")
        for route in routes:
            page.goto(base + route)
            page.wait_for_function(
                "r=>document.querySelector('nav a.active')?.hash===r", arg=route
            )
            if route == "#events":
                page.wait_for_selector("#event-curve svg", timeout=20000)
            page.wait_for_timeout(
                450
                if route in ["#overview", "#gaps", "#anomalies", "#dates", "#tests"]
                else 195
            )
            print(
                w,
                route,
                page.locator("main h1").first.inner_text(timeout=8000),
                flush=True,
            )
            if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                errors.append((w, route, "overflow"))
            if route == "#overview":
                page.screenshot(path=f"/tmp/sr-{w}.png")
            if route == "#signals":
                for option in ["SN", "HRN", "TOM", "SNE", "HYL", "MONTH"]:
                    page.locator("#signal").select_option(option)
                    page.wait_for_timeout(300)
            if route == "#library":
                page.locator('[data-doc="docs/protocol.md"]').click()
                page.wait_for_selector("dialog[open] .prose")
                page.keyboard.press("Escape")
        page.close()
    b.close()
print(errors)
assert not errors
