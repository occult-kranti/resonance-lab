"""Build calendar exposure flags. Empty cells denote unavailable exposures."""

import csv
import json
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
PHASES = (
    "New Moon",
    "Full Moon",
    "First Quarter",
    "Last Quarter",
    "perigee",
    "apogee",
    "Supermoon",
    "Micromoon",
)
NAMES = ["Lunar " + phase for phase in PHASES] + [
    "Lunar eclipse",
    "Solar eclipse",
    "Solar M/X report",
    "Solar halo CME",
    "Solar F10.7 >= 150",
    "ICME onset",
    "Kp >= 5",
    "Dst <= -50",
    "Equinox",
    "Solstice",
    "Venus–Jupiter conjunction",
    "Planet alignment",
]


def threshold(value, condition):
    return None if value is None else condition(value)


def flags(daily, events):
    names = defaultdict(set)
    for e in events:
        names[e["date"]].add(e["name"])
    for day, values in daily["days"].items():
        w = dict(zip(daily["fields"], values, strict=True))
        n = names[day]
        f = [phase in n or "Lunar " + phase in n for phase in PHASES]
        f.extend(
            [
                any(name.endswith("lunar eclipse") for name in n),
                any(name.endswith("solar eclipse") for name in n),
                threshold(w["flaresMX"], bool),
                None if w["cme"] is None else "Halo CME report" in n,
                threshold(w["f107"], lambda v: v >= 150),
                threshold(w["icme"], bool),
                threshold(w["kp"], lambda v: v >= 5),
                threshold(w["dst"], lambda v: v <= -50),
                any(name.endswith("equinox") for name in n),
                any(name.endswith("solstice") for name in n),
                "Venus–Jupiter conjunction" in n,
                any(name.startswith("Alignment") for name in n),
            ]
        )
        assert len(f) == len(NAMES)
        yield [day] + [None if x is None else int(x) for x in f]


if __name__ == "__main__":
    daily = json.loads((DATA / "space.json").read_text())
    events = json.loads((DATA / "astro.json").read_text())
    with (DATA / "space-flags.csv").open("w") as out:
        w = csv.writer(out)
        w.writerow(["date", *NAMES])
        w.writerows(flags(daily, events))
