"""Render the observatory's calendar-year plates and their aligned timeline tiles.

Run from observatory/ using Python, NumPy, Pillow and the DejaVu fonts.
Only inputs already cleared for the published observatory are used.
"""

import calendar
import csv
import gzip
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

if __package__:
    from .recent_data import band, catalog
else:
    from recent_data import band, catalog

DATA = Path("data")
OUTPUT = DATA / "years"
PPD = 8  # integer columns per day, each containing 18 ten-minute image bins
LEFT, RIGHT = 172, 108
PAPER, INK, GRID, LINE = "#0e1926", "#eef5fc", "#253649", "#33495c"
MUTED, TEAL, GOLD, BLUE = "#b6c8da", "#67edc7", "#ffc174", "#85beff"
VOID, STRIPE, SURFACE = "#192738", "#2c4053", "#0a1421"
MISSING = 255
# Same nonlinear color ramp as the daily view. Zero is outside the printed scale.
SCALE = {
    0: "#090f1f",
    1: "#101935",
    3: "#172972",
    6: "#174ba0",
    9: "#127dba",
    13: "#16c5c0",
    17: "#68e9bc",
    22: "#f2e97c",
    30: "#ff9239",
    46: "#ffefe1",
    64: "#ffffff",
}


def palette():
    channels = list(zip(*(bytes.fromhex(v[1:]) for v in SCALE.values())))
    return np.round(
        np.stack([np.interp(np.arange(65), list(SCALE), c) for c in channels], axis=1)
    ).astype("u1")


COLORS = palette()
# Timeline order and fixed plot heights. Each tile spans one calendar year.
TRACKS = {
    "vn": ("VER · NS", "0–48 Hz", 68),
    "ve": ("VER · EW", "0–48 Hz", 68),
    "vf": ("Vernadsky", "7.5–8.2 Hz", 48),
    "sn": ("SOU · NS", "height %", 52),
    "se": ("SOU · EW", "height %", 52),
    "sf": ("SOUSY", "7.5–8.2 Hz", 46),
    "sp": ("Sierra Nevada", "6.6–8.2 Hz", 46),
    "nf": ("Nagycenk", "7.7–8.1 Hz", 42),
    "nc": ("NCK pattern", "r · −1 to 1", 46),
    "np": ("NCK profile", "24 UT hours", 36),
    "hr": ("Hornsund", "0–1.8 pT", 42),
    "fh": ("Fort Ch. H", "0–30 Hz", 70),
    "fd": ("Fort Ch. D", "0–30 Hz", 70),
    "ext": ("Plot listings", "UK FI SE CA", 48),
    "tm": ("Tomsk index", "captures", 30),
    "gc": ("GCI feed", "rows / day", 20),
}
CREDITS = {
    "fh": "The authors thank I.R. Mann, D.K. Milling and the rest of the CARISMA team for data.",
    "fd": "CARISMA is operated by the University of Alberta, funded by the Canadian Space Agency.   ·   Mann et al. (2008), doi:10.1007/s11214-008-9457-6",
    "ext": "Daily listings   ·   BGS ©NERC 2026   /   SGO, University of Oulu   /   ISEE, Nagoya University",
    "hy": "Hylaty, J. Kubisz & J. Młynarczyk   ·   doi:10.57903/UJ/NSRSLE and 10.57903/UJ/LOGPP8   ·   CC0 1.0",
    "polar": "Koloskov, Nickolaenko, Yampolsky & Budanov  ·  doi:10.5281/zenodo.5919944  ·  CC BY 4.0",
    "sp": "Rodríguez-Camacho & Salinas Extremera  ·  doi:10.30827/digibug.78099  ·  CC BY-NC 4.0",
    "nc": "Tacza, Bozóki, Sátori & Bór  ·  doi:10.5281/zenodo.19386232  ·  CC BY 4.0",
    "np": "Sátori, Bozóki & Prácser  ·  doi:10.5281/zenodo.13220677  ·  CC BY 4.0",
    "hr": "Németh et al.  ·  doi:10.5281/zenodo.20330408  ·  CC BY 4.0",
    "tm": "Internet Archive  ·  Tomsk shm.jpg capture index (UTC)  ·  capture time may differ from chart date",
    "gc": "HeartMath GCI public export  ·  UTC row availability only  ·  station assignments and units unresolved",
    "tom": "Tomsk State University  ·  sos70.ru/?page_id=1079  ·  aggregate from a partial example, time zone unknown",
}


def read(name):
    return json.loads((DATA / name).read_text())


