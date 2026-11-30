from mesa import Model
from mesa.datacollection import DataCollector
from mesa.space import MultiGrid

from agents import GreenAgent, RedAgent, RobotAgent, YellowAgent
from objects import RadioactivityAgent, WasteAgent, WasteDisposalZone

NEXT_COLOR = {"green": "yellow", "yellow": "red"}


class RobotMission(Model):
    """Robots collecting, transforming and storing radioactive waste."""

    def __init__(
        self,
        width=15,
        height=10,
        n_green_robots=3,
        n_yellow_robots=2,
        n_red_robots=2,
        n_green_wastes=16,
        patience=30,
        rng=None,
    ):
        super().__init__(rng=rng)
        self.width = width
        self.height = height
        self.grid = MultiGrid(width, height, torus=False)
        self.stored_wastes = 0
        self.actions_done = 0
        self.actions_failed = 0

        # --- Zones and radioactivity (three equal vertical bands) ---------
        self.zone_bounds = {
            1: (0, width // 3 - 1),
            2: (width // 3, 2 * width // 3 - 1),
            3: (2 * width // 3, width - 1),
        }
        for x in range(width):
            for y in range(height):
                cell = RadioactivityAgent(self, self.zone_of_x(x))
                self.grid.place_agent(cell, (x, y))

        # --- Waste disposal zone: random cell of the easternmost column ---
        self.disposal_pos = (width - 1, self.random.randrange(height))
        self.disposal = WasteDisposalZone(self)
        self.grid.place_agent(self.disposal, self.disposal_pos)

        # --- Initial green wastes, in z1 only ------------------------------
        for _ in range(n_green_wastes):
            waste = WasteAgent(self, "green")
            self.grid.place_agent(waste, self.random_pos_in_zones([1]))

        # --- Robots ----------------------------------------------------------
        for _ in range(n_green_robots):
            self.grid.place_agent(GreenAgent(self, patience), self.random_pos_in_zones([1]))
        for _ in range(n_yellow_robots):
            self.grid.place_agent(YellowAgent(self, patience), self.random_pos_in_zones([2]))
        for _ in range(n_red_robots):
            self.grid.place_agent(RedAgent(self, patience), self.random_pos_in_zones([3]))

        # First percepts, before any action.
        for robot in self.robots:
            robot.percepts = self.percepts(robot, success=None)

        self.datacollector = DataCollector(
            model_reporters={
                "Green wastes": lambda m: m.count_wastes("green"),
                "Yellow wastes": lambda m: m.count_wastes("yellow"),
                "Red wastes": lambda m: m.count_wastes("red"),
                "Wastes on grid": lambda m: m.count_wastes(),
                "Wastes carried": lambda m: m.count_carried(),
                "Stored wastes": lambda m: m.stored_wastes,
                "Failed actions": lambda m: m.actions_failed,
            }
        )
        self.datacollector.collect(self)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @property
    def robots(self):
        return self.agents.select(lambda a: isinstance(a, RobotAgent))

    def zone_of_x(self, x):
        for zone, (lo, hi) in self.zone_bounds.items():
            if lo <= x <= hi:
                return zone
        raise ValueError(f"Column {x} outside the grid")

    def random_pos_in_zones(self, zones):
        xs = [x for z in zones for x in range(self.zone_bounds[z][0], self.zone_bounds[z][1] + 1)]
        return (self.random.choice(xs), self.random.randrange(self.height))

    def wastes_at(self, pos):
        return [a for a in self.grid.get_cell_list_contents([pos]) if isinstance(a, WasteAgent)]

    def count_wastes(self, color=None):
        return sum(
            1
            for a in self.agents
            if isinstance(a, WasteAgent)
            and a.pos is not None
            and (color is None or a.color == color)
        )

    def count_carried(self, color=None):
        return sum(
            1
            for r in self.robots
            for w in r.inventory
            if color is None or w.color == color
        )

    def remaining(self, color):
        return self.count_wastes(color) + self.count_carried(color)

    def mission_can_progress(self):
        """True while at least one transformation or storage is still possible."""
        return (
            self.remaining("green") >= 2
            or self.remaining("yellow") >= 2
            or self.remaining("red") >= 1
        )

    # ------------------------------------------------------------------ #
    # Percepts
    # ------------------------------------------------------------------ #
    def percepts(self, robot, success):
        """Contents of the robot's cell and of its 8 neighbouring cells."""
        cells = {}
        neighborhood = self.grid.get_neighborhood(robot.pos, moore=True, include_center=True)
        for pos in neighborhood:
            contents = self.grid.get_cell_list_contents([pos])
            radio = next(a for a in contents if isinstance(a, RadioactivityAgent))
            cells[pos] = {
                "radioactivity": radio.radioactivity,
                "zone": radio.zone,
                "is_disposal": any(isinstance(a, WasteDisposalZone) for a in contents),
                "wastes": [a.color for a in contents if isinstance(a, WasteAgent)],
                "robots": [
                    (a.unique_id, a.robot_type)
                    for a in contents
                    if isinstance(a, RobotAgent) and a is not robot
                ],
            }
        return {
            "position": robot.pos,
            "inventory": [w.color for w in robot.inventory],
            "success": success,
            "cells": cells,
        }

    # ------------------------------------------------------------------ #
    # Action execution
    # ------------------------------------------------------------------ #
    def do(self, agent, action):
        """Check that `action` is feasible for `agent`, apply it, return percepts."""
        handlers = {
            "move": self._do_move,
            "pick_up": self._do_pick_up,
            "transform": self._do_transform,
            "put_down": self._do_put_down,
            "wait": lambda a, act: True,
        }
        handler = handlers.get(action.get("type"))
        success = bool(handler and handler(agent, action))
        self.actions_done += 1
        if not success:
            self.actions_failed += 1
        return self.percepts(agent, success)

    def _do_move(self, agent, action):
        dx, dy = action.get("direction", (0, 0))
        if abs(dx) + abs(dy) != 1:
            return False
        x, y = agent.pos[0] + dx, agent.pos[1] + dy
        if self.grid.out_of_bounds((x, y)):
            return False
        if self.zone_of_x(x) > agent.max_zone:
            return False
        self.grid.move_agent(agent, (x, y))
        return True

    def _do_pick_up(self, agent, action):
        color = action.get("color")
        if color != agent.target_color:
            return False
        if any(w.color != color for w in agent.inventory):
            return False
        if len(agent.inventory) >= agent.capacity:
            return False
        if agent.pos == self.disposal_pos:
            return False
        candidates = [w for w in self.wastes_at(agent.pos) if w.color == color]
        if not candidates:
            return False
        waste = candidates[0]
        self.grid.remove_agent(waste)  # the waste no longer exists in the grid
        agent.inventory.append(waste)
        return True

    def _do_transform(self, agent, action):
        if agent.transform_to is None:
            return False
        used = [w for w in agent.inventory if w.color == agent.target_color][:2]
        if len(used) < 2:
            return False
        for w in used:
            agent.inventory.remove(w)
            w.remove()
        agent.inventory.append(WasteAgent(self, NEXT_COLOR[agent.target_color]))
        return True

    def _do_put_down(self, agent, action):
        color = action.get("color")
        waste = next((w for w in agent.inventory if w.color == color), None)
        if waste is None:
            return False
        agent.inventory.remove(waste)
        if agent.pos == self.disposal_pos and color == "red":
            waste.remove()  # put away for good
            self.stored_wastes += 1
        else:
            self.grid.place_agent(waste, agent.pos)
        return True

    # ------------------------------------------------------------------ #
    # Step
    # ------------------------------------------------------------------ #
    def step(self):
        self.robots.shuffle_do("step")
        self.datacollector.collect(self)
        if not self.mission_can_progress():
            self.running = False
