"""AI Boardroom prototype for the AdventureWorks dataset.

CFO, Marketing and Supply Chain agents analyse the real CSVs, debate one
concrete decision with every claim grounded in computed metrics, and a
what-if simulator scores the decision against 2016-17 history.
"""

from .boardroom import Meeting, run_meeting
from .simulator import Scenario

__all__ = ["Meeting", "Scenario", "run_meeting"]
