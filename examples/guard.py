"""A count-only check misses the repeated test. Run after installation."""

from pathlib import Path

from shardwitness import audit, plan, selectors

here = Path(__file__).parent
schedule = plan([here / "baseline.xml"], 2)
assert schedule["loads_us"] == [9000000, 9000000]
print("Job 1 selectors", selectors(schedule, 1))
for name in ("job2", "repeated"):
    result = audit(schedule, {1: here / "job1.xml", 2: here / (name + ".xml")})
    assert result["expected"] == result["observed"] == 5
    print(name, result["counts"])
    assert result["counts"] == (
        {} if name == "job2" else {"duplicate": 1, "missing": 1}
    )
