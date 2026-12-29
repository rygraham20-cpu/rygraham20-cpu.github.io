import contextlib
import io
import json
import random
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from shardwitness import Invalid, audit, plan, selectors
from shardwitness.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


class Shards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = plan([EX / "baseline.xml"], 2)

    def xml(self, text, name="run"):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def cases(self, rows, name="run"):
        return self.xml(
            "<testsuite>"
            + "".join(
                f'<testcase classname="C" name="t{i}" time="{time}">{body}</testcase>'
                for i, time, body in rows
            )
            + "</testsuite>",
            name,
        )

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = main([str(arg) for arg in args])
        return status, out.getvalue(), err.getvalue()

    def test_balance_and_group(self):
        self.assertEqual(self.base["loads_us"], [9000000] * 2)
        self.assertEqual(
            selectors(self.base, 1), [("billing", "charge"), ("billing", "refund")]
        )

    def test_equal_counts_hide_duplicates(self):
        result = audit(self.base, {1: EX / "job1.xml", 2: EX / "repeated.xml"})
        self.assertEqual(result["observed"], result["expected"])
        self.assertEqual(result["counts"], {"duplicate": 1, "missing": 1})

    def test_missing_job(self):
        self.assertEqual(
            audit(self.base, {1: EX / "job1.xml"})["counts"],
            {"missing_job": 1, "missing": 3},
        )

    def test_wrong_job(self):
        self.assertEqual(
            audit(self.base, {2: EX / "job1.xml", 1: EX / "job2.xml"})["counts"],
            {"misplaced": 5},
        )

    def test_duplicate_baseline(self):
        with self.assertRaises(Invalid):
            plan([EX / "job1.xml"] * 2, 1)

    def test_determinism(self):
        self.assertEqual(plan([EX / "job2.xml", EX / "job1.xml"], 2), self.base)

    def test_outcomes(self):
        path = self.cases([(0, 1, "<skipped/>"), (1, 1, ""), (2, 1, ""), (3, 1, "")])
        baseline = plan([path], 1)
        self.cases(
            [
                (0, 1, "<skipped/>"),
                (1, 1, "<skipped/>"),
                (2, 1, "<error/>"),
                (3, 1, "<failure>secret</failure>"),
                (4, 1, ""),
            ]
        )
        result = audit(baseline, {1: path}, limit=0)
        self.assertEqual(result["samples"], [])
        self.assertEqual(
            result["counts"], {"new_skip": 1, "error": 1, "failure": 1, "unexpected": 1}
        )
        self.assertNotIn("secret", str(result))

    def test_namespaces(self):
        f = self.xml(
            '<x:testsuites xmlns:x="urn:x"><x:testsuite><x:testcase name="café &amp; 水" time="0.0000001"/></x:testsuite></x:testsuites>'
        )
        with self.assertRaises(Invalid):
            plan([f], 1)
        self.assertEqual(
            plan([f], 1, "case")["cases"][0], ["", "café & 水", 1, False, 1]
        )

    def test_malformed(self):
        for text in (
            "",
            "not xml",
            "<testsuite/>",
            "<html/>",
            "<testsuite><testcase/></testsuite>",
            '<!DOCTYPE x><testsuite><testcase name="x"/></testsuite>',
            '<testsuite><testcase name="x"><rerunError/></testcase></testsuite>',
            '<testsuite><testcase name="x"><failure/><skipped/></testcase></testsuite>',
            "<testsuite>" * 66 + "</testsuite>" * 66,
            "<testsuite><error/></testsuite>",
        ):
            with self.subTest(text=text), self.assertRaises(Invalid):
                plan([self.xml(text)], 1, "case")

    def test_invalid_durations(self):
        for time in ("-2", "nan", "1e300", "Infinity", "1,2"):
            with self.assertRaises(Invalid):
                plan([self.cases([(0, time, "")])], 1)

    def test_resource_limits(self):
        with patch("shardwitness.report.MAX_BYTES", 20), self.assertRaises(Invalid):
            plan([EX / "baseline.xml"], 1)
        with patch("shardwitness.report.MAX_CASES", 1), self.assertRaises(Invalid):
            plan([EX / "baseline.xml"], 1)

    def test_corrupt_assignment(self):
        self.base["cases"][0][-1] = 2
        with self.assertRaises(Invalid):
            audit(self.base, {})

    def test_bad_options(self):
        for n in [0, -1, 513, True, 4]:
            with self.assertRaises(Invalid):
                plan([EX / "baseline.xml"], n)
        for spec in ({0: EX / "job1.xml"}, {3: EX / "job1.xml"}):
            with self.assertRaises(Invalid):
                audit(self.base, spec)
        with self.assertRaises(Invalid):
            selectors(self.base, 9)

    def test_cli(self):
        status, out, _ = self.cli("plan", "--shards", 2, EX / "baseline.xml")
        self.assertEqual(status, 0)
        file = self.xml(out, "plan.json")
        self.assertEqual(
            json.loads(self.cli("selectors", file, 1)[1]),
            [["billing", "charge"], ["billing", "refund"]],
        )
        a = "1=" + str(EX / "job1.xml")
        b = "2=" + str(EX / "job2.xml")
        self.assertEqual(self.cli("audit", file, a, b)[0], 0)
        self.assertEqual(self.cli("audit", file, a)[0], 1)
        self.assertEqual(self.cli("audit", file, a, a)[0], 2)
        self.assertEqual(self.cli("audit", file, "2=missing")[0], 2)
        for raw in ("[]", '{"x":1,"x":1}', "not json", '{"loads_us":[],"cases":[]}'):
            self.assertEqual(self.cli("audit", self.xml(raw))[0], 2)

    def test_random_reference(self):
        rng = random.Random(91)
        for _ in range(100):
            n = rng.randint(4, 50)
            weights = [rng.randint(1, 23) for _ in range(n)]
            f = self.cases([(i, t, "") for i, t in enumerate(weights)])
            p = plan([f], 3, "case")
            expected = sorted(("C", f"t{i}") for i in range(n))
            self.assertEqual(
                sorted(k for i in (1, 2, 3) for k in selectors(p, i)), expected
            )
            self.assertEqual(sum(p["loads_us"]), sum(weights) * 1000000)
            self.assertLessEqual(
                max(p["loads_us"]) - min(p["loads_us"]), max(weights) * 1000000
            )
            jobs = {
                i: [rng.randrange(n + 3) for _ in range(rng.randint(1, n))]
                for i in (1, 2, 3)
            }
            actual = Counter(x for group in jobs.values() for x in group)
            files = {
                i: self.cases([(x, 1, "") for x in group], str(i))
                for i, group in jobs.items()
            }
            counts = Counter(audit(p, files)["counts"])
            self.assertEqual(counts["missing"], len(set(range(n)) - actual.keys()))
            self.assertEqual(counts["duplicate"], sum(actual.values()) - len(actual))
            self.assertEqual(
                counts["unexpected"], sum(v for k, v in actual.items() if k >= n)
            )

    def test_disabled_status_cannot_pass(self):
        for attr in ('status="notrun"', 'result="skipped"', 'status="failure"'):
            f = self.xml(
                f'<testsuite><testcase classname="billing" name="charge" {attr}/></testsuite>'
            )
            with self.assertRaises(Invalid):
                audit(self.base, {1: f})

    def test_short_job_and_error_exit(self):
        p = self.xml(json.dumps(self.base))
        status, out, _ = self.cli("audit", p, "--limit", "0")
        self.assertEqual(status, 1)
        self.assertNotIn("billing", out)
        self.assertEqual(json.loads(out)["counts"]["missing_job"], 2)
