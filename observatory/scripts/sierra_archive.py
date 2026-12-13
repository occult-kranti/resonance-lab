"""Verify original CC BY-NC-ND archive. Only provenance and inventory counts are exported."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import time
from zipfile import ZipFile

import httpx
import numpy as np

URL = "https://digibug.ugr.es/bitstream/handle/10481/71563/Npz.zip?sequence=1&isAllowed=y"
SIZE = 3579685616
MD5 = "c8a3b817ad5074ac03efa262129977c4"
SHA256 = "800a37ba9a3bffe0d4111dc6b51135884ceb94a4b5330c52db7cbcecdf2fd9a2"


def obtain(cache):
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / "annual.zip"
    if path.exists():
        return path
    # Append only complete ranges. Re-running resumes a network interruption.
    temp = cache / "annual.zip.partial"
    with temp.open("ab") as dest:
        while dest.tell() < SIZE:
            start = dest.tell()
            end = min(start + 16 * 1024**2, SIZE) - 1
            for trial in range(4):
                try:
                    r = httpx.get(URL,headers={"Range":f"bytes={start}-{end}"},timeout=90,follow_redirects=True)
                    assert r.status_code == 206
                    assert r.headers["content-range"] == f"bytes {start}-{end}/{SIZE}"
                    assert len(r.content) == end - start + 1
                    dest.write(r.content)
                    break
                except (httpx.HTTPError, AssertionError):
                    if trial == 3:
                        raise
                    time.sleep(2**trial)
    with temp.open("rb") as f:
        assert hashlib.file_digest(f,"md5").hexdigest() == MD5
    temp.replace(path)
    return path


def verify(path):
    sha = hashlib.sha256()
    md = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(2**20),b""):
            sha.update(chunk)
            md.update(chunk)
    assert path.stat().st_size == SIZE and sha.hexdigest() == SHA256 and md.hexdigest() == MD5
    count = 0
    with ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith(".npz"):
                continue
            with np.load(io.BytesIO(z.read(name)),allow_pickle=False) as arrays:
                assert len(arrays.files) == 10
                assert len(arrays['arr_9']) == len(arrays['arr_0']) == len(arrays['arr_5'])
                count += 1
    assert count == 96
    record = dict(title="Long Term study of the Schumann Resonance Regular Variations Using the Sierra Nevada station ground-based magnetometers. Data",
                  author="Alfonso Salinas Extremera", doi="10.30827/Digibug.71563", station="SN",
                  instrument="Sierra Nevada magnetometers, NS and EW, Spain, 37°02′N 3°19′W",
                  coverage="March 2013 through February 2017", cadence="10 min, UTC start timestamps",
                  channels="NS and EW fitted spectra and parameters for three modes",
                  license="CC BY-NC-ND 3.0",license_url="https://creativecommons.org/licenses/by-nc-nd/3.0/",
                  retrieved=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).date().isoformat(),
                  url=URL, bytes=SIZE, sha256=SHA256, md5=MD5, monthly_sensor_archives=count,
                  status="Verified archive, 96 member CRCs checked, record array lengths verified. Contents withheld. No extra station added.")
    out = Path(__file__).resolve().parents[1] / "data" / "sierra-archive.json"
    out.write_text(json.dumps(record,indent=2,ensure_ascii=False)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=".cache/station-products")
    verify(obtain(parser.parse_args().cache))
