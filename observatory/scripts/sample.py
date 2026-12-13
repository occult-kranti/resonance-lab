from granada import Ranges
from pathlib import Path
from zipfile import ZipFile
import csv, sys

root = Path(sys.argv[1])
buf = Ranges(root, 6348773)
with ZipFile(buf) as z:
    with open("data/segment.csv", "w") as out:
        w = csv.writer(out)
        w.writerow(["url", "start", "end", "bytes", "sha256", "retrieved"])
        for sensor in "01":
            name = min(
                x
                for x in z.namelist()
                if "sensor_" + sensor + "_150101" in x and x.endswith("_info.txt")
            )
            print(name)
            for x in [name, name[:-9]]:
                payload = z.read(x)
                print(payload[:200], len(payload), flush=True)
                (buf.root / Path(x).name).write_bytes(payload)
        w.writerows(sorted(set(tuple(row) for row in buf.log)))
