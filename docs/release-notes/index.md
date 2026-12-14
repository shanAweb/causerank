# Release notes

What changed in each release. What comes next is on the [roadmap](roadmap.md).

## 0.3.0

**CauseRank is now Rhizalo:** `pip install rhizalo`, `import rhizalo as rz`, and the `rhizalo`
command. CauseRank is also the name of a published root-cause method for database systems (Lu
et al., CCGrid 2022) that this library does not implement, so the name suggested a connection
that does not exist. Rhizalo, from Greek *rhiza*, root, names nothing else. Nothing else
changed: the engine, Explain, Guard and the simulator are the same code, and every benchmark
number is the same on a fresh run of the held-out seeds.

- The report and Guard JSON say `"format": "rhizalo.report"` and `"rhizalo.guard"`, and
  incident folders written by the simulator say `"source": "rhizalo.sim"` in `meta.json`.
  Files with the old names still load.
- The docs moved to <https://shanaweb.github.io/rhizalo/> and the code to
  <https://github.com/shanAweb/rhizalo>.

## 0.2.0

**Tracehound is now CauseRank:** `pip install causerank`, `import causerank as cr`, and the
`causerank` command. The new name says what the library does, ranks the likely cause of an
incident, and avoids confusion with an unrelated project called tracehound. Nothing else
changed: the engine, Explain, Guard and the simulator are the same code, and every benchmark
number is the same on a fresh run of the held-out seeds.

- The report and Guard JSON say `"format": "causerank.report"` and `"causerank.guard"`, and
  incident folders written by the simulator say `"source": "causerank.sim"` in `meta.json`.
  Files with the old names still load.
- The docs moved to `shanaweb.github.io/causerank` and the code to
  `github.com/shanAweb/causerank`; since 0.3.0 both are under `rhizalo`.
- Earlier entries below use the old name, as released.

## 0.1.0

The first stable release. On held-out simulated incidents with every realism effect on,
Explain ranks the cause first in 156 of 160 and in the top 3 in 157, and Guard catches 198 of
200 regressions with no false positive in 200 clean runs: every v0 target is passed with its
whole 95% interval ([accuracy](../explanation/accuracy.md)). These are measurements on the
built-in simulator, not yet on telemetry from real systems.

- **Install with `pip install tracehound`:** `--pre` is no longer needed.
- **Removed the `ml` and `pandas` extras.** They installed scikit-learn and pandas, which no
  Tracehound code uses: the DataFrame helpers and scikit-learn detectors that the getting
  started page mentioned were never built.
- **Clock skew: calls are now aligned with their sibling calls.** A service that calls several
  others gets its exact self time back: calls made one after another no longer overlap on its
  clock, and calls made together start together. On dev runs with clocks 10 to 100 ms apart,
  spans with self time off by more than 0.01 ms fell from 32,600-35,600 to 2-10 of about 165,000
  (calls in turn), and from 7,600-10,700 to 74-84 (parallel calls).
- **Guard under clock skew** (held-out test seeds): false positives 3 -> 0 of 200, regressions
  caught 182 -> 200 of 200. checkout's regressions, which skew hid, are caught: 18 of 18 (was 0).
- **Every realism effect on, test seeds:** Guard's first test-seed run catches 198 of 200
  regressions with 0 of 200 false positives. Explain ranks the cause first in 156 of 160 (was
  155) and in the top 3 in 157 (was 156).
- **Where failures began** is now counted the same with clock skew as without it (one test
  incident: 238 of 315 failed requests began at the cause, as without skew; before, 234).
- New setting: `MIN_CALLS` in `tracehound.graph.siblings` (see [settings](../reference/settings.md)).
- **Every benchmark number in the README and the docs is now generated.** The benchmark suite
  (`python -m tracehound.bench.suite`) runs the 26 benchmark runs behind them on held-out test
  seeds and writes `results.json`; the pages are filled in from it, and CI fails if a page and
  the file disagree. Sentences that interpret the numbers are checked against them too. The
  file records a fingerprint of the code that wrote it: CI warns when the code has changed
  since, and a release fails. A scoreboard compares the headline numbers with the targets, and
  README badges show three of them. Rerunning the test seeds on the same code reproduced every
  published Explain, Detect and Guard number exactly.
- **Corrections found while generating them:** the realism page said 4 incidents were never
  flagged with every effect on (3 are, plus 1 ranked third) and still listed a clock-skew
  limitation that sibling alignment fixed; 200 clean Guard runs show a false-positive rate
  under 0.05 with up to 3 false positives, not 2; with one untraced service checkout had the
  most Guard misses (4 of 18), not cart (3 of 21); and Explain uses 160 incidents per setting,
  not about 300.
- **Engine time is now measured on a cloud server** (one core of a Linux x86-64 container) by a
  new benchmark, `python -m tracehound.bench.timing`: 87 ms per incident of about 16,000 spans,
  54 ms per 10,000. The earlier 68 ms and 42 ms were measured on a laptop with a faster core. On
  that laptop, sibling alignment left the engine's time within run-to-run noise.
- **Benchmark output:** Explain runs list the healthy runs that got a hypothesis and every miss;
  Detect runs list their false alarms and misses. Each benchmark module has a `benchmark()`
  function that the suite calls.

## 0.1.0a3 (pre-release)

- **Tutorial:** *10 minutes to Tracehound*, a guided tour with the simulator.
- **How-to guides:** convert OpenTelemetry traces and Prometheus metrics (a complete, tested
  script), choose the recording window, fix format errors, investigate an incident and each
  verdict, use the report in scripts and jq, tune detection, run Guard in GitHub Actions, record
  baseline runs, investigate a Guard failure, test Tracehound on a model of your system,
  reproduce the benchmarks; and a troubleshooting and FAQ page.
- **Documentation reorganized** into getting started, user guide, reference, how it works and
  release notes, in a light theme, with a landing page. Old addresses redirect to the new pages.
- **New reference pages:** the Guard result JSON, every field of the Explain report JSON, every
  setting with its default, and a glossary. **New:** a known-limitations page.
- **API reference** split into pages, with NumPy-style docstrings for the public functions and
  classes.
- **Every example in the docs runs in CI**, and its printed output is checked; the conversion
  script is checked by converting exports of a simulated incident back, byte for byte.
- No change to the engine, Explain or Guard: results are identical to 0.1.0a1.

## 0.1.0a2 (pre-release)

- **Documentation site** (now <https://shanaweb.github.io/rhizalo/>): getting started, user
  guides, how it works, accuracy, and an API reference generated from the docstrings.
- **A shorter README**, which is also the PyPI page: what Tracehound does, how to install and try
  it, and links to these docs. Development notes moved to `CONTRIBUTING.md` on GitHub.
- No change to the engine, Explain or Guard: results are identical to 0.1.0a1.

## 0.1.0a1 (pre-release)

The first release on PyPI.

- **Explain** (`tracehound.explain`, `tracehound explain`): ranks the most likely root cause of an
  incident with its evidence, says whether the recording shows an incident at all, and writes a
  deterministic text and JSON report.
- **Guard** (`tracehound.guard`, `tracehound guard`): tells whether a load test of new code is
  measurably worse than at least 3 baseline runs, and which service to blame.
- **`tracehound demo`**: simulates an incident, explains it, and checks the answer.
- **The simulator** (`tracehound.sim`): an 8-service shop with planted faults and realism
  settings (clock skew, parallel calls, untraced services, queueing, unrelated glitches).
- Measured on held-out simulated incidents: see [accuracy](../explanation/accuracy.md).

```{toctree}
:hidden:

roadmap
```
