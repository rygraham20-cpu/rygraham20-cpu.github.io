"""Demonstrate two pytest jobs from a trusted, local two-class suite."""

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from shardwitness import audit, plan, selectors

root = Path(__file__).resolve().parent


def run(xml, *targets):
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "no:cacheprovider",
            "--junitxml",
            str(xml),
            *targets,
        ],
        cwd=root,
        check=True,
    )


with TemporaryDirectory() as folder:
    base = Path(folder) / "base.xml"
    run(base, "test_store.py")
    schedule = plan([base], 2)
    # Fixed mapping to trusted targets. Do not pass arbitrary XML text to shells.
    classes = {
        "TestCart": "test_store.py::TestCart",
        "TestInvoice": "test_store.py::TestInvoice",
    }
    observed = {}
    for job in (1, 2):
        names = {cls.split(".")[-1] for cls, _ in selectors(schedule, job)}
        observed[job] = Path(folder) / f"{job}.xml"
        run(observed[job], *(classes[name] for name in sorted(names)))
    result = audit(schedule, observed)
    print(result)
    assert result["ok"] and result["observed"] == 4
