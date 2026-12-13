"""Accessible vector figure comparing ephemeris and constant-period calendar counts."""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "data/calendar-root-alias.csv").open() as f:
    rows = [r for r in csv.DictReader(f) if r["start"] == "1961" and r["end"] == "2025"]

assert len(rows) == 9
svg = [
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 485" role="img" aria-labelledby="title desc">
<title id="title">A calendar can reproduce the lunar pattern</title>
<desc id="desc">Among 804 new moons, 208 fall on digital root 2 and only two on root 6.
A model with a constant lunar month gives counts of 212 and two, respectively.
Full moons show a similarly strong concentration in other digital roots.</desc>
<rect width="940" height="485" fill="#f9faf8"/>
<g fill="#142c38" font-family="Arial, Helvetica, sans-serif" font-size="15">
<text x="40" y="47" font-size="27" font-weight="700">A calendar can reproduce the lunar pattern</text>
<text x="40" y="77">Counts by digital root of the UTC date, 1961–2025</text>
<rect x="551" y="64" width="13" height="13" fill="#426879"/>
<text x="571" y="77">Ephemeris</text>
<circle cx="688" cy="71" r="5" fill="white" stroke="#142c38" stroke-width="2"/>
<text x="701" y="77">Constant lunar month</text>"""
]
for k, (phase, color) in enumerate([("new", "#00786f"), ("full", "#98601f")]):
    x0 = 75 + k * 441
    svg.append(
        f'<text x="{x0}" y="122" font-size="18" font-weight="700">{phase.title()} moons · 804 events</text>'
    )
    for y in [0, 50, 100, 150, 200]:
        svg.append(f'<path d="M{x0} {380 - y}h370" stroke="#ccd5d7"/>')
        svg.append(f'<text x="{x0 - 10}" y="{385 - y}" text-anchor="end">{y}</text>')
    for i, r in enumerate(rows):
        x = x0 + 21 + i * 41
        a, b = int(r[phase]), int(r["mean_month_" + phase])
        svg.append(
            f"<g><title>Root {i + 1}, {a} ephemeris, {b} constant-period</title>"
        )
        svg.append(
            f'<rect x="{x - 12}" y="{380 - a}" width="24" height="{a}" fill="{color}"/>'
        )
        svg.append(
            f'<circle cx="{x}" cy="{380 - b}" r="5" fill="white" stroke="#142c38" stroke-width="2"/>'
        )
        svg.append(
            f'<text x="{x}" y="{368 - max(a, b)}" text-anchor="middle" font-size="14">{a}</text>'
        )
        svg.append(f'<text x="{x}" y="404" text-anchor="middle">{i + 1}</text></g>')
svg.append("""<text x="40" y="446">The comparison clock advances 29.53059 days per cycle from the new moon of 6 January 2000.</text>
<text x="40" y="468">Digital root means adding all YYYYMMDD digits repeatedly until one digit remains. No station signal enters this figure.</text>
</g></svg>""")
(ROOT / "docs/calendar-alias.svg").write_text("\n".join(svg) + "\n")
