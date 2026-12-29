"""Create deterministic source archives and wheels from a clean trusted tree."""

import gzip
import hashlib
import os
import subprocess
import sys
import tarfile
from pathlib import Path

epoch = 1704067200
os.environ["SOURCE_DATE_EPOCH"] = str(epoch)
os.environ["PYTHONHASHSEED"] = "0"
dist = Path("dist")
if dist.exists() and any(dist.iterdir()):
    raise SystemExit("Use a clean checkout with an empty dist directory")
subprocess.run([sys.executable, "-m", "build", "--no-isolation"], check=True)
(archive,) = dist.glob("*.tar.gz")
(wheel,) = dist.glob("*.whl")
# setuptools normalizes wheel time, but tar and gzip have separate metadata.
normalized = archive.with_suffix(".tmp")
with (
    tarfile.open(archive, "r:gz") as src,
    normalized.open("wb") as raw,
    gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=epoch) as gz,
    tarfile.open(mode="w|", fileobj=gz) as out,
):
    for item in sorted(src, key=lambda f: f.name):
        if not (item.isfile() or item.isdir()):
            raise SystemExit("unexpected source entry")
        item.uid = item.gid = 0
        item.uname = item.gname = ""
        item.mtime = epoch
        item.pax_headers = {}
        item.mode = 0o755 if item.isdir() else 0o644
        out.addfile(item, src.extractfile(item) if item.isfile() else None)
normalized.replace(archive)
(dist / "SHA256SUMS").write_text(
    "".join(
        hashlib.sha256(file.read_bytes()).hexdigest() + "  " + file.name + "\n"
        for file in [wheel, archive]
    ),
    encoding="ascii",
)
