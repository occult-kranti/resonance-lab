"""Context-only calendar and space-weather analyses specified in docs/context-protocol.md."""

import csv
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from statsmodels.stats.multitest import multipletests

DATA = Path(__file__).resolve().parents[1] / "data"
WEEKLY = (7, 14, 21, 28)
NONWEEKLY = (5, 11, 17, 23)
DRAWS = 9999
SEED = 7301


def get_inputs():
    with (DATA / "space-flags.csv").open() as f:
        reader = csv.DictReader(f)
        days = {}
        for r in reader:
            day = date.fromisoformat(r.pop("date"))
            days[day] = {n: int(value) if value else None for n, value in r.items()}
    assert len(days) == (max(days) - min(days)).days + 1
    return days


def matched_rows(exposures, offsets):
    # Empty exposure entries cannot act as controls. A control may be reused.
    for day, value in exposures.items():
        if value == 1:
            controls = []
            for n in offsets:
                before, after = day - timedelta(days=n), day + timedelta(days=n)
                if exposures.get(before) == 0 and exposures.get(after) == 0:
                    controls.extend([before, after])
            if controls:
                yield day, controls


def summarize(rows, test=True):
    targets = np.asarray([x[1] for x in rows], dtype=float)
    controls = np.asarray([x[2] for x in rows], dtype=float)
    differences = targets - controls
    years = np.array([x[0].year for x in rows])
    total_pairs = sum(x[3] for x in rows)
    blocks = np.unique(years)
    effect = float(differences.mean())
    result = {
        "eligible": len(rows),
        "pairs": total_pairs,
        "years": len(blocks),
        "targetHits": int(targets.sum()),
        "targetRate": float(targets.mean()),
        "controlRate": float(controls.mean()),
        "effect": effect,
    }
    if not test:
        return result
    assert len(blocks) >= 10 and len(rows) >= 20
    grouped = np.array([differences[years == y].sum() for y in blocks])
    sizes = np.array([(years == y).sum() for y in blocks])
    rng = np.random.default_rng(SEED)
    ids = rng.integers(len(blocks), size=(DRAWS, len(blocks)))
    simulated = grouped[ids].sum(axis=1) / sizes[ids].sum(axis=1)
    signs = rng.choice([-1, 1], size=(DRAWS, len(blocks)))
    tails = np.count_nonzero(
        np.abs((grouped * signs).sum(axis=1)) >= abs(grouped.sum()) - 1e-10
    )
    result["p"] = float((1 + tails) / (1 + DRAWS))
    result["ci"] = np.quantile(simulated, [0.025, 0.975]).tolist()
    return result


def adjust(results):
    for key, method in [("holm", "holm"), ("bh", "fdr_bh")]:
        adjusted = multipletests([r["p"] for r in results], method=method)[1]
        for result, value in zip(results, adjusted, strict=True):
            result[key] = float(value)


