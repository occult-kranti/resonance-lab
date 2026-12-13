"""Verify the prior snapshot and update a Pages manifest after a reviewed overlay."""

from pathlib import Path
import hashlib, json, sys
from datetime import datetime, timezone


def sha(p):
    return hashlib.file_digest(p.open("rb"), "sha256").hexdigest()


def listing(path):
    for p in sorted(path.rglob("*")):
        if (
            ".git" in p.parts
            or "__pycache__" in p.parts
            or ".pytest_cache" in p.parts
            or ".ruff_cache" in p.parts
        ):
            continue
        if p.is_symlink():
            raise ValueError("no symlinks in publication")
        if p.is_file() and p != path / "publication.json":
            yield dict(
                path=str(p.relative_to(path)), bytes=p.stat().st_size, sha256=sha(p)
            )


def verify(root, update):
    manifest = root / "publication.json"
    meta = json.loads(manifest.read_text())
    original = {r["path"]: r for r in meta["artifactFiles"]}
    files = list(listing(root))
    now = {r["path"]: r for r in files}
    diff = {
        name for name in set(now) | set(original) if original.get(name) != now.get(name)
    }
    print(
        len(files),
        "files,",
        sum(r["bytes"] for r in files),
        "bytes and",
        len(diff),
        "changes",
    )
    if not update:
        assert not diff, sorted(diff)[:10]
        return
    old = {k for k in diff if not k.startswith("observatory/")}
    assert old <= {"data/dashboard-release.json", "index.html"}, sorted(old)[:20]
    assert all(k in now for k in original)
    assert "observatory/index.html" in now
    assert (
        len(
            [
                x
                for x in now
                if x.startswith("observatory/reports/") and x.endswith(".md")
            ]
        )
        == 30
    )
    meta.update(
        generatedAt=datetime.now(timezone.utc).isoformat(),
        files=len(files),
        totalBytes=sum(r["bytes"] for r in files),
        artifactFiles=files,
        observatory=dict(
            path="observatory/",
            baseRevision="934d00b09ba1998ff474adfc37606b05dc3d5b2b",
            overlayScript="observatory/scripts/integrity.py",
        ),
        publicationRevisionNote="Added the Schumann Resonance Research Observatory and workbench navigation. Original packager metadata describes the base snapshot.",
    )
    manifest.write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--update" in sys.argv)
