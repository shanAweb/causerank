# Explain report

What `rhizalo.explain` returns. See [Explain an incident](../../user-guide/explain.md) for how to read it.

```{eval-rst}
.. autoclass:: rhizalo.report.Report
   :members: top, to_text, to_dict, to_json
.. autoclass:: rhizalo.report.Cause
   :members: service, anomalies
.. autoclass:: rhizalo.report.Verdict
.. autofunction:: rhizalo.report.could_be_chance
```
