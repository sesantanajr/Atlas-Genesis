"""Build and test the local Rust library without downloading any crates."""
import pathlib
import shutil
import subprocess
import sys
import tempfile

root = pathlib.Path(__file__).resolve().parents[1]
name = {"win32": "atlas_policy.dll", "darwin": "libatlas_policy.dylib"}.get(sys.platform, "libatlas_policy.so")
target = root / "atlas_research" / name
rustc = ["rustc", "--edition", "2021"]
if "host: x86_64-pc-windows-gnu" in subprocess.check_output(["rustc", "-vV"], text=True):
    rustc.extend(["-C", "link-self-contained=yes"])
with tempfile.TemporaryDirectory() as folder:
    exe = pathlib.Path(folder) / ("tests.exe" if sys.platform == "win32" else "tests")
    source = root / "native" / "policy.rs"
    subprocess.run([*rustc, "--test", source, "-o", exe], check=True)
    subprocess.run([exe], check=True)
    lib = pathlib.Path(folder) / name
    subprocess.run([*rustc, "-O", "--crate-type", "cdylib", source, "-o", lib], check=True)
    shutil.copyfile(lib, target)
print(target)
