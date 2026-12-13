# Known limitations

Each item below was measured and none was tuned away, except one design trade-off, marked as
such. Each links to the full analysis.

## Explain

- **Small regressions under queueing.** When requests wait in queues, the wait sits inside the
  spans and widens the spread of self time, so a +30% slowdown of a service's own work can stay
  under the detection threshold. With every realism effect
  on, <!--= Count(ex.all.absent, ex.all.top1.n).words -->3 of 160<!--/=--> test incidents were never
  flagged: all were +30%
  regressions<!--= claim(all(m["kind"] == "regression" for m in ex.all.misses if m["rank"] is None)) --><!--/=-->,
  hidden by queue noise or by an untraced service
  ([accuracy per realism setting](realism.md)).
- **Untraced services blur regressions.** A service without spans shows its own regression only
  in metrics, and an untraced callee's time hides inside its caller's self time
  ([signals from traces](traces.md#untraced-services)).
- **Healthy runs under queueing are sometimes called an
  incident.** <!--= Count(sum(r.false_incidents.k for r in judged), sum(r.healthy.n for r in judged)).words -->4 of 900<!--/=-->
  healthy test runs: a burst just over the verdict's limit, and slight tail-latency rises lasting
  over 30 s ([Is it an incident at all?](verdict.md)).
- **Design trade-off, not measured: a long, mild change elsewhere can outrank a short real
  outage** in the ranking, because a suspect's strength grows with how long it was anomalous
  ([how a root cause is ranked](ranking.md)). The report lists each episode separately, so both
  stay visible.

## Guard

- **Untraced services
  cost <!--= Count(gd.untraced.recall.missed, gd.untraced.recall.n).words -->7 of 200<!--/=-->
  regressions**: a 30% slowdown inside an untraced callee's caller can show as only 7% to 10%.
  With every realism effect
  on, <!--= Count(gd.all.recall.missed, gd.all.recall.n).words -->2 of 200<!--/=--> test regressions
  were missed, in <!--= listing(gd.all.missed_in) -->cart<!--/=--> (not diagnosed). With one
  untraced service, cart
  missed <!--= gd.untraced.by_service["cart"].missed -->3<!--/=-->
  of <!--= gd.untraced.by_service["cart"].n -->21<!--/=--> and
  checkout <!--= gd.untraced.by_service["checkout"].missed -->4<!--/=-->
  of <!--= gd.untraced.by_service["checkout"].n -->18<!--/=-->.

## In general

- **Measured on a simulator.** The same author wrote the simulator, its realism effects and the
  engine, and chose every method on this simulator's dev runs. The numbers show robustness to
  these effects; real incident data remains the harder test ([how quality is
  measured](accuracy.md)).
- **Input must be in the incident folder format.** There is no built-in importer yet; a
  conversion script for OpenTelemetry traces and Prometheus metrics is in the
  [how-to guides](../how-to/convert-otel-prometheus.md).
- **Traces are needed for the ranking.** Without spans there is no call graph, and a victim can
  be ranked above the cause ([check a folder](../how-to/check-a-folder.md#things-that-load-but-limit-the-analysis)).
