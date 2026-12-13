"""Render the lag estimates from the space-weather context check as a static figure."""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def diagram(data, *, station=False):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 438" role="img" aria-labelledby="title description">',
        '<title id="title">Geomagnetic storm-day probability relative to matched dates</title>',
        '<desc id="description">The largest contrast occurs three days after a remote halo coronal mass ejection report, and on the day of a recorded near-Earth plasma arrival. Whiskers show pointwise 95% intervals.</desc>',
        '<rect width="800" height="438" rx="12" fill="#0e1926"/>',
        '<g font-family="system-ui,sans-serif" fill="#f1f5f9">',
        '<text x="29" y="35" font-weight="700" font-size="20">Excess probability of a storm day (Kp ≥ 5)</text>',
        '<text x="29" y="60" font-size="14" fill="#a0b1c4">Percentage points above matched dates  ·  Pointwise 95% intervals</text>',
    ]

    if station:
        parts[1] = (
            '<title id="title">Vernadsky NS relative frequency before and after the Kp threshold</title>'
        )
        parts[2] = (
            '<desc id="description">Matched north–south trace differences were already positive before Kp reached five. The two selections include days with 27 observed hours and an additional restriction against prior storm activity.</desc>'
        )
        parts[5] = (
            '<text x="29" y="35" font-weight="700" font-size="20">Vernadsky NS · Frequency difference from matched days</text>'
        )
        parts[6] = (
            '<text x="29" y="60" font-size="14" fill="#a0b1c4">Millihertz (0.001 Hz)  ·  Pointwise 95% intervals  ·  Digitized first-mode trace</text>'
        )

    def y(p):
        return 350 - 12000 * p if station else 355 - 610 * p

    for grid in range(0, 21, 5) if station else range(0, 41, 10):
        yy = y(grid / (1000 if station else 100))
        parts.append(
            f'<path d="M76 {yy}H764" stroke="{"#7a90a4" if grid == 0 else "#304153"}"/>'
        )
        parts.append(
            f'<text x="58" y="{yy + 5}" text-anchor="end" fill="#a0b1c4" font-size="14">{grid}</text>'
        )
    for lag in range(-4, 5):
        xp = 420 + 77 * lag
        parts.append(
            f'<text x="{xp}" y="397" text-anchor="middle" fill="#a0b1c4" font-size="14">{lag * (3 if station else 1):+d}</text>'
        )
    if station:
        exposures = [
            {
                "lags": [
                    {
                        "lag": v["lagHours"] // 3,
                        "eligible": v["n"],
                        "effect": v["meanHz"],
                        "ci": v["ci"],
                    }
                    for v in data[k]["slots"]
                ]
            }
            for k in ["aligned", "isolatedAligned"]
        ]
    else:
        exposures = data["exposures"]
    for i, exposure in enumerate(exposures):
        color = ["#ffc174", "#66e2bf"][i]
        label = ["Remote halo CME report", "Near-Earth plasma onset"][i]
        if station:
            label = ["Complete windows", "Quiet previous day and controls"][i]
        x0 = 84 + 352 * i
        parts.append(
            f'<text x="{x0}" y="89" fill="{color}" font-size="14">{["●", "■"][i]}  {label}  ·  {exposure["lags"][0]["eligible"]} days</text>'
        )
        for item in exposure["lags"]:
            xp = 420 + 77 * item["lag"] + (-9 if i == 0 else 9)
            yy = y(item["effect"])
            bot, top = map(y, item["ci"])
            parts.append(
                f'<path d="M{xp} {top:.1f}V{bot:.1f}m-4 0h8M{xp - 4} {top:.1f}h8" stroke="{color}" stroke-width="1.8" fill="none"/>'
            )
            if i:
                parts.append(
                    f'<rect x="{xp - 4}" y="{yy - 4:.1f}" width="8" height="8" fill="{color}"/>'
                )
            else:
                parts.append(
                    f'<circle cx="{xp}" cy="{yy:.1f}" r="4.5" fill="{color}"/>'
                )
    parts.extend(
        [
            '<text x="420" y="423" text-anchor="middle" font-size="14">UTC days relative to the catalog date</text>',
            "</g></svg>",
        ]
    )
    if station:
        parts[-2] = parts[-2].replace(
            "UTC days relative to the catalog date",
            "Hours from the start of the first three-hour interval with Kp ≥ 5",
        )
    return "\n".join(parts).replace(">+0<", ">0<") + "\n"


if __name__ == "__main__":
    source = json.loads((DATA / "solar-delay.json").read_text())
    (DATA / "solar-delay.svg").write_text(diagram(source))
