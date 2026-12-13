"""Range-verified central directory and optional checked members, no 107 GB local mirror."""

import csv, io, zipfile, requests, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone


class Ranges(io.RawIOBase):
    def __init__(self, root, n):
        self.root = root / str(n)
        self.root.mkdir(parents=True, exist_ok=True)
        record = requests.get(
            "https://zenodo.org/api/records/" + str(n), timeout=40
        ).json()
        self.entry = record["files"][0]
        self.end = self.entry["size"]
        self.url = self.entry["links"]["self"]
        self.pos = 0
        self.log = []

    def seekable(self):
        return True

    def seek(self, off, whence=0):
        self.pos = [0, self.pos, self.end][whence] + off
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        lo, hi = self.pos, min(self.end, self.pos + n if n != -1 else self.end)
        if hi <= lo:
            return b""
        assert hi - lo < 30000000
        # coalesce reads around directory and local header
        if lo >= self.end - 8_000_000:
            bounds = (self.end - 8_000_000, self.end)
        else:
            bounds = (lo, hi)
        a, b = bounds
        cache = self.root / f"{a}-{b}"
        if not cache.exists():
            with requests.get(
                self.url,
                headers={"Range": f"bytes={a}-{b - 1}"},
                stream=True,
                timeout=80,
            ) as r:
                if (
                    r.status_code != 206
                    or r.headers.get("content-range") != f"bytes {a}-{b - 1}/{self.end}"
                ):
                    raise IOError((r.status_code, r.headers.get("content-range")))
                assert len(r.content) == b - a
                cache.write_bytes(r.content)
        payload = cache.read_bytes()
        self.log.append(
            [
                self.url,
                a,
                b,
                len(payload),
                hashlib.sha256(payload).hexdigest(),
                datetime.fromtimestamp(cache.stat().st_mtime, timezone.utc).isoformat(),
            ]
        )
        self.pos = hi
        return payload[lo - a : hi - a]


if __name__ == "__main__":
    with open("data/granada.csv", "w") as out, open("data/ranges.csv", "w") as details:
        w = csv.writer(out)
        w.writerow(["record", "file", "size", "crc32"])
        d = csv.writer(details)
        d.writerow(["url", "start", "end", "bytes", "sha256", "retrieved"])
        for n in [6348930, 6348691, 6348773, 6348838]:
            buf = Ranges(Path(sys.argv[1]), n)
            try:
                with zipfile.ZipFile(buf) as z:
                    print(n, len(z.infolist()), z.namelist()[:4], flush=True)
                    w.writerows(
                        [n, f.filename, f.file_size, hex(f.CRC)]
                        for f in z.infolist()
                        if not f.is_dir()
                    )
            except Exception as exc:
                print(n, exc, flush=True)
            d.writerows(buf.log[:1])
