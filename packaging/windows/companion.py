"""Bundle the pinned Windows x64 companion dependencies, including their licences.

Runs under the isolated embeddable CPython. Only flat wheels are supported.
The optional network listener is never started during setup.
"""
import hashlib
import io
from pathlib import Path
import sys
import urllib.request
import zipfile


WHEELS = (
    ("18/83/bf4889a36372945397435ab22b9129de03c8c3c6ae5f511fdb160e97797f/"
     "cryptography-51.0.1-cp311-abi3-win_amd64.whl",
     "4cff43c6fde29acf0466adca952a9be5832e08fc4486d2e2bc500578b15c4854"),
    ("a7/06/1c3e01e3ba14c39f6d10bfbac52753b7e22259e38088e5cfe1d704918690/"
     "cffi-2.1.1-cp314-cp314-win_amd64.whl",
     "3222ba5d678f80a030e6afbcc33dc1ae5cb45facabb61cee2c7016b8432fde48"),
    ("b6/ae/315bbeee126a769cbde43cf4908acb4b40408d8bf8bbf334dd7368d8dadf/"
     "pycparser-3.12-py3-none-any.whl",
     "a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e"),
)


def stage(target):
    root = target.resolve(strict=True)
    for asset, digest in WHEELS:
        with urllib.request.urlopen("https://files.pythonhosted.org/packages/" + asset, timeout=60) as response:
            raw = response.read(16 * 1024 * 1024)
        if hashlib.sha256(raw).hexdigest() != digest:
            raise RuntimeError("Unexpected SHA-256 for " + asset)
        with zipfile.ZipFile(io.BytesIO(raw)) as wheel:
            for member in wheel.infolist():
                dest = (root / member.filename).resolve()
                if not dest.is_relative_to(root) or ".data/" in member.filename:
                    raise RuntimeError("Unsupported wheel layout")
                if not member.is_dir():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with dest.open("xb") as writer:
                        writer.write(wheel.read(member))
        print("Staged", asset.split("/")[-1])


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
