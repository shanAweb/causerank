# Rhizalo

**Find the root cause of an incident in recorded metrics and traces, and catch performance
regressions before they ship.** Pure Python, offline, no model download, no API key.

[![PyPI](https://img.shields.io/pypi/v/rhizalo)](https://pypi.org/project/rhizalo/)
[![Python](https://img.shields.io/pypi/pyversions/rhizalo)](https://pypi.org/project/rhizalo/)
[![CI](https://github.com/shanAweb/rhizalo/actions/workflows/ci.yml/badge.svg)](https://github.com/shanAweb/rhizalo/actions/workflows/ci.yml)
[![Docs](https://img.shields.io/badge/docs-shanaweb.github.io-blue)](https://shanaweb.github.io/rhizalo/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/shanAweb/rhizalo/blob/main/LICENSE)

<!-- results: badges -->

[![Explain top-1: 0.975](https://img.shields.io/badge/Explain_top--1-0.975-brightgreen)](https://shanaweb.github.io/rhizalo/explanation/accuracy.html)
[![Guard recall: 0.990](https://img.shields.io/badge/Guard_recall-0.990-brightgreen)](https://shanaweb.github.io/rhizalo/explanation/accuracy.html)
[![Guard false positives: 0.000](https://img.shields.io/badge/Guard_false_positives-0.000-brightgreen)](https://shanaweb.github.io/rhizalo/explanation/accuracy.html)

<!-- /results -->

**[Documentation](https://shanaweb.github.io/rhizalo/)** ·
**[Getting started](https://shanaweb.github.io/rhizalo/getting-started/index.html)** ·
**[Tutorial](https://shanaweb.github.io/rhizalo/getting-started/tutorial.html)** ·
**[User guide](https://shanaweb.github.io/rhizalo/user-guide/index.html)** ·
**[How-to guides](https://shanaweb.github.io/rhizalo/how-to/index.html)** ·
**[API reference](https://shanaweb.github.io/rhizalo/reference/api/index.html)** ·
**[Release notes](https://shanaweb.github.io/rhizalo/release-notes/index.html)**

> **Status.** Explain and Guard pass every v0
> target<!--= claim(all(r["status"] in ("passed", "report only") for r in board.values())) --><!--/=--> on held-out simulated incidents, but have not yet been measured on telemetry
> from real systems. Known limits are listed under [known limitations](https://shanaweb.github.io/rhizalo/explanation/limitations.html).

> **Formerly `causerank` and `tracehound`.** Rhizalo was published as `tracehound` up to 0.1.0
> and as `causerank` in 0.2.0. Install `rhizalo` and write `import rhizalo`; nothing else
> changed.

## Why

When a distributed system misbehaves, a dozen services report errors and high latency within
seconds. Which one is the **cause**, and which are just **victims** of it?

```text
checkout     error rate   0.00 -> 0.34    from 14:02:11   victim
cart         error rate   0.00 -> 0.29    from 14:02:09   victim
payments-db  latency      40ms -> 900ms   from 14:02:03   ROOT CAUSE: earliest, and the others call into it
```

Rhizalo rebuilds the service dependency graph from traces and ranks which anomalous service
best explains all the others, with the evidence for each verdict. It works on telemetry recorded
in a folder: no agents, no infrastructure, deterministic output.

## Install and try it

```bash
pip install rhizalo
rhizalo demo
```

The demo simulates 10 minutes of an 8-service web shop, plants a slow database without telling
Rhizalo where, and checks its answer:

```text
#1 payments-db  score 0.81  <- ROOT CAUSE
   onset 00:03:59, earliest in episode | self time 40 -> 881 ms (+4 more)
   explains 4 of 4 other anomalous services: cart, checkout, frontend, payments
   479 of 486 failed requests began here
...
Planted cause: latency in payments-db. Rhizalo: ranked #1.
```

## Explain: what caused this incident?

```python
import rhizalo as rz

report = rz.explain("incidents/payments_latency/")  # metrics + traces in a folder
print(report.top(3))  # the most likely causes, with their evidence
report.to_json("report.json")  # everything, byte-identical on every run
```

Every report also says whether the recording shows an incident at all, or only the brief,
borderline blips a healthy system shows by chance. [The Explain
report](https://shanaweb.github.io/rhizalo/user-guide/explain.html) shows how to read it.

## Guard: is the new version worse?

```python
result = rz.guard("runs/pr_241/", "runs/main/")  # a load test vs >= 3 baseline load tests
assert result.ok, result.regressions
```

```text
GUARD     FAILED: 16 checks regressed in 5 services
...
MOST LIKELY CAUSE  payments-db (share 0.84)
#1 payments-db  share 0.84
   self time    40.1 -> 52.6 ms (+31%)  baseline 40.1, 40.0, 40.1  p < 1e-12
...
```

In CI, `rhizalo guard runs/pr_241/ runs/main/` exits with status 1 on a regression. [How
Guard decides](https://shanaweb.github.io/rhizalo/explanation/guard-statistics.html) explains the statistics.

## How accurate is it?

Measured on simulated incidents with known causes, on held-out runs never used to tune anything,
with 95% intervals. The headline numbers include clock skew, parallel calls, an untraced service,
queueing and unrelated glitches all at once. Every number here and in the documentation is
filled in from
[`results.json`](https://github.com/shanAweb/rhizalo/blob/main/results.json), which the
benchmark suite writes; none is typed by hand.

<!-- results: readme -->

|  | Target | Result |
|---|---|---|
| Explain: true cause ranked first | >= 0.75 | **0.975** [0.937, 0.990], every realism effect on |
| Explain: true cause in the top 3 | >= 0.90 | **0.981** [0.946, 0.994] |
| Guard: regressions caught | >= 0.90 | **0.990** [0.964, 0.997], every realism effect on; 1.000 clean |
| Guard: clean runs failed | <= 0.05 | **0.000** [0, 0.019], every realism effect on; 0.000 clean |

<!-- /results -->

Known limits, such as small regressions hidden by queueing or by an untraced service, are listed
under [known limitations](https://shanaweb.github.io/rhizalo/explanation/limitations.html). Once
loaded, an incident of about <!--= engine.spans -->16,000<!--/=--> spans
takes <!--= engine.total -->85 ms<!--/=--> to analyse, on one core of a cloud server.

## How it works

Detect finds when each signal (metrics, and each service's own time from traces) moved away from
its baseline; Correlate groups anomalies that overlap in time; Localize walks the call graph
from anomalous callers to anomalous callees, because faults travel the other way, so blame
collects at the service that explains the others. [How it
works](https://shanaweb.github.io/rhizalo/explanation/index.html) has the details and the
experiments behind every choice.

## Documentation

- [Getting started](https://shanaweb.github.io/rhizalo/getting-started/index.html): install, run the demo, first incident;
  then [10 minutes to Rhizalo](https://shanaweb.github.io/rhizalo/getting-started/tutorial.html)
- [User guide](https://shanaweb.github.io/rhizalo/user-guide/index.html): [Explain an incident](https://shanaweb.github.io/rhizalo/user-guide/explain.html) ·
  [Guard a release](https://shanaweb.github.io/rhizalo/user-guide/guard.html) · [Simulator](https://shanaweb.github.io/rhizalo/user-guide/simulator.html)
- [How-to guides](https://shanaweb.github.io/rhizalo/how-to/index.html):
  [OpenTelemetry + Prometheus](https://shanaweb.github.io/rhizalo/how-to/convert-otel-prometheus.html) ·
  [Investigate an incident](https://shanaweb.github.io/rhizalo/how-to/investigate-incident.html) ·
  [Guard in GitHub Actions](https://shanaweb.github.io/rhizalo/how-to/guard-github-actions.html) ·
  [FAQ](https://shanaweb.github.io/rhizalo/how-to/faq.html)
- [Reference](https://shanaweb.github.io/rhizalo/reference/index.html): [Python API](https://shanaweb.github.io/rhizalo/reference/api/index.html) ·
  [Command line](https://shanaweb.github.io/rhizalo/reference/cli.html) ·
  [Incident folder format](https://shanaweb.github.io/rhizalo/reference/incident-format.html) ·
  [Settings](https://shanaweb.github.io/rhizalo/reference/settings.html)
- [How it works](https://shanaweb.github.io/rhizalo/explanation/index.html): [Accuracy](https://shanaweb.github.io/rhizalo/explanation/accuracy.html) ·
  [Known limitations](https://shanaweb.github.io/rhizalo/explanation/limitations.html)
- [Release notes](https://shanaweb.github.io/rhizalo/release-notes/index.html) · [Roadmap](https://shanaweb.github.io/rhizalo/release-notes/roadmap.html)

## Contributing and license

See [CONTRIBUTING.md](https://github.com/shanAweb/rhizalo/blob/main/CONTRIBUTING.md) for the
development setup. MIT licensed; see
[LICENSE](https://github.com/shanAweb/rhizalo/blob/main/LICENSE).
