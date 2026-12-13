"""Fault-injection simulator: synthetic microservice telemetry with known root causes.

>>> from rhizalo.sim import System
>>> run = System.example("shop").run(duration="5s", rps=20, seed=1)
>>> run.n_requests > 0
True
"""

from rhizalo.sim.examples import EXAMPLES, example
from rhizalo.sim.faults import Fault
from rhizalo.sim.realism import Realism
from rhizalo.sim.system import SimRun, System
from rhizalo.sim.topology import Call, Service, Topology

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