def rows(name):
    with (DATA / name).open(newline="") as source:
        yield from csv.DictReader(source)


def dates(year):
    start = date(year, 1, 1)
    return [
        (start + timedelta(days=i)).isoformat()
        for i in range(365 + calendar.isleap(year))
    ]


def spectral_year(site, year, ids, allowed, order):
    """Map archive offsets before masking. Preserve absent dates and off-scale cells."""
    key = site.title() + "_" + str(year)
    if key not in order:
        return None
    labels = order[key]
    assert len(set(labels)) == len(labels)
    index = {d: i for i, d in enumerate(ids)}
    with gzip.open(DATA / "spectra" / (key + ".bin.gz")) as f:
        source = np.frombuffer(f.read(), dtype=np.uint8).reshape(
            len(labels), 2, 60, 144
        )
    assert source.max() <= 64
    # Off-scale (zero) pixels do not lower the average. Entirely off-scale = 0.
    bins = source.reshape(len(labels), 2, 60, PPD, 144 // PPD)
    mean = bins.sum(axis=-1) / np.maximum(1, np.count_nonzero(bins, axis=-1))
    blocks = np.rint(mean).astype("u1")
    full = np.full((2, 60, len(ids) * PPD), MISSING, dtype="u1")
    for i, label in enumerate(labels):
        if label in allowed:
            x = index[label] * PPD
            full[:, :, x : x + PPD] = blocks[i]
    assert (full[0, 0, ::PPD] != MISSING).sum() == len(allowed.intersection(ids))
    return full


def inputs():
    approved, excluded = read("dates.json"), read("spectrum-exclusions.json")
    approved = {s: set(a) - set(excluded[s]) for s, a in approved.items()}
    values = {}
    for series in read("days.json"):
        if series["mode"] != 1 or series["metric"] not in ("frequency", "peak"):
            continue
        values[series["station"] + series["channel"]] = {
            row[0]: row[7] for row in series["dates"] if row[7] is not None
        }
    march = list(rows("nck-1996.csv"))
    for d in march[0]:
        if d != "sample_index":
            values["NCKEz"][d] = statistics.median(float(r[d]) for r in march if r[d])
    for col in ("jan1", "jul1", "flag1"):
        values[col] = {r["date"]: float(r[col]) for r in rows("nck-dpfv.csv") if r[col]}
    monthly = defaultdict(list)
    for r in rows("nck-monthly.csv"):
        assert int(r["ut"]) == len(monthly[r["month"]])
        monthly[r["month"]].append(float(r["f1"]))
    values["profile"] = dict(monthly)
    captures = Counter()
    for r in rows("tomsk-index.csv"):
        if r["series"] == "shm":
            t = r["wayback_capture_utc"]
            captures[f"{t[:4]}-{t[4:6]}-{t[6:8]}"] += 1
    values["captures"] = dict(captures)
    audit = read("archive-summary.json")
    values["sample"] = {
        audit["tomsk"]["date"]: audit["tomsk"]["modes"][0]["fHz"]["median"]
    }
    feed = audit["feed"]
    start, end = [date.fromisoformat(feed[k][:10]) for k in ("firstUTC", "lastUTC")]
    assert feed["firstUTC"].endswith("T00:00:00Z") and feed["lastUTC"].endswith(
        "T23:00:00Z"
    )
    counts = {
        (start + timedelta(days=i)).isoformat(): 24
        for i in range((end - start).days + 1)
    }
    for gap in rows("gci-gaps.csv"):
        assert all(gap[k].endswith("T00:00:00Z") for k in ("start_utc", "end_utc"))
        a, b = [date.fromisoformat(gap[k][:10]) for k in ("start_utc", "end_utc")]
        assert (b - a).days * 24 == int(float(gap["hours"]))
        while a < b:
            assert counts[a.isoformat()] == 24
            counts[a.isoformat()] = 0
            a += timedelta(days=1)
    assert sum(counts.values()) == feed["rows"]
    values["feed"] = counts
    values["recent"] = catalog()
    return values, approved, read("spectra/index.json")


@lru_cache(None)
def font(size, weight):
    return ImageFont.truetype("DejaVuSans" + weight + ".ttf", size)


def text(canvas, x, y, label, size=32, color=INK, weight="", anchor="lm"):
    draw = ImageDraw.Draw(canvas)
    face = font(size, weight)
    box = draw.textbbox((x, y), label, font=face, anchor=anchor)
    if box[0] < 0 or box[2] > canvas.width or box[1] < 0 or box[3] > canvas.height:
        raise ValueError(f"Label overflow: {label}, {box}")
    draw.text((x, y), label, font=face, fill=color, anchor=anchor)
    return box[2]


def hatch(w, h):
    panel = Image.new("RGB", (w, h), VOID)
    pen = ImageDraw.Draw(panel)
    for x in range(-h, w, 18):
        pen.line((x, h, x + h, 0), fill=STRIPE, width=3)
    return panel


def ramp(image, x, y, width, stop=40):
    ramp = COLORS[np.rint(np.linspace(1, stop, width)).astype(int)]
    image.paste(Image.fromarray(np.repeat(ramp[None, :, :], 26, axis=0)), (x, y - 13))


class Plate:
    def __init__(self, year, values):
        self.year = year
        self.dates = dates(year)
        self.values = values
        self.width = len(self.dates) * PPD
        self.edges = [
            i * PPD for i, d in enumerate(self.dates) if d.endswith("-01")
        ] + [self.width]
        self.tracks, self.sources = {}, []
        self.details = {}
        self.kind = "Archive coverage"
        self.summary = (
            "Image capture dates and feed coverage only. No verified signal series."
        )
        self.sites = {}

    def series(self, key):
        return [self.values[key].get(d) for d in self.dates]

    def register(self, key, name, extra, plot, ticks=(), style="", source=None):
        assert plot.width == self.width and key not in self.tracks
        self.tracks[key] = (name, extra, plot, ticks, style)
        if source and source not in self.sources:
            self.sources.append(source)

    def background(self, mask, height):
        layer = hatch(self.width, height)
        pen = ImageDraw.Draw(layer)
        for i, present in enumerate(mask):
            if present:
                pen.rectangle((i * PPD, 0, (i + 1) * PPD - 1, height), fill=SURFACE)
        for x in self.edges:
            pen.line((x, 0, x, height), fill=LINE, width=2)
        return layer

    def polar(self, site, full):
        name = "Vernadsky" if site == "VER" else "SOUSY"
        ticks = ["48", "24", "0"] if site == "VER" else ["100%", "50%", "0%"]
        unit = "Hz" if site == "VER" else "relative height"
        available = full[0, 0, ::PPD] != MISSING
        self.sites[site] = "".join("1" if v else "0" for v in available)
        for channel, matrix in zip(("NS", "EW"), full):
            h = 300 if site == "VER" else 240
            layer = hatch(self.width, h)
            valid = matrix != MISSING
            img = Image.fromarray(COLORS[np.where(valid, matrix, 0)])
            box = (self.width, h)
            layer.paste(
                img.resize(box, Image.Resampling.NEAREST),
                (0, 0),
                Image.fromarray(valid).resize(box, Image.Resampling.NEAREST),
            )
            self.register(
                site[0].lower() + channel[0].lower(),
                f"{name}   /   {channel} magnetic spectrum   ·   {unit}",
                f"{available.sum()} of {len(self.dates)} days   ·   3 h per column",
                layer,
                ticks,
                source="polar",
            )

    def curve(
        self, key, label, keys, limits, unit, source, labels="NS / EW", height=240
    ):
        arrays = [self.series(k) for k in keys]
        valid = [any(y is not None for y in pair) for pair in zip(*arrays)]
        if not any(valid):
            return
        self.details.update(zip(keys, arrays))
        lo, hi = limits
        plot = self.background(valid, height)
        pen = ImageDraw.Draw(plot)
        pen.line((0, height // 2, self.width, height // 2), fill=GRID, width=2)
        for values, color in zip(arrays, (TEAL, GOLD)):
            last = None
            for i, v in enumerate(values):
                if v is None:
                    last = None
                    continue
                assert lo <= v <= hi and math.isfinite(v), (key, v)
                x, y = (
                    i * PPD + PPD // 2,
                    round(5 + (height - 11) * (hi - v) / (hi - lo)),
                )
                if last:
                    pen.line((*last, x, y), fill=color, width=5)
                pen.ellipse((x - 3, y - 3, x + 3, y + 3), fill=color)
                last = (x, y)
        if key == "nc":
            self.details["flag1"] = self.series("flag1")
            for i, warning in enumerate(self.details["flag1"]):
                if valid[i] and warning:
                    pen.rectangle(
                        (i * PPD, height - 10, i * PPD + PPD - 1, height), fill=BLUE
                    )
        count = sum(valid)
        extra = f"{count} days" if count != 1 else "1 day"
        self.register(
            key,
            label + "   ·   " + unit,
            extra,
            plot,
            [f"{x:g}" for x in (hi, (lo + hi) / 2, lo)],
            labels,
            source,
        )

    def recent(self):
        if self.year < 2021:
            return
        listing, samples, _through = self.values["recent"]
        absent = read("recent/unavailable.json")
        self.details["fchu"] = [
            int(any(samples[d]["windows"].values()))
            if d in samples
            else 0
            if d in absent
            else None
            for d in self.dates
        ]
        count = self.details["fchu"].count(1)
        # Keep the original horizontal calendar scale on annual and timeline products.
        for channel in ("H", "D"):
            h = 240
            plot = hatch(self.width, h)
            daily = []
            for i, d in enumerate(self.dates):
                series = samples.get(d, {}).get(channel)
                daily.append(band(series))
                if not series:
                    continue
                data = np.asarray(series[::-1], float)
                valid = np.isfinite(data)
                idx = np.rint(1 + 39 * np.clip((data[valid] + 25) / 25, 0, 1)).astype(
                    int
                )
                bars = np.array(plot.crop((PPD * i, 0, PPD * (i + 1), h)))
                bars[np.repeat(valid, 2), :, :] = np.repeat(COLORS[idx], 2, axis=0)[
                    :, None, :
                ]
                plot.paste(Image.fromarray(bars), (i * PPD, 0))
            self.details["fchu" + channel] = daily
            key = "f" + channel.lower()
            self.register(
                key,
                "Fort Churchill   /   " + channel + "   ·   00:00–00:03 UTC only",
                "−25 to 0 dB re 1 pT²/Hz",
                plot,
                ["30 Hz", "15", "0"],
                source=key,
            )
        listings = hatch(self.width, 160)
        pen = ImageDraw.Draw(listings)
        for j, key in enumerate(("esk", "kil", "abi", "ath")):
            last = max(listing[key])
            self.details[key] = [
                int(d in listing[key]) if d <= last else None for d in self.dates
            ]
            for i, v in enumerate(self.details[key]):
                if v is not None:
                    pen.rectangle(
                        (i * PPD, 40 * j, (i + 1) * PPD - 1, 40 * j + 34),
                        fill=BLUE if v else SURFACE,
                    )
        self.register(
            "ext",
            "Daily spectrogram listings   /   UK, Finland, Sweden, Canada",
            "Blue = plot listed",
            listings,
            source="ext",
        )
        self.kind = "Magnetic snapshots"
        self.summary = (
            f"Fort Churchill · {count} three-minute samples   /   Four station archives"
        )

    def other(self):
        self.curve(
            "sp",
            "Sierra Nevada   /   Daily median of mode 1",
            ("SNNS", "SNEW"),
            (6.6, 8.2),
            "Hz",
            "sp",
        )
        self.curve(
            "nf",
            "Nagycenk   /   Daily median of mode 1",
            ("NCKEz",),
            (7.7, 8.1),
            "Hz",
            "np",
            "Vertical electric",
            310,
        )
        self.curve(
            "hr",
            "Hornsund   /   Daily peak of mode 1",
            ("HRNEW",),
            (0, 1.8),
            "pT",
            "hr",
            "EW · 11–19 UT",
            360,
        )
        self.curve(
            "nc",
            "Nagycenk   /   Daily pattern correlation",
            ("jan1", "jul1"),
            (-1, 1),
            "r",
            "nc",
            "January / July",
            280,
        )
        profiles = [
            self.values["profile"].get(d[:7]) for d in self.dates if d.endswith("-01")
        ]
        if any(profiles):
            plot = hatch(self.width, 240)
            pen = ImageDraw.Draw(plot)
            for m, profile in enumerate(profiles):
                if profile:
                    assert len(profile) == 24
                    for hour, hz in enumerate(profile):
                        assert 7.7 <= hz <= 8.1
                        val = round(1 + (hz - 7.7) / 0.4 * 31)
                        pen.rectangle(
                            (
                                self.edges[m] + 2,
                                230 - hour * 10,
                                self.edges[m + 1] - 3,
                                239 - hour * 10,
                            ),
                            fill=tuple(COLORS[val]),
                        )
            self.register(
                "np",
                "Nagycenk   /   Mode 1 by month and UT hour",
                "7.7–8.1 Hz",
                plot,
                ["24", "12", "00"],
                "profile",
                "np",
            )
        self.recent()
        hits = self.series("captures")
        feed = self.series("feed")
        if any(hits):
            top = 1
            assert max(v or 0 for v in hits) <= top
            self.details["captures"] = [
                int(v or 0) if d <= "2026-12-12" else None
                for v, d in zip(hits, self.dates)
            ]
            h = 240 if not self.sites else 126
            plot = self.background([v is not None for v in self.details["captures"]], h)
            pen = ImageDraw.Draw(plot)
            for i, n in enumerate(hits):
                if n:
                    pen.rectangle(
                        (i * PPD + 1, h - round(n * h / top), i * PPD + PPD - 1, h - 1),
                        fill=BLUE,
                    )
            for i, value in enumerate(self.series("sample")):
                if value is not None:
                    self.details["sample"] = self.series("sample")
                    x = i * PPD + PPD // 2
                    pen.line((x, 0, x, h), fill=GOLD, width=7)

            self.register(
                "tm",
                "Tomsk   /   Archived sonogram captures per UTC day",
                f"{sum(n or 0 for n in hits)} index entries",
                plot,
                ["1", "", "0"],
                source="tm",
            )
        if any(x is not None for x in feed):
            self.details["feed"] = feed
            plot = hatch(self.width, 86)
            pen = ImageDraw.Draw(plot)
            for i, n in enumerate(feed):
                if n is not None:
                    pen.rectangle(
                        (i * PPD, 0, (i + 1) * PPD - 1, 85),
                        fill=TEAL if n == 24 else GOLD,
                    )
            self.register(
                "gc",
                "GCI   /   Public feed availability",
                f"{feed.count(24)} full days   ·   {feed.count(0)} absent",
                plot,
                (),
                "24 rows / 0 rows",
                "gc",
            )
        if self.sites:
            self.kind = "Magnetic spectra"
            self.summary = "   ·   ".join(
                f"{name} {self.sites[s].count('1')}/{len(self.dates)} days"
                for s, name in (("VER", "Vernadsky"), ("SOU", "SOUSY"))
                if s in self.sites
            )
        elif "fh" in self.tracks:
            if "sample" in self.details:
                self.sources.append("tom")
        elif "nf" in self.tracks:
            self.kind = "Electric frequency"
            self.summary = (
                "Nagycenk · 5–10 March · sample times unspecified"
                if self.year == 1996
                else "Nagycenk · 10–20 February · half-hour samples"
            )
        elif "nc" in self.tracks:
            self.kind = "Derived record"
            self.summary = "Nagycenk · mode 1 daily pattern correlations" + (
                " and monthly profiles" if "np" in self.tracks else ""
            )
        elif "hr" in self.tracks:
            self.kind = "Magnetic peaks"
            self.summary = "Hornsund · peak intensity in the 11–19 UT window"
        elif any(self.series("sample")):
            i = next(i for i, v in enumerate(self.series("sample")) if v)
            self.kind = "Partial sample"
            self.summary = f"Tomsk · 28 March only · mode 1 median {self.series('sample')[i]:.3f} Hz · 00:00–20:42 station time"
            self.sources.append("tom")

    def tile(self):
        # Identical axes and calendar edges on either side of a year boundary.
        tile = Image.new(
            "RGB", (self.width, sum(t[2] + 3 for t in TRACKS.values())), PAPER
        )
        y = 0
        blank = []
        for k, (_, _, h) in TRACKS.items():
            if k in self.tracks:
                part = self.tracks[k][2].resize((self.width, h), Image.Resampling.BOX)
                tile.paste(part, (0, y))
            else:
                blank.append((0, y, self.width, y + h))
            y += h + 3
        # Let the page draw unscaled hatching through entirely absent rows.
        indexed = tile.quantize(128, dither=Image.Dither.NONE)
        palette_rgb = indexed.getpalette()
        indexed.putpalette(palette_rgb + [0] * (768 - len(palette_rgb)))
        for box in blank:
            indexed.paste(255, box)
        return indexed

    def months(self, image, y):
        for m, x in enumerate(self.edges[:-1], 1):
            text(
                image,
                LEFT + (x + self.edges[m]) // 2,
                y,
                calendar.month_abbr[m].upper(),
                36,
                MUTED,
                "Mono",
                "mm",
            )
            ImageDraw.Draw(image).line(
                (LEFT + x, y - 18, LEFT + x, y + 18), fill=LINE, width=3
            )

    def plate(self):
        notes = []
        self.listing_top = None
        if "fh" in self.tracks:
            notes += [
                "Fort Churchill (Canada) · H and D induction coils · Each colored day column represents three minutes at midnight only.",
                "Median Welch power spectral density in 0.25 Hz bands. Fixed display limits. Instrument response and noise can influence the bands.",
                "ESK, KIL, ABI and ATH mark dated entries at Eskdalemuir, Kilpisjärvi, Abisko and Athabasca. Listed images may be blank.",
            ]
        if self.sites:
            notes += [
                "Each column averages three hours of chart colors. Source scales vary. Brightness cannot measure field strength.",
                "First-mode lines show daily medians of the readable hourly estimates. A trace and a spectrum can have different gaps.",
            ]
        if "SOU" in self.sites:
            notes += [
                "SOUSY uses relative plot height because its frequency labels conflict. Dark blue includes the color floor."
            ]
        if "nc" in self.tracks:
            notes += [
                "Nagycenk r compares the daily pattern with seasonal templates. Blue ticks mark low-quality results. Dates use source labels."
            ]
        if "np" in self.tracks:
            notes += [
                "Each monthly profile shows 24 hourly frequency bins. Individual dates cannot be inferred from these monthly averages."
            ]
        if "tm" in self.tracks or "gc" in self.tracks:
            notes += [
                "The archive index and feed describe public records. Their counts cannot establish signal strength or station downtime."
            ]
        notes += [
            "Hatching marks unavailable or excluded records. Line gaps are left open. Daily medians can include partial days."
        ]
        if "sample" in self.details:
            notes += [
                "The amber mark on the Tomsk track locates the separate 28 March sample. It is excluded from the capture count."
            ]
        headers = 334
        h = headers + sum(track[2].height + 114 for track in self.tracks.values())
        inset = 0
        if "fh" in self.tracks:
            inset += 732
        if self.year in (2022, 2023):
            inset += 716
            self.sources.append("hy")
        footer = 230 + 43 * len(notes) + 38 * len(self.sources)
        out = Image.new("RGB", (LEFT + self.width + RIGHT, h + footer + inset), PAPER)
        pen = ImageDraw.Draw(out)
        end = LEFT + self.width
        text(out, LEFT, 69, str(self.year), 82, TEAL, "Mono-Bold")
        text(out, LEFT + 256, 69, "Schumann resonance", 62, INK, "-Bold")
        text(
            out,
            end,
            72,
            f"01 JAN — 31 DEC    /    {len(self.dates)} DAYS",
            36,
            MUTED,
            "Mono",
            "rm",
        )
        text(out, LEFT, 160, self.kind + "    /    " + self.summary, 38)
        if "fh" in self.tracks:
            text(out, end - 430, 158, "−25", 32, MUTED, "", "rm")
            ramp(out, end - 395, 158, 280)
            text(out, end, 158, "0 dB", 32, MUTED, "", "rm")
        if self.sites:
            text(out, end - 430, 158, "Low", 32, MUTED, "", "rm")
            ramp(out, end - 395, 158, 280)
            text(out, end, 158, "High", 32, MUTED, "", "rm")
        pen.line((LEFT, 221, end, 221), fill=LINE, width=3)
        if "fh" in self.tracks:
            # Separate, explicitly labelled insets. The calendar below remains unwarped.
            y = 241
            text(
                out,
                LEFT,
                y + 28,
                "First of each month   /   Fort Churchill",
                39,
                INK,
                "-Bold",
            )
            text(
                out,
                end,
                y + 28,
                "Up to 17 windows  ·  00:00–00:03 UTC",
                32,
                MUTED,
                "Mono",
                "rm",
            )
            for m in range(12):
                x = LEFT + round(self.width * m / 12)
                w = round(self.width * (m + 1) / 12) - round(self.width * m / 12) - 10
                text(
                    out,
                    x + w // 2,
                    y + 94,
                    "01 " + calendar.month_abbr[m + 1].upper(),
                    31,
                    MUTED,
                    "Mono",
                    "mm",
                )
                d = f"{self.year}-{m + 1:02d}-01"
                for j, ch in enumerate("HD"):
                    top = y + 130 + j * 251
                    if m == 0:
                        for vt, label in enumerate(("30 Hz", ch, "0")):
                            text(
                                out,
                                LEFT - 24,
                                top + 15 + 105 * vt,
                                label,
                                31,
                                MUTED,
                                "Mono",
                                "rm",
                            )
                    picture = hatch(w, 240)
                    item = self.values["recent"][1].get(d)
                    if item:
                        a = np.array(item[ch + "map"][::-1], float)
                        valid = np.isfinite(a)
                        color = COLORS[
                            np.rint(
                                1 + 39 * np.clip((np.nan_to_num(a) + 25) / 25, 0, 1)
                            ).astype(int)
                        ]
                        resize_method = Image.Resampling.NEAREST
                        picture.paste(
                            Image.fromarray(color).resize((w, 240), resize_method),
                            (0, 0),
                            Image.fromarray(valid.astype("u1") * 255).resize(
                                (w, 240), resize_method
                            ),
                        )
                    out.paste(picture, (x, top))
            text(
                out,
                LEFT,
                y + 669,
                "Each panel magnifies a single three-minute sample. Time runs left to right in 10-second steps. Frequency increases upwards.",
                31,
            )
            headers += 732
            h += 732
        self.months(out, headers - 56)
        y = headers
        self.bounds = [y + 88, h - 26]
        for k, (label, extra, plot, ticks, style) in self.tracks.items():
            edge = text(out, LEFT, y + 37, label, 38, INK, "-Bold")
            if style == "profile":
                ramp(out, end - 525, y + 37, 258, 32)
            elif style:
                x = edge + 65
                for col, word in zip((TEAL, GOLD), style.split(" / ")):
                    pen.ellipse((x, y + 26, x + 23, y + 49), fill=col)
                    x = text(out, x + 36, y + 37, word, 33, MUTED) + 43
                assert x < end - pen.textlength(extra, font=font(32, "Mono")), (
                    k,
                    extra,
                )
            text(out, end, y + 37, extra, 32, MUTED, "Mono", "rm")
            y += 88
            out.paste(plot, (LEFT, y))
            if k == "ext":
                self.listing_top = y
                for j, station in enumerate(("ESK", "KIL", "ABI", "ATH")):
                    text(
                        out,
                        LEFT - 24,
                        y + 17 + 40 * j,
                        station,
                        28,
                        MUTED,
                        "Mono",
                        "rm",
                    )
            if ticks:
                for i, tick in enumerate(ticks):
                    text(
                        out,
                        LEFT - 24,
                        y + 14 + i * (plot.height - 28) // 2,
                        tick,
                        31,
                        MUTED,
                        "Mono",
                        "rm",
                    )
            for x in self.edges:
                pen.line((LEFT + x, y - 15, LEFT + x, y - 2), fill=MUTED, width=3)
            y += plot.height + 26
        assert y == h
        self.months(out, y + 22)
        if self.year in (2022, 2023):
            d = {2022: "2022-01-15", 2023: "2023-09-01"}[self.year]
            sample = read("recent/" + d + ".json")
            text(
                out,
                LEFT,
                y + 74,
                "Hylaty, Poland   /   " + d + " only",
                39,
                INK,
                "-Bold",
            )
            ramp(out, end - 999, y + 74, 280)
            text(out, end, y + 74, "4 to 23 dB re 1 count²/Hz", 32, MUTED, "Mono", "rm")
            for j, ch in enumerate(("NS", "EW")):
                top = y + 131 + j * 236
                for vt, label in enumerate(("40 Hz", ch, "0")):
                    text(
                        out,
                        LEFT - 24,
                        top + 15 + 95 * vt,
                        label,
                        31,
                        MUTED,
                        "Mono",
                        "rm",
                    )
                a = np.array(sample[ch][::-1], float)
                assert a.shape == (80, 144) and np.isfinite(a).all()
                color = COLORS[
                    np.rint(1 + 39 * np.clip((a - 4) / 19, 0, 1)).astype(int)
                ]
                out.paste(
                    Image.fromarray(color).resize(
                        (self.width, 220), Image.Resampling.NEAREST
                    ),
                    (LEFT, top),
                )
            for hr in range(0, 25, 2):
                text(
                    out,
                    LEFT + round(self.width * hr / 24),
                    y + 618,
                    f"{hr:02d}",
                    30,
                    MUTED,
                    "Mono",
                    "mm",
                )
            exposure = (
                "First 20 seconds every ten minutes"
                if self.year == 2022
                else "All ten minutes per column"
            )
            text(
                out,
                LEFT,
                y + 676,
                exposure
                + " · Assumed UT hours · Uncalibrated counts · Different scale from Fort Churchill",
                31,
            )
            y += 716
        pen.line((LEFT, y + 78, end, y + 78), fill=LINE, width=3)
        text(
            out,
            LEFT,
            y + 130,
            "RESONANCE OBSERVATORY    /    ANNUAL ARCHIVE",
            32,
            TEAL,
            "Mono",
        )
        text(
            out,
            end,
            y + 130,
            "occult-kranti.github.io/resonance-lab/observatory/#years",
            30,
            MUTED,
            "Mono",
            "rm",
        )
        y += 190
        for line in notes:
            text(out, LEFT, y, line, 32)
            y += 43
        y += 25
        for key in self.sources:
            text(out, LEFT, y, CREDITS[key], 29, MUTED)
            y += 38
        return out

    def publish(self, folder):
        out = self.plate()
        meta = PngImagePlugin.PngInfo()
        meta.add_itxt("Title", f"Schumann resonance · {self.year} · {self.kind}")
        meta.add_itxt(
            "Description",
            self.summary
            + "\nAdapted annual charts. See docs/years.md for processing and rights.",
        )
        meta.add_itxt("Source", "\n".join(CREDITS[k] for k in self.sources))
        filename = f"schumann-{self.year}.png"
        out.save(folder / filename, pnginfo=meta, dpi=(300, 300))
        self.tile().save(folder / f"strip-{self.year}.png", transparency=255)
        if self.listing_top:
            # Same 17x120 observed bins per month used by the magnified insets.
            bands = Image.new("RGBA", (216, 240))
            for m in range(12):
                x = LEFT + round(self.width * m / 12)
                stop = LEFT + round(self.width * (m + 1) / 12) - 10
                sample = self.values["recent"][1].get(f"{self.year}-{m + 1:02}-01")
                if not sample:
                    continue
                for j, ch in enumerate(("H", "D")):
                    if not sample["windows"][ch]:
                        continue
                    top = 371 + 251 * j
                    block = out.crop((x, top, stop, top + 240)).resize(
                        (17, 120), Image.Resampling.NEAREST
                    )
                    bands.paste(block, (18 * m, 120 * j))
            bands.save(folder / f"months-{self.year}.png")
        return {
            "year": self.year,
            "days": len(self.dates),
            "kind": self.kind,
            "summary": self.summary,
            "file": filename,
            "width": out.width,
            "bounds": self.bounds,
            **(
                {"listingTop": self.listing_top, "inset": [371, 862]}
                if self.listing_top
                else {}
            ),
            "height": out.height,
            "spectra": self.sites,
            "tracks": list(self.tracks),
            "sha256": hashlib.sha256((folder / filename).read_bytes()).hexdigest(),
        }


def build_year(year, values, approved, order):
    plate = Plate(year, values)
    for site, name in (("VER", "Vernadsky"), ("SOU", "SOUSY")):
        bands = spectral_year(site, year, plate.dates, approved[site], order)
        if bands is not None:
            plate.polar(site, bands)
            plate.curve(
                site[0].lower() + "f",
                name + "   /   Daily median of mode 1",
                (site + "NS", site + "EW"),
                (7.5, 8.2),
                "Hz",
                "polar",
            )
    plate.other()
    return plate


def main(since=None):
    values, approved, order = inputs()
    first, last = min(values["jan1"]), max(max(values["feed"]), values["recent"][2])
    OUTPUT.mkdir(exist_ok=True)
    charts = []
    daily = {}
    if since:
        charts = [
            row for row in read("years/index.json")["years"] if row["year"] < since
        ]
        daily = {
            int(y): v for y, v in read("years/values.json").items() if int(y) < since
        }
        assert len(charts) == len(daily) == since - int(first[:4])
    for year in range(since or int(first[:4]), int(last[:4]) + 1):
        plate = build_year(year, values, approved, order)
        row = plate.publish(OUTPUT)
        print(year, row["kind"], row["summary"], flush=True)
        charts.append(row)
        daily[year] = plate.details
    (OUTPUT / "values.json").write_text(
        json.dumps(daily, allow_nan=False, separators=(",", ":")) + "\n"
    )
    # Fixed member metadata for repeatable offline downloads.
    package = OUTPUT / "schumann-year-charts.zip"
    with ZipFile(package, "w", compression=ZIP_STORED) as z:
        for entry in charts:
            z.writestr(ZipInfo(entry["file"]), (OUTPUT / entry["file"]).read_bytes())
        z.writestr(
            ZipInfo("sources-and-methods.md"), Path("docs/years.md").read_bytes()
        )
    info = {
        "through": values["recent"][2],
        "valuesSHA256": hashlib.sha256(
            (OUTPUT / "values.json").read_bytes()
        ).hexdigest(),
        "left": LEFT,
        "ppd": PPD,
        "tracks": TRACKS,
        "years": charts,
        "archive": package.name,
        "size": package.stat().st_size,
    }
    (OUTPUT / "index.json").write_text(
        json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
