"""Verify daily image geometry against audited reference PNGs, independently of the palette reader."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile
from PIL import Image

# Manually read SOU 2020-07-03 and VER 2019-07-07. Each shows 00:00:00–24:00:00 UT,
# 144 ten-minute blocks and the same tick positions. Hash only static labels.
def audit(path):
    station = "SOU" if path.stem.startswith("Sou") else "VER"
    heading = ((292, 0, 404, 14), "0ebd0b52156a") if station == "SOU" else ((281, 0, 394, 14), "22b5c808db12")
    templates = [heading, ((0, 32, 32, 218), "e29ff36d330d"),
                 ((32, 416, 570, 436), "2a92b6032608"), ((0, 16, 550, 31), "1c10941461ca")]
    rows = []
    with ZipFile(path) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".png") or name.endswith("f.png"):
                continue
            stamp = datetime.strptime(Path(name).stem[1:], "%Y%m%d%H%M%S")
            image = Image.open(BytesIO(archive.read(name))).convert("RGB")
            flags = tuple(hashlib.sha256(image.crop(box).tobytes()).hexdigest()[:12] == signature
                          for box, signature in templates)
            rows.append((station, str(stamp.date()), flags))
    return rows


def main(root):
    exclusions = {"SOU": [], "VER": []}
    counts = Counter()
    paths = sorted(root.glob("*.zip"))
    if len(paths) != 27:
        raise ValueError("Need 27 year archives")
    with ProcessPoolExecutor(3) as pool:
        for rows in pool.map(audit, paths):
            for station, day, flags in rows:
                counts[station, flags] += 1
                if not all(flags):
                    exclusions[station].append(day)
    for st, values in exclusions.items():
        exclusions[st] = sorted(set(values))
    print(counts)
    dates = Path("data/dates.json")
    if dates.exists():
        available = json.loads(dates.read_text())
        for st, days in exclusions.items():
            print(st, len(days), "excluded,", len(set(days).intersection(available[st])), "in trace dates")
    Path("data/spectrum-exclusions.json").write_text(json.dumps(exclusions, indent=2)+"\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
