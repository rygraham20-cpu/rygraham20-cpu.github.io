"""Deterministic four-worker experiment. Timings exclude fixture generation."""

import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

from shardwitness import audit, plan

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    # Every fourth group is an integration test, the rest are unit tests.
    times = [9, 1, 1, 1] * 5000
    rr = [sum(times[i::4]) for i in range(4)]

    def write(path, indices):
        with path.open("w", encoding="utf8") as out:
            out.write("<testsuite>")
            for i in indices:
                out.write(
                    f'<testcase classname="c{i}" name="check" time="{times[i]}"/>'
                )
            out.write("</testsuite>")
        return path

    baseline = write(root / "baseline.xml", range(len(times)))
    assignment = plan([baseline], 4)
    files = {
        i: write(
            root / f"{i}.xml",
            [int(c[0][1:]) for c in assignment["cases"] if c[-1] == i],
        )
        for i in range(1, 5)
    }
    measurements = []
    for _ in range(5):
        start = perf_counter()
        result = plan([baseline], 4)
        report = audit(result, files)
        measurements.append(perf_counter() - start)
        assert report["ok"] and report["observed"] == 20000
    print(
        json.dumps(
            dict(
                cases=len(times),
                round_robin_peak_s=max(rr),
                planned_peak_s=max(result["loads_us"]) / 1e6,
                median_wall_s=round(median(measurements), 4),
            )
        )
    )
