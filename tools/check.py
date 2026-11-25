"""One-command repository check: base dump hash, then every unit test in tests/ (stdlib unittest)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_rom  # noqa: E402


def main() -> int:
    check_rom.check()
    print("rom ok")
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
                       cwd=ROOT)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
