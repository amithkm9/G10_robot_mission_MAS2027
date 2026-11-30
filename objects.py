from mesa import Agent

# Radioactivity ranges for each zone (z1 = west / low, z3 = east / high).
ZONE_RADIOACTIVITY = {
    1: (0.0, 0.33),
    2: (0.33, 0.66),
    3: (0.66, 1.0),
}

WASTE_COLORS = ("green", "yellow", "red")


def zone_of_radioactivity(level):
    """Return the zone (1, 2 or 3) corresponding to a radioactivity level."""
    if level < 0.33:
        return 1
    if level < 0.66:
        return 2
    return 3


class RadioactivityAgent(Agent):
    """One per cell. Tells the robots in which zone they are standing."""

    def __init__(self, model, zone):
        super().__init__(model)
        self.zone = zone
        low, high = ZONE_RADIOACTIVITY[zone]
        self.radioactivity = self.random.uniform(low, high)

    def step(self):
        pass


class WasteDisposalZone(Agent):
    """The cell (on the eastern border) where red wastes are put away."""

    def __init__(self, model):
        super().__init__(model)

    def step(self):
        pass


class WasteAgent(Agent):
    """A waste object: green, yellow or red."""

    def __init__(self, model, color):
        super().__init__(model)
        if color not in WASTE_COLORS:
            raise ValueError(f"Unknown waste color: {color}")
        self.color = color

    def step(self):
        pass
