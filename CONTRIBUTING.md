# Contributing to ShardWitness

Use a fresh clone of the project source, Python 3.11+ and an isolated environment. From the source root, run the following in the activated environment.

```sh
python -m pip install . pytest ruff==0.17.8 mypy==2.5.0 coverage
python -m unittest discover -v
python -m coverage run --source=shardwitness -m unittest discover
python -m coverage report
ruff check shardwitness examples tests
ruff format --check shardwitness examples tests
mypy --strict shardwitness
python examples/guard.py
python examples/pytest_jobs.py
```

Start with the smallest invented input that demonstrates the problem. Add the failing case and a focused fix. Explain any change in output, performance or assumptions. Include operating system and interpreter version in bug reports. Read CODE_OF_CONDUCT.md and SECURITY.md. Only contribute material you can license under MIT. Review and disclose AI-assisted work.

## Release checklist

Review dependency alerts, tests, package contents and documentation. Change the project version and changelog together. On Linux with Python 3.12 install build==1.6.1, setuptools==84.2.1, wheel==0.48.0 and twine. Run `python tools/build_release.py` in a clean checkout with no previous dist files. Repeat in another fresh directory and compare SHA256SUMS. Run `twine check --strict dist/*.whl dist/*.tar.gz` and test both installs. For an approved release push the reviewed commit under the tag `shardwitness-vX.Y.Z`. The tag workflow tests before creating a GitHub release. Re-download and check artifacts, run the guide outside the checkout and post limitations. Review monthly dependency updates manually. Never replace a published archive.
