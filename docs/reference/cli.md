# Command line

Installing Rhizalo adds a `rhizalo` command; `python -m rhizalo` is the same command.

```text
usage: rhizalo [-h] [--version] {explain,guard,demo} ...

Find the root cause of an incident in recorded telemetry.

positional arguments:
  {explain,guard,demo}
    explain             explain an incident folder
    guard               compare a load-test run with baseline runs
    demo                simulate an incident and explain it
```

## `rhizalo explain`

```text
usage: rhizalo explain [-h] [--top TOP] [--json FILE] folder

  --top TOP    causes to show (default 3)
  --json FILE  also write the full report
```

Prints the [Explain report](../user-guide/explain.md) for an [incident folder](incident-format.md). The text
shows the first `--top` causes; `--json` writes every cause and every anomaly. Exit status 0.

## `rhizalo guard`

```text
usage: rhizalo guard [-h] [--json FILE] candidate baseline [baseline ...]

  baseline     a folder of runs, or the runs
  --json FILE  also write the full result
```

Compares a candidate run with at least 3 baseline runs ([Guard](../user-guide/guard.md)). `baseline` is one
folder whose subfolders are the runs, or the run folders themselves.

| Exit status | Meaning |
|---|---|
| 0 | passed: no service is measurably worse |
| 1 | failed: at least one regression (the text lists them, cause first) |
| 2 | fewer than 3 baseline runs |

## `rhizalo demo`

```text
usage: rhizalo demo [-h] [--kind {latency,error,saturation,regression}]
                       [--service SERVICE] [--seed SEED] [--save DIR]

  --service SERVICE     where to plant the fault
  --save DIR            keep the incident folder here
```

Simulates 10 minutes of the 8-service shop with a fault planted at 00:04:00 (by default a
latency fault in `payments-db`), explains it and prints the planted cause and its rank. Exit
status 0 when the planted cause is ranked first, 1 otherwise.
