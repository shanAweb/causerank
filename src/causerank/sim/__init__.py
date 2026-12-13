"""Fault-injection simulator: synthetic microservice telemetry with known root causes.

>>> from causerank.sim import System
>>> run = System.example("shop").run(duration="5s", rps=20, seed=1)
>>> run.n_requests > 0
True
"""

from causerank.sim.examples import EXAMPLES, example
from causerank.sim.faults import Fault
from causerank.sim.realism import Realism
from causerank.sim.system import SimRun, System
from causerank.sim.topology import Call, Service, Topology

__all__ = [
    "EXAMPLES",
    "Call",
    "Fault",
    "Realism",
    "Service",
    "SimRun",
    "System",
    "Topology",
    "example",
]
