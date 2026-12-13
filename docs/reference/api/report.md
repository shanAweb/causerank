# Explain report

What `causerank.explain` returns. See [Explain an incident](../../user-guide/explain.md) for how to read it.

```{eval-rst}
.. autoclass:: causerank.report.Report
   :members: top, to_text, to_dict, to_json
.. autoclass:: causerank.report.Cause
   :members: service, anomalies
.. autoclass:: causerank.report.Verdict
.. autofunction:: causerank.report.could_be_chance
```
