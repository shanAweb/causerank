# Is it an incident at all?

A healthy system still shows a short, borderline anomaly now and then. Detect accepts a signal
at evidence 7, which keeps each signal's false-alarm chance under 0.1%, but an incident has about
56 signals, and real telemetry is heavier-tailed than Gaussian. Noise crosses the threshold the
way a lucky streak does: *briefly and barely*. A shift that lasts, or one that clears the
threshold by a wide margin, is not what noise produces. So an episode **could be chance** when
its strongest anomaly has evidence under 8.5 and none of its anomalies lasts 30 s (seconds, not
data points: at 15 s metrics one point already lasts 15 s). The verdict is:

- `weak evidence` when every episode could be chance. The causes are still listed, as leads;
- `no incident` when there is nothing to blame (no anomaly, or only traffic drops);
- `incident` otherwise, and `ROOT CAUSE` marks the best suspect from an episode that cannot be
  chance.

**Chosen on dev seeds.** Over 900 healthy runs and 1,440 incidents (nine realism settings and
both metric intervals), the 21 healthy runs that got a hypothesis all had evidence 8.1 or less
and lasted 16 s or less, so all became `weak evidence`; the limits of 8.5 and 30 s leave a
margin over those, they were not fitted. No incident whose cause was found became anything but
`incident`. Two simpler rules were rejected there: a threshold on the summed strength, or on the
evidence alone, mistakes the fewer points of 15 s metrics for chance (with every knob on at
15 s, a strength threshold just above the healthy maximum turned 5 missed incidents into 12; with
clean 15 s metrics, 39 of 160 real incidents have their strongest evidence under 10).

**Measured on held-out test seeds** (<!--= ex.clean.healthy.n -->100<!--/=--> healthy runs
and <!--= ex.clean.top1.n -->160<!--/=--> incidents per setting, 1 s metrics unless noted):

<!-- results: verdict -->

| Setting | Healthy runs with a hypothesis | ... called an incident | Incidents called an incident | Incidents whose cause was ranked, not called one |
|---|---|---|---|---|
| clean | 2 | 0 | 160 | 0 |
| skew | 2 | 0 | 160 | 0 |
| parallel | 4 | 1 | 160 | 0 |
| untraced | 2 | 0 | 157 (3 with nothing found) | 0 |
| queueing | 7 | 1 | 157 (3 with nothing found) | 0 |
| unrelated | 2 | 0 | 160 | 0 |
| all | 9 | 2 | 159 (1 with nothing found) | 0 |
| clean, 15 s | 0 | 0 | 160 | 0 |
| all, 15 s | 0 | 0 | 157 (3 with nothing found) | 0 |

<!-- /results -->

So <!--= sum(r.healthy.k - r.false_incidents.k for r in judged) -->24<!--/=--> of
the <!--= sum(r.healthy.k for r in judged) -->28<!--/=--> healthy test runs with a hypothesis are
rightly called `weak evidence`, and no incident whose cause was found is called anything but an
incident<!--= claim(all(r.ranked_not_called == 0 for r in judged)) --><!--/=-->. The verdict is
not perfect: **<!--= sum(r.false_incidents.k for r in judged) -->4<!--/=--> healthy test runs are
still called an incident** (none of 900 on dev),
from <!--= len({a["seed"] for r in judged for a in r.alarms if a["verdict"] == "incident"}) -->3<!--/=-->
recordings:

<!-- results: false-incidents -->

| Healthy run (seed) | Settings | Signal | Change | Lasted | Evidence |
|---|---|---|---|---|---|
| 1000000 | all | payments latency_p95_ms | 79.8 -> 88.1 ms (+10%) | 47 s | 7.07 |
| 1000014 | parallel, all | catalog error_rate | 0.1% -> 2.1% | 9 s | 8.74 |
| 1000084 | queueing | catalog latency_p99_ms | 28.6 -> 31.7 ms (+11%) | 44 s | 7.18 |

<!-- /results -->

The error burst is just over the 8.5
limit<!--= claim(all(a["evidence"] > 8.5 for r in judged for a in r.alarms if a["verdict"] == "incident" and a["signal"] == "error_rate")) --><!--/=-->,
in the same healthy run with parallel calls and with every knob on. The others are slight
tail-latency rises under queueing that lasted longer than the 30 s
limit<!--= claim(all(a["seconds"] >= 30 for r in judged for a in r.alarms if a["verdict"] == "incident" and a["signal"] != "error_rate")) --><!--/=-->:
the heavy upper tail described in [accuracy per realism setting](../explanation/realism.md), now
producing longer streaks than any seen on dev. They were not tuned away on test seeds. The fix
belongs in Detect's handling of tail percentiles under queueing, and is still open.
