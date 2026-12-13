"""Download a versioned Zenodo deposit. Verify publisher hashes before parsing."""

import concurrent.futures as cf
import hashlib
import json
import pathlib
import sys
import time
from datetime import datetime, timezone
import requests


def fetch(record, root):
    base = "https://zenodo.org/api/records/" + str(record)
    folder = pathlib.Path(root) / str(record)
    folder.mkdir(parents=True, exist_ok=True)
    meta = folder / "record.json"
    if not meta.exists():
        response = requests.get(base, timeout=40)
        response.raise_for_status()
        assert str(response.json()["id"]) == str(record)
        meta.write_bytes(response.content)
    info = json.loads(meta.read_bytes())

    def file(f):
        target = folder / f["key"]
        assert target.parent == folder

        def verified():
            return (
                target.is_file()
                and target.stat().st_size == f["size"]
                and f["checksum"]
                == "md5:" + hashlib.md5(target.read_bytes()).hexdigest()
            )

        trace = target.with_name(target.name + ".json")
        if verified() and trace.is_file():
            return json.loads(trace.read_bytes())
        reason = ""
        for url in [
            f["links"]["self"],
            f"https://zenodo.org/records/{record}/files/{f['key']}?download=1",
            f"https://zenodo.org/records/{record}/files/{f['key']}",
        ]:
            try:
                res = requests.get(url, timeout=95)
                res.raise_for_status()
                if hashlib.md5(res.content).hexdigest() != f["checksum"][4:]:
                    raise ValueError("invalid checksum")
                target.write_bytes(res.content)
                assert verified()
                reason = ""
                break
            except Exception as exc:
                reason = str(exc)
                time.sleep(2)
        row = dict(
            file=f["key"],
            url=url,
            doi=info["doi"],
            license=info["metadata"].get("license", {}).get("id"),
            bytes=f["size"],
            retrieved=datetime.now(timezone.utc).isoformat(),
            sha256=None if reason else hashlib.sha256(target.read_bytes()).hexdigest(),
            status=reason or "verified",
        )
        trace.write_text(json.dumps(row, indent=2))
        print(record, f["key"], row["status"], flush=True)
        return row

    with cf.ThreadPoolExecutor(3) as pool:
        return list(pool.map(file, info["files"]))


if __name__ == "__main__":
    for r in sys.argv[2:]:
        fetch(r, sys.argv[1])
