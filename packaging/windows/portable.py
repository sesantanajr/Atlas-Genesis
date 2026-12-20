"""Stage a new, isolated x64 Studio preview. No installation or network access."""
import argparse
import hashlib
import importlib.metadata
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
RUNTIME_SHA256 = "52b9775fe08eb7344068fb2ea161482cd78fdccbbe921603271cd60aaaec5964"


def copy_optional(target):
    for name in ("cryptography", "cffi", "pycparser"):
        dist = importlib.metadata.distribution(name)
        for f in dist.files or ():
            if ".." in f.parts or "__pycache__" in f.parts or f.is_absolute() or f.suffix == ".pyc":
                continue
            dest = target / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dist.locate_file(f), dest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True, help="python-3.14.11-embed-amd64.zip")
    parser.add_argument("--out", type=Path, required=True, help="new empty destination")
    parser.add_argument("--edition", type=Path)
    parser.add_argument("--companion", action="store_true", help="bundle optional dependencies from the build venv")
    args = parser.parse_args()
    if sys.platform != "win32" or hashlib.sha256(args.runtime.read_bytes()).hexdigest() != RUNTIME_SHA256:
        parser.error("requires Windows and the exact pinned Python archive")
    if args.companion and sys.version_info[:2] != (3, 14):
        parser.error("use a CPython 3.14 x64 environment with the companion extra")
    out = args.out.resolve()
    if out.exists():
        parser.error("use a new destination")
    out.mkdir(parents=True)
    runtime, app = out / "runtime", out / "app"
    with zipfile.ZipFile(args.runtime) as archive:
        archive.extractall(runtime)
    (runtime / "python314._pth").write_text("python314.zip\n.\n..\\app\n", encoding="ascii")
    for pkg in ("atlas_genesis", "atlas_lab", "atlas_desktop", "atlas_research"):
        shutil.copytree(ROOT/pkg, app/pkg, ignore=shutil.ignore_patterns(
            "__pycache__", "*.pyc", "*.sqlite3", "*.db*", "*.dll", "*.dylib", "*.so", "*.log", "research.json"))
    if args.companion:
        copy_optional(app)
    if args.edition:
        shutil.copyfile(args.edition, app/"atlas_genesis/knowledge/ptwiki.sqlite3")
        shutil.copyfile(ROOT/"packaging/offline/CREDITOS.txt", out/"CREDITOS.txt")
    rustc = ["rustc", "--edition", "2021", "-O", "-C", "strip=symbols"]
    if "host: x86_64-pc-windows-gnu" in subprocess.check_output(["rustc", "-vV"], text=True):
        rustc += ["-C", "link-self-contained=yes"]
    subprocess.run([*rustc, "--crate-type=cdylib", ROOT/"native/policy.rs",
                    "-o", app/"atlas_research/atlas_policy.dll"], check=True)
    for artifact in (app/"atlas_research").glob("*atlas_policy.dll.*"):
        artifact.unlink()
    subprocess.run([*rustc, ROOT/"native/launcher.rs", "-o", out/"AtlasStudio.exe"], check=True)
    python = [runtime/"python.exe", "-I", "-B", "-X", "utf8"]
    subprocess.run([*python, "-c", "from atlas_research.policy import load_policy; "
                    "assert load_policy().studio(1, 'teste\\nteste') == [0,1000,0]"], cwd=out, check=True)
    if args.edition:
        subprocess.run([*python, "-c", "from atlas_genesis.knowledge.library import describe, search; "
                        "assert describe()['entries'] > 1000000 and search('fotossintese', direct=True)[0]['exact']"],
                       cwd=out, check=True)
    if args.companion:
        subprocess.run([*python, "-c", "from atlas_lab.private import _fernet; _fernet().generate_key()"],
                       cwd=out, check=True)
    subprocess.run([*python, "-m", "atlas_desktop", "--studio", "--selftest"], cwd=out, check=True)
    subprocess.run([out/"AtlasStudio.exe", "--selftest"], cwd=out, check=True)
    print("Studio ready", out)


if __name__ == "__main__":
    main()
