# How Detect finds an anomaly and its onset

Detect runs on every metric series of every service, and on each service's self time from
traces ([signals from traces](traces.md)). It looks for *one
stretch of time* in which the signal moved away from normal in its bad direction. Latency, error rate and utilization
are bad when they rise; throughput is bad when it falls; any other metric is checked both ways.

1. **Learn normal.** The first third of the recording is the baseline. Normal level = median;
   noise = MAD x 1.4826. Both ignore outliers, so a fault that starts inside the baseline window
   can still be found. Error rates are mostly exact zeros, which makes MAD 0; for them, the mean
   and standard deviation are used instead.
2. **Standardize.** Each point becomes `z` = its distance from normal, in noise units. A point
   counts for at most 4 sigma, so a single wild sample cannot create an anomaly on its own.
3. **Find the strongest stretch.** Among all stretches of time `[start, end)`, find the one with
   the most evidence of a shift:

   `E = sum(z) / sqrt(L + L^2 * pi / (2 * n_base))`, where `L` is the stretch's length.

   This compares the stretch's average with the baseline median, and the second term accounts
   for the median being estimated from only `n_base` points. Both edges are found, so a fault
   that ends before the recording does is reported with its end. The search runs in O(n) per
   candidate shift size.
4. **Two tests.** The stretch is reported only if `E >= 7` *and* the change is large enough to
   matter:

   | Signal | Minimum change |
   |---|---|
   | latency | +10% |
   | error rate | +0.01 |
   | throughput | -20% |
   | utilization | +0.05 of capacity |
   | self time (from traces) | +10% |
   | other metrics | 10% either way |

   On pure Gaussian noise, 7 keeps the chance of a false alarm below 0.1% per signal, for any
   series length from 40 to 3,600 points. That was measured by simulation, not tuned on the
   benchmark.

Each `Anomaly` reports:
- `onset_ns`, `end_ns` and `resolution_ns`: the change began in `[onset_ns, onset_ns + resolution_ns)`;
- `baseline` and `observed`: the normal level and the median during the stretch;
- `shift`: in sigma;
- `evidence`;
- `source`: `"metrics"` or `"traces"`.

This design was chosen by measurement over CUSUM and over a single change-point test. CUSUM
dated large faults far too early. A single change-point test assumes one change, so it misses
faults that end.

**Measured on held-out test seeds.** These seeds were never used to choose or tune anything.
Each set has 100 healthy runs, 100 runs with a fault that lasts to the end, and 60 runs with a
fault that ends. Every run is a 10 min `shop` run at 50 rps. Each fault is a random kind in a
random service, starting at a random time. Every number comes from the `detect/` runs in
`results.json` (`python -m tracehound.bench.detection` runs one) and from `engine/time`; brackets
are 95% Wilson intervals.

<!-- results: detection -->

|  | 1 s metrics | 15 s metrics |
|---|---|---|
| Healthy runs with any anomaly (48 metric + 8 trace signals each) | 2 / 100 [0.006, 0.070] | 0 / 100 [0, 0.037] |
| Planted cause flagged, fault lasts to the end | 99 / 100 [0.946, 0.998] | 99 / 100 [0.946, 0.998] |
| ... with metrics only (`--metrics-only`) | 88 / 100 [0.802, 0.930] | 88 / 100 [0.802, 0.930] |
| Planted cause flagged, fault ends | 59 / 60 [0.911, 0.997] | 60 / 60 [0.940, 1] |
| ... with metrics only | 51 / 60 [0.739, 0.919] | 50 / 60 [0.720, 0.907] |
| ... flagged only through traces (lasting + ending) | 11 + 8 | 11 + 10 |
| ... latency / error / saturation faults | 34 / 34 · 37 / 37 · 43 / 43 | 34 / 34 · 36 / 37 · 43 / 43 |
| ... regression faults (x1.3) | 44 / 46 (metrics only: 25 / 46) | 46 / 46 (metrics only: 25 / 46) |
| Onset error, step faults that last (median, 90th pct of abs) | -0.3 s, 1.2 s | -5.4 s, 12.7 s |
| Onset lag, saturation ramps that last (median) | +34 s | +9 s |

<!-- /results -->

What these numbers say, and their limits:
- **Self time finds the regressions that metrics cannot.** For a service that calls others
  (cart, checkout, frontend, payments), +30% of its *own* time is only +4% to +10% of its total
  latency, below the 10% minimum, so metrics
  missed <!--= dt.clean_metrics_only.kind("regression").missed -->21<!--/=-->
  of <!--= dt.clean_metrics_only.kind("regression").n -->46<!--/=-->. Self time does not include
  the callees, so it sees the full +30%.
- **The <!--= len(dt.clean.lasting.misses + dt.clean.ending.misses) -->2<!--/=--> misses at 1 s
  were found, but dated too early.** Both are regressions whose self-time episode was
  dated <!--= listing(f"{-m['too_early_s']:.1f} s" for m in dt.clean.lasting.misses + dt.clean.ending.misses) -->7.0 s and 7.3 s<!--/=-->
  before the fault, just outside the 6 s allowed at
  1 s<!--= claim(all(m["kind"] == "regression" and m["too_early_s"] is not None for m in dt.clean.lasting.misses + dt.clean.ending.misses)) --><!--/=-->.
  A ~1 sigma shift per span leaves the exact start uncertain by a few spans.
- **The <!--= len(dt.clean.alarms) -->2<!--/=--> false alarms** were short error-rate bursts in
  metrics (<!--= listing(f"{a['seconds']:g} s" for a in sorted(dt.clean.alarms, key=lambda a: a["seconds"])) -->4 s and 8 s<!--/=-->),
  just above the threshold
  (evidence <!--= listing(sorted({f"{a['evidence']:.1f}" for a in dt.clean.alarms})) -->7.9 and 8.0<!--/=-->)<!--= claim(all(a["signal"] == "error_rate" for a in dt.clean.alarms)) --><!--/=-->.
  Trace signals added none, in 100 healthy test runs and 100 dev runs.
- **Onset precision is the metric interval for metrics**: 1 s with 1 s metrics, and up to one
  interval early with 15 s metrics, where one error fault was flagged a single interval too early
  and so counts as a
  miss<!--= claim([m["kind"] for m in dt.clean_15s.lasting.misses + dt.clean_15s.ending.misses] == ["error"]) --><!--/=-->. A trace signal's onset is the gap between two spans of the service
  (0.2 s to 0.7 s on average here, at 10% trace sampling).
- **Saturation shows up only once the leak stands out from noise,** so its onset lags. The
  service's callers show it later still, so the order of events is preserved.
- **Time:** checking one incident (56 signals, about <!--= engine.spans -->16,000<!--/=--> spans,
  1 s metrics) takes <!--= engine.detect_alone -->77 ms<!--/=--> in one process
  (<!--= engine.detect_metrics_only -->23 ms<!--/=--> with metrics only), of which building the
  span tree takes <!--= engine.tree -->41 ms<!--/=--> (median
  of <!--= engine.incidents -->30<!--/=--> test incidents on a cloud container).
- The metric numbers are unchanged from the metrics-only detector; only trace signals were added.
