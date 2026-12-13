"""Compare rendered statistics to archived tables using headless Chromium."""
import argparse
import csv
import json
from pathlib import Path
from shutil import which

from playwright.sync_api import sync_playwright


BASE = Path(__file__).resolve().parents[1] / "data"


def parse(name):
    with (BASE / name).open() as source:
        return list(csv.DictReader(source))


def run(url, width):
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"))
        page = browser.new_page(viewport={"width":width, "height":830})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_default_timeout(10000)

        def visit(name, wait):
            page.goto(url.rstrip("/") + "/#" + name)
            page.wait_for_selector(wait, state="attached")
            assert page.evaluate("document.body.scrollWidth <= window.innerWidth+1"), name

        def change(key, value):
            page.select_option("#"+key, value)
            page.wait_for_function("pair => document.querySelector('#'+pair[0])?.value === pair[1]",
                                   arg=[key, value])

        visit("dates", "[data-day]")
        ver = [s for s in json.loads((BASE / "days.json").read_text())
               if s["station"] == "VER" and s["channel"] == "NS"][0]
        medians = {row[0]: row[7] for row in ver["dates"]}
        cells = page.locator("[data-day]").evaluate_all(
            "nodes => Object.fromEntries(nodes.map(n => [n.dataset.day,n.innerText]))")
        assert len(cells) == 228
        for day, text in cells.items():
            expected = medians.get(day)
            if expected is None:
                assert text == "—"
            else:
                assert abs(float(text) - expected) <= .005001
        page.locator('[data-day="2020-12-12"]').click()
        assert "2020-12-05" in page.locator("#selected").inner_text()
        assert "2020-12-26" in page.locator("#selected").inner_text()
        print(width, "calendar support and median cells", len(cells))
        change("view", "moon")
        page.wait_for_selector('[data-day="1961-12-12"]', state="attached")
        lunar = page.locator("[data-day]").evaluate_all(
            "nodes => Object.fromEntries(nodes.map(n => [n.dataset.day,+n.innerText]))")
        years = {k:v for k,v in lunar.items() if "1961" <= k[:4] <= "2025"}
        assert len(years) == 780 and sum(years.values()) == 56
        assert [int(k[:4]) for k,v in years.items() if v and k.endswith("-12-12")] == [
             1966, 1970, 1985, 1989, 2004, 2008, 2019, 2023]
        print(width, "calendar-only new/full coincidences", sum(years.values()))
        visit("tests", "#result")
        change("family", "space")
        contrasts = parse("contrasts.csv")
        for name, outcome in [("Kp >= 5","level"), ("Lunar eclipse","missing_rate")]:
            change("outcome", outcome)
            target = next(r for r in contrasts if r["event"] == name and
                          r["outcome"] == outcome and r["design"] == "weekly" and
                          r["station"] == "VER" and r["channel"] == "NS")
            page.locator("button", has_text=name).first.click()
            text = page.locator("#result").inner_text()
            assert target["matched"] in text
            assert f'{float(target["effect"]):.6f}' in text
            assert f'{float(target["holm"]):.5f}' in text
            print(width, name, target["matched"], target["effect"])
        events = parse("episodes.csv")
        for name in ["gaps", "anomalies"]:
            visit(name, "#intervals")
            change("series", "SN EW 1 frequency")
            chosen = [r for r in events if r["station"] == "SN" and r["channel"] == "EW" and
                      r["mode"] == "1" and r["metric"] == "frequency" and
                      (r["status"] == "missing") == (name == "gaps")]
            first = max(chosen, key=lambda r: int(r["seconds"]))
            page.locator("[data-ref]").first.click()
            text = page.locator("dialog").inner_text()
            assert first["id"] in text and first["local_end"] in text
            page.locator("#close").click()
            page.locator("#more").click()
            assert "31" in page.locator("#count").inner_text()
            with page.expect_download() as dl:
                page.locator("#export").click()
            with dl.value.path().open() as downloaded:
                assert {r["id"] for r in csv.DictReader(downloaded)} == {r["id"] for r in chosen}
            print(width, name, "exported IDs",len(chosen))
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url", help="Base URL to the observatory directory")
    args = p.parse_args()
    for size in [1380, 390]:
        run(args.url, size)
