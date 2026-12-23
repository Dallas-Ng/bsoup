"""Builds the Blood half of a script in this folder."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def build(package):
    """Compiles `package`, with optimisation, and returns the path of the program."""
    out = ROOT / "build" / package
    out.parent.mkdir(exist_ok=True)
    subprocess.run(["blood", "build", "--release", "--lto", "full", "--opt", "3", f"{package}.main", "-o", out], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    return out
