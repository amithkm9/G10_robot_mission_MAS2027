# Group 10 — created on 2026-11-30
# Members: Amith Reddy, Swetha Suravajjula, Filip
"""RobotMission model: the grid, the zones, action execution (``do``) and data collection.

Percepts format (contract shared with agents.py), returned by ``do``:
    {(x, y): {"wastes": [colour, ...], "robots": [robot_type, ...],
              "radioactivity": float, "disposal": bool},
     ...}   for the robot's own cell and its adjacent cells.

Owner: World team.
"""

from mesa import Model
from mesa.space import MultiGrid


class RobotMission(Model):
    def __init__(
        self,
        width=15,
        height=10,
        n_green=3,
        n_yellow=2,
        n_red=2,
        n_wastes=16,
        seed=None,
    ):
        super().__init__(seed=seed)
        self.grid = MultiGrid(width, height, torus=False)
        # TODO (World): split the grid into 3 zones west -> east, place a Radioactivity agent
        # on every cell, the WasteDisposalZone on an eastern cell, n_wastes green wastes in z1
        # and the robots in their zones; set up the DataCollector.

    def step(self):
        self.agents.shuffle_do("step")

    def do(self, agent, action):
        """Check that ``action`` is feasible for ``agent``, apply it, return the agent's percepts."""
        raise NotImplementedError
