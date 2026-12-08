"""Battery thermal model: lumped Li-ion cell thermal simulation.

Educational lumped-parameter model based on the Bernardi heat-generation
equation. This is not a safety certification tool.
"""

from .cell import CellParams, default_18650
from .cooling import CoolingStrategy, get_cooling, list_cooling
from .simulation import SimConfig, SimulationResult, run_simulation

__version__ = "1.0.0"
__all__ = [
    "CellParams",
    "default_18650",
    "CoolingStrategy",
    "get_cooling",
    "list_cooling",
    "SimConfig",
    "SimulationResult",
    "run_simulation",
    "__version__",
]
