# Interface and architecture

```mermaid
flowchart LR
  A[Complete JUnit baseline] --> B[Stream and validate]
  B --> C[Group and schedule]
  C --> D[JSON plan]
  D --> E[Trusted runner adapter]
  E --> F[Per-job reports]
  D --> G[Reconcile]
  F --> G
  G --> H[JSON findings and exit status]
```

## Public API

Use pathlib.Path for every file. The functions return ordinary Python objects. Invalid input raises `shardwitness.Invalid`, a ValueError subclass. File access failures raise OSError. The CLI prints JSON to stdout and invalid-input diagnostics to stderr.

- `plan(paths, shards, group="class")` accepts a sequence of 1–512 XML paths from one complete run. Identity is the exact case-sensitive pair (classname, name), including parameter suffixes. Jobs are numbered 1 through 512 at most. A class groups matching classname values regardless of suite. Case mode allows an absent classname and uses an empty string for it. Disallow more workers than groups. Input order is irrelevant.
- `selectors(data, job)` returns sorted (classname, name) tuples. The CLI emits arrays. Use a trusted mapping. Never construct shell commands from raw values.
- `audit(data, reports, limit=50)` accepts a plan dictionary and a mapping of one-based integer job IDs to paths. Missing jobs fail the audit. The limit (0–1000) affects samples only. CLI jobs are written as `1=first.xml`. Supply each ID once.

CLI exit codes are 0 on success, 1 for any audit finding and 2 for malformed or inaccessible input. A baseline records expected test presence and previous skips. Baseline failures are not carried over. Keep runner health checks independent.

## Plan and report contracts

`shardwitness/1` holds group, loads_us in job order and sorted cases. Each case row stores classname, name, duration in microseconds, prior skip boolean and job number. Missing time defaults to one second. Nonnegative decimal seconds with up to seven integer and twelve fractional digits are truncated to microseconds and floored at one microsecond. Summed group times are ordered longest first, then by identity, and assigned to the lightest job, breaking ties by lower ID. The plan is recomputed for validation. This detects internal inconsistencies, not deliberate replacement. Protect it in CI.

`shardwitness-audit/1` contains ok, expected and observed occurrence totals, counts, samples and actual_us (null for absent jobs). Samples include kind, job, test and related_job. Missing means globally absent. Misplaced means observed on a different worker with related_job giving the assigned worker. Duplicate counts every occurrence beyond the first with related_job giving the first worker. Unexpected means absent from baseline. New_skip, failure and error describe observed results. Missing_job counts absent worker reports. A single occurrence may produce multiple findings. Zero-count categories are omitted. Consumers should tolerate additional fields. Version 0.x may introduce new formats with migration notes.

## Troubleshooting

- Duplicate identities often mean a retry or multiple environments were merged. Split them or give parameterized cases stable unique IDs. Do not silently drop duplicates.
- For unsupported outcomes, export conventional JUnit XML. The parser recognizes testsuite or testsuites roots, testcase children, optional time, and direct failure, error or skipped elements. It ignores suite counters and log content. Multiple outcomes, retry elements, unsupported status/result attributes, DTDs, empty XML and unsupported layouts are errors. Keep test names private if they encode user data.
- One large fixture group can dominate. Review fixture independence before switching to case mode. Time is an estimate, not a guarantee of optimal scheduling.

Limits include 32 MiB per XML or JSON input, 64 nesting levels, 100,000 baseline and observed occurrences each, 2,048 characters per identity component and an aggregate identity budget (24 million encoded JSON characters in a plan, 24 million raw characters during audit). XML is streamed and case identities are retained. Scheduling and validation take O(n log n) time and O(n) storage for n cases, plus XML reading. CI needs enough artifact retention to transfer the plan and all reports.
