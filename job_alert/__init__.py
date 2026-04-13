import sys
from pathlib import Path

# Ensure the vendored JobSpy is used instead of any pip-installed version
_vendor = str(Path(__file__).parent.parent / "vendor" / "JobSpy")
if _vendor not in sys.path:
    sys.path.insert(0, _vendor)
