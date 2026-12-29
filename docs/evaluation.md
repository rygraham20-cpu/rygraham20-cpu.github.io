# Evidence and roadmap

Run `python examples/benchmark.py` in the installed source directory. It creates 20,000 one-case classes in a repeating 9, 1, 1, 1 second pattern. A four-worker input-order round robin places every expensive test on one worker. Longest-processing-time first balances the same durations. Fixture generation is outside the timer. Five local repetitions measure XML parsing, planning, validation and reconciliation of four outputs including the reference inventory. Synthetic data isolates scheduling effects and deliberately exposes a bad input order. Shuffling or equal times may erase the benefit.

On Linux x86-64, Python 3.12.14, the recorded median was 0.6175 s. Modeled peak fell from 45,000 to 15,000 seconds. This is not a measured reduction in CI runtime. No third-party performance or adoption claim is implied.

Seventeen unit tests include 100 seeded randomized cases comparing counts to a Counter-based oracle, plus invalid durations, Unicode, duplicate identities, missing workers, unsupported statuses, malformed XML, budget limits and CLI tests. The two-job pytest demo provides additional integration coverage.

## Roadmap

1. Beginner task — add an example for a trusted single-worker retry policy. Show both XML files, the expected duplicate finding and why keeping first-attempt evidence matters. Leave exit semantics unchanged.
2. Explore user-requested adapters for other runners with anonymized fixtures and explicit identity mapping.
3. Evaluate fixture setup cost estimates on volunteered timing data before changing scheduling policy. Preserve version 1 identity and assignment semantics.
