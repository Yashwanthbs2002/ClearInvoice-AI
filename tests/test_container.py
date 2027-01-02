import sys
import time
from pathlib import Path

from scripts.start_container import run_together


def test_one_stopped_program_stops_the_other():
    short = [sys.executable, "-c", "raise SystemExit(3)"]
    long = [sys.executable, "-c", "import time; time.sleep(60)"]
    start = time.monotonic()
    assert run_together([long, short], pause=0.1) == 3
    assert time.monotonic() - start < 20


def test_passwords_stay_out_of_the_image():
    ignored = Path(".dockerignore").read_text(encoding="utf-8").splitlines()
    assert {".env", ".git", "data/private"} <= set(ignored)
