# Group 10 — created on 2026-11-30
# Members: Amith Reddy, Swetha Suravajjula, Filip
"""Robot agents: GreenAgent, YellowAgent, RedAgent.

Each robot runs the procedural loop  percepts -> deliberate -> do:

    def step_agent(self):
        update(self.knowledge, percepts)
        action = deliberate(self.knowledge)
        percepts = self.model.do(self, action)

Rule for the whole project: ``deliberate`` reads ONLY its argument (the knowledge).
It never touches ``self.model``, the grid or any global state.

Action format (contract shared with model.py):
    {"type": MOVE, "to": (x, y)}       move to an adjacent cell
    {"type": PICK_UP}                  pick up a waste of the robot's colour on its cell
    {"type": TRANSFORM}                2 wastes -> 1 of the next colour (green and yellow robots)
    {"type": PUT_DOWN}                 drop the carried waste on the current cell
    {"type": WAIT}

Owner: Robots team.
"""

from mesa import Agent

from objects import GREEN, RED, YELLOW

MOVE, PICK_UP, TRANSFORM, PUT_DOWN, WAIT = (
    "move",
    "pick_up",
    "transform",
    "put_down",
    "wait",
)


class RobotAgent(Agent):
    """Common loop. Subclasses set the waste colour they handle and the zones they may enter."""

    colour: str
    allowed_zones: tuple[int, ...]

    def __init__(self, model):
        super().__init__(model)
        # Beliefs and memory of the robot. Grows each step (messages in step 2, beliefs in step 3).
        self.knowledge = {
            "colour": self.colour,
            "allowed_zones": self.allowed_zones,
            "pos": None,
            "carrying": [],
            "percepts": {},
        }
        self.percepts = {}

    def step(self):
        self.update(self.knowledge, self.percepts)
        action = self.deliberate(self.knowledge)
        self.percepts = self.model.do(self, action)

    @staticmethod
    def update(knowledge, percepts):
        knowledge["percepts"] = percepts

    @staticmethod
    def deliberate(knowledge):
        raise NotImplementedError


class GreenAgent(RobotAgent):
    colour = GREEN
    allowed_zones = (1,)


class YellowAgent(RobotAgent):
    colour = YELLOW
    allowed_zones = (1, 2)


class RedAgent(RobotAgent):
    colour = RED
    allowed_zones = (1, 2, 3)
