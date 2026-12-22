"""Run the regression suite, then record verified milestones."""

import sys
import pytest
import io
import contextlib
from pathlib import Path

phase = int(sys.argv[1])
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    code = pytest.main(["-q"])
print(buf.getvalue())
if code:
    sys.exit(code)
if len(sys.argv) > 2:
    name, features, files, limitations, next_phase = sys.argv[2:]
    progress = Path("docs/PROGRESS.md")
    p = progress.read_text(encoding="utf8").replace(
        "- [ ] " + name + "\n", "- [x] " + name + "\n"
    )
    progress.write_text(
        p
        + f"""
## PHASE COMPLETED · {phase} · {name}

- Features implemented — {features}
- Files created or modified — {files}
- Tests executed — cumulative pytest and phase smoke checks
- Tests passed and measured results — {buf.getvalue().strip().splitlines()[-1]}
- Tests failed — 0 at checkpoint
- Known limitations — {limitations}
- Manual actions required — see MANUAL_TASKS.md for optional inputs
- How to run and verify — `python scripts/check.py {phase}` runs the current cumulative suite. See TEST_REPORT.md for additional checks.
- Next phase — {next_phase}
""",
        encoding="utf8",
    )
