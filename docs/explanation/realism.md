# Accuracy per realism setting

Each [realism knob](../user-guide/simulator.md#realism-knobs) adds one effect of real systems to the same 160 held-out
incidents and 100 healthy runs; `all` adds every one. Metrics every 1 s, scored as in
[How a root cause is ranked](ranking.md) (the cause must be blamed for an anomaly of
its own fault). Brackets are 95% Wilson intervals. The
"Before hardening" column is the same engine before it was hardened against these effects;
every other column is today's engine.

<!-- results: realism -->

| Setting | What it adds | Top-1, before hardening (record) | **Top-1 now** | Top-3 | MRR | Cause never flagged | Earliest onset, Top-1 | Reversed walk, Top-1 | Healthy runs with a hypothesis |
|---|---|---|---|---|---|---|---|---|---|
| clean | nothing | 159 | **160 [0.977, 1]** | 160 | 1.000 | 0 | 138 | 47 | 2 / 100 |
| skew | each service's clock off by a fixed amount, normal with sd 10 ms | 153 | **160 [0.977, 1]** | 160 | 1.000 | 0 | 138 | 47 | 2 / 100 |
| parallel | every service calls its dependencies at once | 159 | **160 [0.977, 1]** | 160 | 1.000 | 0 | 140 | 53 | 4 / 100 |
| untraced | one service (not the entry) emits no spans, only metrics | 144 | **157 [0.946, 0.994]** | 157 | 0.981 | 3 | 134 | 44 | 2 / 100 |
| queueing | worker pools; a request that would wait over 1 s is rejected | 151 | **157 [0.946, 0.994]** | 157 | 0.981 | 3 | 131 | 44 | 7 / 100 |
| unrelated | a 2-10 s error burst or slowdown in another service | 132 | **159 [0.965, 0.999]** | 160 | 0.997 | 0 | 77 | 47 | 2 / 100 |
| **all** | all of the above | 121 | **156 [0.937, 0.990]** | **157** | **0.977** | 3 | 72 | 48 | 9 / 100 |

<!-- /results -->

With 15 s metrics and every knob on, the walk scores
Top-1 <!--= ex.all_15s.top1.kci -->156 [0.937, 0.990]<!--/=-->,
Top-3 <!--= ex.all_15s.top3 -->157<!--/=--> and MRR <!--= ex.all_15s.mrr -->0.977<!--/=-->,
with <!--= ex.all_15s.healthy.of -->0 / 100<!--/=--> healthy runs raising a hypothesis; on the plain
simulator, <!--= ex.clean_15s.top1.of -->160 / 160<!--/=-->. **With metrics only** and every
knob on, it scores <!--= ex.all_metrics_only.top1.kci -->142 [0.829, 0.928]<!--/=-->,
Top-3 <!--= ex.all_metrics_only.top3 -->144<!--/=--> and
MRR <!--= ex.all_metrics_only.mrr -->0.894<!--/=-->. So in messy telemetry traces
add <!--= ex.all.top1.k - ex.all_metrics_only.top1.k -->14<!--/=--> incidents at Top-1, against 1
before hardening (a record), and <!--= ex.clean.top1.k - ex.clean_metrics_only.top1.k -->21<!--/=-->
on the plain simulator.

**What broke, and what the hardening changed.** Each mechanism was diagnosed on dev seeds and
each fix chosen there ([the dev numbers](ranking.md#the-fixes-for-messy-telemetry)); the test
seeds were used only to report the result. "Before" numbers are records of the engine before the
change.
- **Clock skew hid regressions in services that call others.** A child that seemed to stick out
  of its parent was clipped, padding the parent's self time (cart: 6.0 -> 33.9 ms in one dev
  run, so a 30% slowdown read as +3%). Children are now compared on the parent's clock
  ([clock skew](traces.md#clock-skew)): skew 153 -> <!--= ex.skew.top1 -->160<!--/=-->, and with
  30 or 100 ms of skew on dev seeds, 142 -> 155 and 140 -> 154. Placing each call against its
  sibling calls then brought both to 160 on dev seeds, and `all` from 155
  to <!--= ex.all.top1 -->156<!--/=--> on the test seeds.
- **An untraced cause had no edges,** so a victim calling it kept the blame. Callees now come from
  orphan spans and callers from every traced service it does not itself call
  ([untraced services](traces.md#untraced-services)): untraced causes ranked first went from 3 of
  16 to <!--= ex.untraced.by("cause untraced").words -->15 of 16<!--/=-->
  (traced: <!--= ex.untraced.by("cause traced").words -->142 of 144<!--/=-->).
- **A transient elsewhere outranked a subtle incident,** because an episode's share of the blame
  was its share of the evidence, and a burst of failures is surer than a +30% slowdown. Strength
  now also counts how long a suspect was anomalous: regressions ranked first under `unrelated`
  went from 28 of 46
  to <!--= ex.unrelated.by("regression").words -->45 of 46<!--/=-->.
- **A brief anomaly in a callee took a lasting caller's blame,** for example a starved callee's
  latency rising for 6 s from a handful of requests under queueing. A callee now explains only
  the time it was anomalous too: queueing 151 -> <!--= ex.queueing.top1 -->157<!--/=-->.
- **Parallel calls cost nothing**, before or after: self time counts overlapping children once.

**What still breaks.** Every miss left in the `all` row is a regression of +30% in a service's
own work<!--= claim(all(m["kind"] == "regression" for m in ex.all.misses)) --><!--/=-->
(in <!--= listing(sorted({m["service"] for m in ex.all.misses})) -->cart, checkout and frontend<!--/=-->): <!--= ex.all.absent -->3<!--/=--> that Detect never flags
and <!--= ex.all.ranked_lower -->1<!--/=--> ranked lower.
- **Queue waits hide small regressions.** Waits sit inside spans and widen the spread of self
  time. In one dev run cart's median self time still rose 29%, but the mean normal score after
  the fault was 0.56 against 0.98 without queueing, so the evidence stayed under the threshold.
  That is a Detect limit, not a ranking one.
- **Untraced services blur regressions.** An untraced service's own regression shows only in
  metrics, and an untraced callee's time sits inside its caller's self time, where a small
  regression in the caller can drown.
- **Healthy runs get more hypotheses under queueing** (at 1
  s, <!--= ex.queueing.healthy.words -->7 of 100<!--/=--> with queueing
  and <!--= ex.all.healthy -->9<!--/=--> with every knob on; with every knob on at 15
  s, <!--= ex.all_15s.healthy -->0<!--/=-->). On dev seeds each is a short (0.6 to 16 s) burst just
  over the threshold (evidence 7.0 to 8.1), mostly in p95 or p99 latency. It is not
  autocorrelation (lag-1 autocorrelation is about 0) but a heavier upper tail: with every knob on,
  3.1% of healthy p95 points sit more than 3 sigma above normal, against 0.6% on the plain
  simulator and 0.13% for Gaussian noise (dev measurements). The fix belongs in Detect and is
  still open. The Explain report's verdict
  calls <!--= sum(r.healthy.k - r.false_incidents.k for r in judged) -->24<!--/=--> of
  the <!--= sum(r.healthy.k for r in judged) -->28<!--/=--> such healthy test runs *weak evidence*,
  not an incident ([verdict](verdict.md)). Guard is not affected: it compares whole-run medians,
  which a burst of a few seconds cannot move ([Guard](../user-guide/guard.md)).

**Against the spec's targets, with every knob on:**
Top-1 <!--= ex.all.top1.rci -->0.975 [0.937, 0.990]<!--/=--> (target 0.75),
Top-3 <!--= ex.all.top3.rci -->0.981 [0.946, 0.994]<!--/=--> (target 0.90),
MRR <!--= ex.all.mrr -->0.977<!--/=--> (target 0.80). Both intervals clear their targets and the MRR
its own, so by the rule in [How quality is measured](accuracy.md) all three are
**passed**<!--= claim(all(board[m]["status"] == "passed" for m in ("Top-1 accuracy", "Top-3 accuracy", "Mean reciprocal rank"))) --><!--/=-->.
Both baselines are far behind (earliest onset <!--= ex.all.onset.top1 -->72<!--/=-->, reversed
walk <!--= ex.all.reversed.top1.words -->48 of 160<!--/=-->). One caveat
stays: the same author wrote the simulator, its knobs and the fixes, and the fixes were chosen on
this simulator's dev seeds. These numbers show robustness to *these* effects; real incident data
remains the harder test.
