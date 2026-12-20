"""Build the small, public fallback for clients without access to the GitHub API."""
import hashlib
import json
import re
import sys
from pathlib import Path


def create(folder, tag):
    if not re.fullmatch(r"v(?:0|[1-9][0-9]{0,3})(?:\.(?:0|[1-9][0-9]{0,3})){2}", tag):
        raise ValueError("Expected a stable release tag")
    prefix = f"https://github.com/sesantanajr/Atlas-Genesis/releases/download/{tag}/"
    sums = "SHA256SUMS.txt"
    checksums = (folder / sums).read_text("utf-8-sig").splitlines()
    assets = []
    for locale in ("pt-BR", "en-US"):
        name = f"AtlasGenesis-{tag[1:]}-x64-{locale}.msi"
        path = folder / name
        h = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1048576), b""):
                h.update(block)
        if checksums.count(f"{h.hexdigest()}  {name}") != 1 or len(checksums) != 2:
            raise ValueError(f"Unexpected checksum for {name}")
        assets.append({"name": name, "size": path.stat().st_size, "digest": "sha256:" + h.hexdigest(),
                       "browser_download_url": prefix + name})
    assets.append({"name": sums, "browser_download_url": prefix + sums})
    return {"tag_name": tag, "prerelease": False, "draft": False, "assets": assets}


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    result = create(directory, sys.argv[2])
    (directory / "atlas-update.json").write_text(json.dumps(result, indent=2) + "\n", "utf-8")
