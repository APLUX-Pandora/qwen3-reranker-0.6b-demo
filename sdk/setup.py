"""Adds the prebuilt native library (lib/) and its notices to the package; everything else is in pyproject.toml."""
import shutil
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py

HERE = Path(__file__).resolve().parent
PACKAGE = "pandora_qwen3_reranker_0_6b"
DSP_SKELS = (
    "libggml-htp-v73.so",
    "libggml-htp-v75.so",
    "libggml-htp-v79.so",
    "libggml-htp-v81.so",
    "libggml-htp-v85.so",
)


class BuildWithLibrary(build_py):
    def run(self):
        super().run()
        if not (HERE / "lib" / "libpandora_reranker.so").is_file():
            raise SystemExit("sdk/lib/libpandora_reranker.so is missing")
        pnpu_dir = HERE / "lib/pnpu"
        for skel in DSP_SKELS:
            if not (pnpu_dir / skel).is_file():
                raise SystemExit(f"sdk/lib/pnpu/{skel} is missing")
        target = Path(self.build_lib) / PACKAGE / "lib"
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(HERE / "lib", target)
        notices = Path(self.build_lib) / PACKAGE / "LICENSES"
        shutil.rmtree(notices, ignore_errors=True)
        shutil.copytree(HERE / "LICENSES", notices)
        shutil.copy2(HERE / "NOTICE", Path(self.build_lib) / PACKAGE / "NOTICE")


setup(cmdclass={"build_py": BuildWithLibrary})
