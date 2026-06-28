"""Rule-based bubble-shooting simulation.

A self-contained 2D pygame simulation where bubbles spawn, move and expire,
and an autonomous *rule-based* agent perceives the scene, selects a target,
aims a crosshair and fires. No machine learning is used anywhere: perception
is classical computer vision (or exact simulation state), and decisions come
from explicit, configurable scoring rules.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
