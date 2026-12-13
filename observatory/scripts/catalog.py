"""List distributable artifacts, separating source records from reduced displays."""

from pathlib import Path
import json

data = Path("data")
labels = {
    "source-register.csv": "Source register · SHA-256 and permissions",
    "event-summary.csv": "Event comparisons · 362 choices × 25 series",
    "event-hours.csv": "Timing · five outcomes in the event hour",
    "missing-at-flags.csv": "Missingness at other stations’ anomaly times",
    "missing-at-flags-hours.csv": "Individual overlapping gap and anomaly hours",
    "flare-timing.csv": "Solar flare profiles · six hours before and after",
    "moon-timing.csv": "New Moon checks · calendar rotations",
    "sky-events.json": "M and X flare candidates and planetary clusters",
    "sky-coverage.csv": "NOAA source retrieval and coverage by date",
    "lunar-years.csv": "Chinese and Saudi Hijri dates by civil date",
    "lunar-holidays.json": "Supplementary lunar calendar labels",
    "event-book.json.gz": "Explorer event index (JSON.gz)",
    "event-days.json.gz": "Daily data with hourly coverage masks (JSON.gz)",
    "repeated-context.csv.gz": "Repeated dates · joined measures and labels (CSV.gz)",
    "event-context.csv.gz": "All intervals · linked date context (CSV.gz)",
    "reliability.csv": "Recoverability and missing hours by series",
    "sierra-fit-daily.csv": "Spain · alternate fit Q and saturation",
    "review.json": "Independent numerical checks",
    "days.json": "Daily summaries · all analysis series",
    "repeated.json": "Repeated dates · controls and differences",
    "episodes.csv": "Analysis intervals · missing and flagged",
    "contrasts.csv": "All comparisons and adjustments",
    "sierra.csv.gz": "Spain · ten-minute measurements (CSV.gz, BY-NC)",
    "sierra-gaps.csv": "Spain · ten-minute gaps and overlap",
    "polar.csv": "Polar chart estimates · hourly",
    "polar-images.csv": "Polar image register · original file checksums",
    "simultaneous.csv": "Simultaneous station flags and gaps",
    "availability.csv": "Coverage · station, month, year, hour",
    "tomsk-index.csv": "Tomsk · archived image index",
    "wera-index.csv": "WERA · chart inventory",
    "scores.csv": "Robust scores · all flags",
    "deposits.json": "Zenodo sources · authors, rights and hashes",
    "station-sources.json": "Native station sources",
    "sierra-source.json": "Sierra Nevada primary series",
    "profiles.json": "Monthly diurnal profiles · six stations",
}
files = [
    p
    for p in data.iterdir()
    if p.is_file() and p.name not in ["catalog.json", "manifest.json"]
]


def size(x):
    return f"{x / 1048576:.1f} MB" if x >= 1048576 else f"{x / 1024:.1f} kB"


(data / "catalog.json").write_text(
    json.dumps(
        [
            dict(
                file=p.name,
                label=labels.get(p.name, p.name),
                size=size(p.stat().st_size),
            )
            for p in sorted(
                files,
                key=lambda p: (
                    list(labels).index(p.name) if p.name in labels else 90,
                    p.name,
                ),
            )
        ],
        indent=1,
    )
)
