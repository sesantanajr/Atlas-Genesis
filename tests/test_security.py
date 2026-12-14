"""Static guarantees of the cognitive core.

These tests encode safety properties as executable checks:
* the core never imports networking, process-spawning or serialization
  modules that could execute code,
* no dynamic code execution (eval / exec / compile of source) exists,
* no indirect process creation (os.fork/exec/spawn, or standard-library
  helpers that run a command, such as platform.processor),
* ctypes is confined to the read-only memory meter,
* the ACR operator set contains no I/O.
"""
import pathlib
import re
import unittest

from atlas_genesis.representation.operators import BASE_OPERATORS

PKG = pathlib.Path(__file__).resolve().parents[1] / "atlas_genesis"

FORBIDDEN_IMPORTS = ("socket", "urllib", "http", "requests", "subprocess", "multiprocessing",
                     "pickle", "marshal", "shelve", "importlib", "ftplib", "smtplib",
                     "telnetlib", "asyncio", "threading", "webbrowser")
# Built-in eval/exec/compile (re.compile, a method, is fine).
FORBIDDEN_CALLS = (r"(?<![\w.])eval\(", r"(?<![\w.])exec\(", r"(?<![\w.])compile\(", r"os\.system", r"os\.popen",
                   r"__import__")
# Calls that start a process without importing subprocess directly. On Linux and
# macOS, platform.processor() runs `uname -p`, platform.platform() may call it, and
# platform.architecture() may run `file` on the interpreter.
PROCESS_CALLS = (r"\bos\.(?:fork|forkpty|exec\w*|spawn\w*|posix_spawn\w*|startfile)\(",
                 r"\bplatform\.(?:processor|platform|architecture)\(", r"^\s*(?:import|from)\s+pty\b")


class StaticSafetyTests(unittest.TestCase):
    def sources(self):
        return {p: p.read_text(encoding="utf-8") for p in PKG.rglob("*.py")}

    def test_no_network_or_process_imports(self):
        pattern = re.compile(r"^\s*(?:import|from)\s+(%s)\b" % "|".join(FORBIDDEN_IMPORTS),
                             re.MULTILINE)
        for path, src in self.sources().items():
            self.assertIsNone(pattern.search(src), f"forbidden import in {path}")

    def test_no_dynamic_code_execution(self):
        for path, src in self.sources().items():
            for pat in FORBIDDEN_CALLS:
                self.assertIsNone(re.search(pat, src), f"{pat} in {path}")

    def test_no_indirect_process_creation(self):
        for path, src in self.sources().items():
            for pat in PROCESS_CALLS:
                self.assertIsNone(re.search(pat, src, re.MULTILINE), f"{pat} in {path}")

    def test_ctypes_confined_to_meter(self):
        for path, src in self.sources().items():
            if re.search(r"^\s*import ctypes", src, re.MULTILINE):
                self.assertEqual(path.name, "meter.py", path)

    def test_operator_set_has_no_io(self):
        names = {op.name for op in BASE_OPERATORS}
        for bad in ("open", "read", "write", "print", "input", "exec", "eval", "system"):
            self.assertNotIn(bad, names)


if __name__ == "__main__":
    unittest.main()
