# How quality is measured

Every metric is computed on simulated incidents where the true cause is known. The numbers come
from the benchmark suite in `tracehound.bench`, which anyone can rerun and which writes one
`results.json` ([reproduce the benchmarks](../how-to/reproduce-benchmarks.md)). Every number
about today's engine in these pages is filled in from that file, and CI fails if a page and the
file disagree. Numbers about earlier versions and about experiments on dev seeds are records of
code that no longer runs, and are marked as such.

<!-- results: scoreboard -->

| Mode | Metric | Target (v0) | Result | Status |
|---|---|---|---|---|
| Explain | Top-1 accuracy | >= 0.75 | 0.975 [0.937, 0.990] | passed |
| Explain | Top-3 accuracy | >= 0.90 | 0.981 [0.946, 0.994] | passed |
| Explain | Mean reciprocal rank | >= 0.80 | 0.977 | passed |
| Guard | Regression recall | >= 0.90 | 0.990 [0.964, 0.997] | passed |
| Guard | False-positive rate | <= 0.05 | 0.000 [0, 0.019] | passed |
| Engine | Time to localize, per 10,000 spans | report only | 54 ms (87 ms per incident of about 16,000 spans) | - |
| Engine | Same input, byte-identical report | always | yes | passed |

<!-- /results -->

**Explain:** held-out test seeds, <!--= ex.all.top1.n -->160<!--/=--> incidents with 1 s
metrics and **every realism knob on**: clock skew, parallel calls, an untraced service, queueing
and a transient unrelated fault ([accuracy per knob](realism.md)). On the plain simulator the
same engine
scores <!--= ex.clean.top1.rate -->1.000<!--/=-->, <!--= ex.clean.top3.rate -->1.000<!--/=--> and <!--= ex.clean.mrr -->1.000<!--/=-->, which says
more about the simulator than the engine. A target counts as passed only when its interval
supports it (see below). Before the engine was hardened against messy telemetry, the same
incidents gave 0.756 [0.68, 0.82], 0.931 [0.88, 0.96] and 0.838 (a record): point estimates over
the targets, intervals not.

**Guard:** <!--= gd.all.fp.n -->200<!--/=--> comparisons of a clean and of a regressed candidate
with 3 baseline runs, every knob on ([details](guard-statistics.md#how-well-it-works)). On the
plain simulator <!--= gd.clean.fp.of -->0 / 200<!--/=--> clean runs failed
and <!--= gd.clean.recall.of -->200 / 200<!--/=--> regressions were caught. Both Guard targets
are passed in every realism setting, each knob on its own and all
together<!--= claim(all(getattr(gd, s).fp.high <= 0.05 and getattr(gd, s).recall.low >= 0.90 for s in ("clean", "skew", "parallel", "untraced", "queueing", "unrelated", "all", "all_15s", "all_5_runs"))) --><!--/=-->.
In 0.1.0a3 (a record), recall under clock skew alone was 0.91 [0.86, 0.94], not passed, until
each call was aligned with its sibling calls ([clock skew](traces.md#clock-skew)).

**Engine:** span tree, detect and localize on one loaded incident in one process: the median
over <!--= engine.incidents -->30<!--/=--> test incidents of the fastest
of <!--= engine.repeats -->3<!--/=--> runs each, on a cloud container
(<!--= engine.machine -->Linux x86_64, AMD CPU at 3.1 GHz<!--/=-->). Determinism means each report's JSON was
byte-identical in every repeat.

The protocol keeps these numbers honest:

- **Held-out seeds.** Parameters are tuned on *dev* seeds. The reported scores come from
  separate *test* seeds. The same code always gives the same results on them, so the suite runs
  them again after every change to the code: that reproduces the numbers but tunes nothing.
- **Confidence intervals.** Every rate is reported with a 95% interval. With 120 incidents, an
  observed 0.78 could really be anywhere from 0.70 to 0.85, so a target is only "passed" when the
  interval supports it.
- **Enough samples.** <!--= ex.all.top1.n -->160<!--/=--> incidents
  and <!--= ex.all.healthy.n -->100<!--/=--> healthy runs per realism setting for
  Explain, <!--= gd.all.fp.n -->200<!--/=--> clean and as many regressed candidates for Guard. Showing a
  false-positive rate <= 0.05 at 95% confidence needs at least 59 clean runs with zero false
  alarms.
- **Hard cases on purpose.** A clean simulator flatters any ranking, so the headline numbers
  come with every [realism knob](../user-guide/simulator.md#realism-knobs) on: clock skew, parallel calls, an untraced
  service, queueing in callers and a transient unrelated fault. Accuracy is also reported for
  each knob on its own ([table](realism.md)).