def calendar_rows(days):
    def selected(day):
        return day.day == day.month

    out = {"outcome": "UTC date contains new or full moon", "periods": []}
    tests = []
    new = {d for d, values in days.items() if values["Lunar New Moon"]}
    full = {d for d, values in days.items() if values["Lunar Full Moon"]}
    lunar = new | full
    assert not new & full
    periods = [
        ("1961–2025", date(1961, 1, 1), date(2025, 12, 31)),
        ("1932–2026", min(days), max(days)),
    ]
    audit = []
    for label, start, end in periods:
        exposures = {d: int(selected(d)) for d in days if start <= d <= end}
        targets = [d for d in exposures if selected(d)]
        period = {
            "id": label,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "repeats": len(targets),
            "new": len(set(targets) & new),
            "full": len(set(targets) & full),
            "allDates": len(exposures),
            "allDatesLunar": len(lunar & set(exposures)),
            "rows": [],
            "comparisons": [],
        }
        out["periods"].append(period)
        for month in range(1, 13):
            dates = [d for d in targets if d.month == month]
            n = [d.year for d in dates if d in new]
            f = [d.year for d in dates if d in full]
            period["rows"].append(
                {
                    "month": month,
                    "repeats": len(dates),
                    "new": len(n),
                    "full": len(f),
                    "newYears": n,
                    "fullYears": f,
                }
            )
        for name, offsets in [("weekly", WEEKLY), ("nonweekly", NONWEEKLY)]:
            rows = []
            matched = dict(matched_rows(exposures, offsets))
            for d in targets:
                ctrl = matched.get(d, [])
                hits = sum(other in lunar for other in ctrl)
                if ctrl:
                    rows.append((d, int(d in lunar), hits / len(ctrl), len(ctrl) // 2))
                audit.append(
                    [
                        label,
                        name,
                        d.isoformat(),
                        int(d in lunar),
                        len(ctrl) // 2,
                        hits if ctrl else "",
                        " ".join(map(str, ctrl)),
                    ]
                )
            result = {"design": name, "offsets": list(offsets), **summarize(rows)}
            result["controlRateGivenTargetHit"] = float(
                np.mean([r[2] for r in rows if r[1]])
            )
            result["unmatched"] = [d.isoformat() for d in targets if d not in matched]
            result["pairHistogram"] = {
                str(n): sum(len(ctrl) == 2 * n for ctrl in matched.values())
                for n in range(1, 5)
            }
            period["comparisons"].append(result)
            tests.append(result)
    adjust(tests)
    with (DATA / "calendar-pairs.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "period",
                "design",
                "target",
                "lunar",
                "pairs",
                "controlsWithPhase",
                "controlsUTC",
            ]
        )
        writer.writerows(audit)
    return out


def contrasts(matches, ix, weather):
    return [
        (
            d,
            weather[d][ix],
            sum(weather[c][ix] for c in ctrl) / len(ctrl),
            len(ctrl) // 2,
        )
        for d, ctrl in matches.items()
    ]


def solar_rows(days):
    out = {
        "outcome": "Daily maximum Kp >= 5",
        "lagDefinition": "outcome UTC day minus exposure UTC day",
        "exposures": [],
    }
    tests = []
    offsets = range(-4, 5)
    storms = {d: v["Kp >= 5"] for d, v in days.items()}
    for name in ("Solar halo CME", "ICME onset"):
        exposures = {d: v[name] for d, v in days.items() if v[name] is not None}
        weather = {
            d: [storms.get(d + timedelta(days=k)) for k in offsets] for d in exposures
        }
        valid = {d: e for d, e in exposures.items() if None not in weather[d]}
        counts = {
            "name": name,
            "start": str(min(exposures)),
            "end": str(max(exposures)),
            "catalogDays": len(exposures),
            "exposed": sum(exposures.values()),
            "unavailable": len(days) - len(exposures),
            "completeStormWindows": len(valid),
            "lags": [],
        }
        out["exposures"].append(counts)
        weekly = dict(matched_rows(valid, WEEKLY))
        nonweekly = dict(matched_rows(valid, NONWEEKLY))
        for idx, k in enumerate(offsets):
            rows = contrasts(weekly, idx, weather)
            result = {"lag": k, **summarize(rows)}
            result["nonweekly"] = summarize(
                contrasts(nonweekly, idx, weather), test=False
            )
            result["through2010"] = summarize(
                [r for r in rows if r[0].year <= 2010], test=False
            )
            result["from2011"] = summarize(
                [r for r in rows if r[0].year >= 2011], test=False
            )
            counts["lags"].append(result)
            tests.append(result)
    adjust(tests)
    return out


def run():
    days = get_inputs()
    for name, data in [
        ("calendar", calendar_rows(days)),
        ("solar-delay", solar_rows(days)),
    ]:
        data["draws"] = DRAWS
        data["seed"] = SEED
        (DATA / f"{name}.json").write_text(
            json.dumps(data, indent=2, allow_nan=False, ensure_ascii=False) + "\n"
        )


if __name__ == "__main__":
    run()
