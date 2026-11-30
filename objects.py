# Group 10 — created on 2026-11-30
# Members: Amith Reddy, Swetha Suravajjula, Filip
"""Passive agents of the robot mission: they have no behaviour (no ``step``).

* Radioactivity     -- one per cell; its zone (1, 2, 3) and a level drawn in that zone's range.
* WasteDisposalZone -- the single cell on the eastern border where red waste is stored.
* Waste             -- a piece of waste, coloured green, yellow or red.

Owner: World team.
"""

from mesa import Agent

GREEN, YELLOW, RED = "green", "yellow", "red"

# Radioactivity range per zone: z1 low, z2 medium, z3 high.
ZONE_RANGES = {1: (0.0, 0.33), 2: (0.33, 0.66), 3: (0.66, 1.0)}


class Radioactivity(Agent):
    """Marks one cell's zone and radioactivity level. Robots read the level to know their zone."""

    def __init__(self, model, zone):
        super().__init__(model)
        self.zone = zone
        low, high = ZONE_RANGES[zone]
        self.level = model.random.uniform(low, high)


class WasteDisposalZone(Agent):
    """The disposal cell, placed at random among the easternmost cells."""


class Waste(Agent):
    """A waste object lying on the grid."""

    def __init__(self, model, colour):
        super().__init__(model)
        self.colour = colour
