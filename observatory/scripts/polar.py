"""Reconstruct *plotted* hourly medians. No inference from chart shade to power."""

from collections import Counter
from datetime import datetime
import csv, gzip, hashlib, json, re, sys
from pathlib import Path
from zipfile import ZipFile
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np

cv2.setNumThreads(1)
OUT = Path("data")
WIDTH, HEIGHT = 144, 60
CUT = np.linspace(33, 554, 25)


def traces(img):
    if img.shape != (449, 600, 3) or not all(
        img[y, x, 0] == 38 for y, x in [(21, 74), (414, 74), (379, 33), (379, 554)]
    ):
        raise ValueError("unrecognized axes")
    # Printed 00:00:00–24:00:00 UT heading. Other windows are not a daily grid.
    template = hashlib.sha256(img[:20, 168:300].tobytes()).hexdigest()
    if template not in {
        "3acefc8bf42ab2078b84dbf4dbc2ce093cf029c9625152ca0c13bfbb7b2a7327",
        "f280fae27e7d405dcc7d50fe8f1f1ba16e16e29db8b6805211c010d921782d6e",
    }:
        raise ValueError("nonstandard time header")
    # Mask legend and require saturated cores of MATLAB's blue and orange strokes.
    b, g, r = cv2.split(img)
    for ch, mask in [
        ("NS", (b >= 175) & (r < 70) & (g < 170)),
        (
            "EW",
            ((b < 87) & (r > 190) & (g < 143))
            | ((b < 70) & (r < 70) & (g >= 110) & (g < 180)),
        ),
    ]:
        mask[:22, :] = mask[414:, :] = False
        mask[33:73, 411:543] = False
        mask[:, :34] = mask[:, 554:] = False
        y, x = np.nonzero(mask)
        col = np.bincount(x, minlength=600)
        # Reject ambiguous vertical stacks. Weight every supported x equally.
        supported = (col > 0) & (col <= 8)
        pos = np.bincount(x, weights=y, minlength=600) / np.maximum(col, 1)
        for hour in range(24):
            ids = np.arange(int(np.ceil(CUT[hour])), int(np.ceil(CUT[hour + 1])))
            ys = pos[ids[supported[ids]]]
            value = (
                round(7.5 + (414 - np.median(ys)) * 0.7 / 393, 4)
                if len(ys) >= 11
                else None
            )
            yield ch, hour, value, len(ys)


def raster(img):
    if img.shape != (449, 600, 3):
        raise ValueError("unrecognized spectrogram")
    # Exact per-image palette indices, with boundaries sampled inside each panel.
    colors = img[35:214, 568].tolist()[::-1]
    unique = list(dict.fromkeys(map(tuple, colors)))
    if len(unique) != 64:
        raise ValueError("unexpected palette")
    lut = np.zeros(1 << 15, np.uint8)

    def pack(c):
        b, g, r = cv2.split(c >> 3)
        return (r.astype(np.uint16) << 10) + (g.astype(np.uint16) << 5) + b

    lut[pack(np.uint8([unique]))] = np.arange(1, 65, dtype=np.uint8)
    for top in (35, 235):
        a = lut[pack(img[top : top + 179, 34:554])]
        # 0 denotes a colour outside the chart scale. Summarize blocks in image space only.
        small = cv2.resize(a, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
        yield (
            small.tobytes(),
            int((a == 1).sum()),
            int((a == 64).sum()),
            int((a == 0).sum()),
        )


def process(path):
    d = OUT / "spectra"
    station = {"Ver": "VER", "Sou": "SOU"}[path.name[:3]]
    rows, images, errors, dates = [], [], Counter(), []
    out = d / path.stem
    with (
        ZipFile(path) as z,
        gzip.GzipFile(str(out) + ".bin.gz", "wb", compresslevel=5, mtime=0) as stream,
    ):
        for name in sorted(z.namelist()):
            if not name.lower().endswith(".png"):
                continue
            m = re.fullmatch(r"[sl](\d{8})(\d{6})(f?)\.png", Path(name).name, re.I)
            payload = z.read(name)
            img = cv2.imdecode(np.frombuffer(payload, np.uint8), cv2.IMREAD_COLOR)
            q = [path.name, name, len(payload), hashlib.sha256(payload).hexdigest()]
            try:
                if not m or m[2] != "000000":
                    raise ValueError("check timestamp")
                day = datetime.strptime(m[1], "%Y%m%d").date().isoformat()
                if day[:4] != path.stem[-4:]:
                    raise ValueError("other year")
                if m[3]:
                    obs = list(traces(img))
                    rows.extend(
                        (station, ch, day, h, v, name, n) for ch, h, v, n in obs
                    )
                    q += ["trace", sum(v is None for _, _, v, _ in obs)]
                else:
                    charts = list(raster(img))
                    dates.append(day)
                    stream.write(b"".join(c[0] for c in charts))
                    q += ["image", "", *[n for c in charts for n in c[1:]]]
            except ValueError as e:
                q += [str(e)]
                errors[str(e)] += 1
            images.append(q)
    assert len(dates) == len(set(dates))
    print(path.name, len(rows), len(images), errors, flush=True)
    return rows, images, dates


def write(path, head, rows):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(head.split())
        writer.writerows(rows)


def main(root):
    (OUT / "spectra").mkdir(exist_ok=True, parents=True)
    paths = sorted(Path(root).glob("*.zip"))
    for p in paths:
        assert (
            hashlib.sha256(p.read_bytes()).hexdigest()
            == json.loads(Path(str(p) + ".json").read_text())["sha256"]
        )
    rows, images, dates = [], [], {}
    with ProcessPoolExecutor(2) as pool:
        for p, (r, i, d) in zip(paths, pool.map(process, paths)):
            rows.extend(r)
            images.extend(i)
            dates[p.stem] = d
    assert len({r[:4] for r in rows}) == len(rows)
    write(OUT / "polar.csv", "station channel date hour hz file columns", rows)
    write(
        OUT / "polar-images.csv",
        "zip image bytes sha256 status unsupportedHours lowNS highNS offScaleNS lowEW highEW offScaleEW",
        images,
    )
    (OUT / "spectra/index.json").write_text(json.dumps(dates))
    print(len(rows), len(images), "distinct images", len({i[3] for i in images}))


if __name__ == "__main__":
    main(sys.argv[1])
