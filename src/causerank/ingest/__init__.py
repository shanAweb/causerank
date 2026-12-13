"""Stage 1 - Ingest: parse an incident folder (metrics + traces) into typed objects.

``load(folder)`` validates every file and returns an ``Incident``:

- ``meta``: the recording window (``Meta``)
- ``metrics``: one ``Series`` per (service, metric), as numpy arrays (``Metrics``)
- ``spans``: every span as numpy columns, sorted by start time (``Spans``)
- ``ground_truth``: the planted faults, for simulated runs only (``GroundTruth``)
"""

from causerank.ingest._checks import IncidentFormatError
from causerank.ingest.ground_truth import GroundTruth, PlantedFault
from causerank.ingest.incident import Incident, load
from causerank.ingest.meta import Meta
from causerank.ingest.metrics import Metrics, Series
from causerank.ingest.spans import ROOT, Spans

__all__ = [
    "ROOT",
    "GroundTruth",
    "Incident",
    "IncidentFormatError",
    "Meta",
    "Metrics",
    "PlantedFault",
    "Series",
    "Spans",
    "load",
]
