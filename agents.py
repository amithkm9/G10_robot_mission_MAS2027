"""
Group: 10
Date of creation: 2026-11-30
Members: <fill in the names of the group members>

agents.py -- robot agents (Step 1: no communication).

Each robot follows the procedural loop  percepts -> deliberate -> do:

    def step_agent(self):
        update(self.knowledge, percepts)
        action = deliberate(self.knowledge)
        percepts = self.model.do(self, action)

`deliberate` is a pure function of the knowledge: it never reads the model,
the grid or any attribute of the agent outside `knowledge`.

Actions are dictionaries:
    {"type": "move", "direction": (dx, dy)}
    {"type": "pick_up", "color": <color>}
    {"type": "transform"}
    {"type": "put_down", "color": <color>}
    {"type": "wait"}
"""

import random
from collections import deque

from mesa import Agent

MOVES = {
    "north": (0, 1),
    "south": (0, -1),
    "east": (1, 0),
    "west": (-1, 0),
}


# ---------------------------------------------------------------------------
# Knowledge update
# ---------------------------------------------------------------------------
def update(knowledge, percepts):
    """Merge the latest percepts into the knowledge base (in place)."""
    knowledge["step"] += 1
    if not percepts:
        return

    knowledge["pos"] = percepts["position"]
    knowledge["inventory"] = list(percepts["inventory"])
    knowledge["last_success"] = percepts.get("success")

    for pos, cell in percepts["cells"].items():
        knowledge["map"][pos] = {
            "zone": cell["zone"],
            "is_disposal": cell["is_disposal"],
            "wastes": list(cell["wastes"]),
            "robots": list(cell["robots"]),
            "last_seen": knowledge["step"],
        }
        if cell["is_disposal"]:
            knowledge["disposal"] = pos
        # Zones are vertical bands from west to east: a forbidden cell at
        # column x means every column >= x is forbidden too.
        if cell["zone"] > knowledge["max_zone"]:
            knowledge["east_limit"] = min(knowledge["east_limit"], pos[0] - 1)

    knowledge["history"].append(
        {
            "step": knowledge["step"],
            "pos": knowledge["pos"],
            "inventory": list(knowledge["inventory"]),
            "action": knowledge["last_action"],
            "success": knowledge["last_success"],
        }
    )


# ---------------------------------------------------------------------------
# Deliberation helpers (pure functions of the knowledge)
# ---------------------------------------------------------------------------
def _manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _is_allowed(knowledge, pos):
    x, y = pos
    if not (0 <= x < knowledge["width"] and 0 <= y < knowledge["height"]):
        return False
    if x > knowledge["east_limit"]:
        return False
    cell = knowledge["map"].get(pos)
    return cell is None or cell["zone"] <= knowledge["max_zone"]


def _allowed_moves(knowledge):
    x, y = knowledge["pos"]
    return [
        (dx, dy)
        for dx, dy in MOVES.values()
        if _is_allowed(knowledge, (x + dx, y + dy))
    ]


def _move_towards(knowledge, target):
    """Greedy step that reduces the Manhattan distance to `target`."""
    rng = knowledge["rng"]
    pos = knowledge["pos"]
    moves = _allowed_moves(knowledge)
    if not moves:
        return {"type": "wait"}
    best = min(_manhattan((pos[0] + dx, pos[1] + dy), target) for dx, dy in moves)
    candidates = [
        (dx, dy)
        for dx, dy in moves
        if _manhattan((pos[0] + dx, pos[1] + dy), target) == best
    ]
    return {"type": "move", "direction": rng.choice(candidates)}


def _nearest(knowledge, cells):
    """Closest cell of `cells` (random tie-break), or None."""
    if not cells:
        return None
    pos = knowledge["pos"]
    best = min(_manhattan(pos, c) for c in cells)
    return knowledge["rng"].choice([c for c in cells if _manhattan(pos, c) == best])


def _recently_dropped(knowledge, pos):
    """True if the robot itself dropped a lone waste on `pos` a short while ago."""
    dropped = knowledge["dropped"]
    return (
        dropped is not None
        and dropped[0] == pos
        and knowledge["step"] - dropped[1] < knowledge["patience"]
    )


def _known_target_wastes(knowledge):
    color = knowledge["target_color"]
    return [
        pos
        for pos, cell in knowledge["map"].items()
        if color in cell["wastes"]
        and not cell["is_disposal"]
        and not _recently_dropped(knowledge, pos)
        and _is_allowed(knowledge, pos)
    ]


def _explore(knowledge):
    """Go to the nearest unseen allowed cell, else to the least recently seen one."""
    width, height = knowledge["width"], knowledge["height"]
    known = knowledge["map"]
    unseen = [
        (x, y)
        for x in range(min(width, knowledge["east_limit"] + 1))
        for y in range(height)
        if (x, y) not in known
    ]
    target = _nearest(knowledge, unseen)
    if target is None:
        seen = [
            p
            for p, c in known.items()
            if p != knowledge["pos"] and _is_allowed(knowledge, p)
        ]
        if seen:
            oldest = min(known[p]["last_seen"] for p in seen)
            target = _nearest(
                knowledge, [p for p in seen if known[p]["last_seen"] == oldest]
            )
    if target is None:
        moves = _allowed_moves(knowledge)
        if not moves:
            return {"type": "wait"}
        return {"type": "move", "direction": knowledge["rng"].choice(moves)}
    return _move_towards(knowledge, target)


def _deliver(knowledge, color):
    """Carry a processed waste east: to the zone border, or to the disposal cell."""
    pos = knowledge["pos"]

    if knowledge["delivery"] == "disposal":
        if knowledge["disposal"] is not None:
            if pos == knowledge["disposal"]:
                return {"type": "put_down", "color": color}
            return _move_towards(knowledge, knowledge["disposal"])
        # Disposal not found yet: it lies in the easternmost column.
        last_col = knowledge["width"] - 1
        unseen_east = [
            (last_col, y)
            for y in range(knowledge["height"])
            if (last_col, y) not in knowledge["map"]
        ]
        target = _nearest(knowledge, unseen_east) or (last_col, pos[1])
        return _move_towards(knowledge, target)

    # Delivery to the eastern border of the robot's own area.
    border_known = knowledge["east_limit"] < knowledge["width"] - 1
    if border_known and pos[0] == knowledge["east_limit"]:
        return {"type": "put_down", "color": color}
    target_x = knowledge["east_limit"] if border_known else knowledge["width"] - 1
    return _move_towards(knowledge, (target_x, pos[1]))


def deliberate(knowledge):
    """Choose the next action from the knowledge only."""
    inventory = knowledge["inventory"]
    target = knowledge["target_color"]
    n_target = inventory.count(target)

    # Track how long the robot has been holding a single waste it cannot
    # transform on its own (two robots each holding one would block forever).
    holding_one = n_target == 1 and len(inventory) == 1 and knowledge["capacity"] == 2
    if not holding_one:
        knowledge["holding_since"] = None
    elif knowledge["holding_since"] is None:
        knowledge["holding_since"] = knowledge["step"]
    stuck = (
        holding_one
        and knowledge["step"] - knowledge["holding_since"] > knowledge["patience"]
    )

    # 1. Transform two collected wastes into one of the next colour.
    if knowledge["transform_to"] is not None and n_target >= 2:
        action = {"type": "transform"}

    # 2. Carry the processed waste further east.
    elif knowledge["deliver_color"] in inventory and (
        knowledge["transform_to"] is not None or n_target >= knowledge["capacity"]
    ):
        action = _deliver(knowledge, knowledge["deliver_color"])

    else:
        here = knowledge["map"].get(knowledge["pos"], {})
        can_pick = n_target == len(inventory) and n_target < knowledge["capacity"]

        # 3. Pick up a waste lying on the current cell.
        if (
            can_pick
            and target in here.get("wastes", [])
            and not here.get("is_disposal")
            and not _recently_dropped(knowledge, knowledge["pos"])
        ):
            action = {"type": "pick_up", "color": target}

        # 4. Walk towards the nearest known waste of interest.
        elif can_pick and _known_target_wastes(knowledge):
            action = _move_towards(
                knowledge, _nearest(knowledge, _known_target_wastes(knowledge))
            )

        # 5. Held a lone waste for too long: leave it at the zone border,
        #    where another robot of the same type will find it.
        elif stuck:
            action = _deliver(knowledge, target)

        # 6. Otherwise explore the allowed area.
        else:
            action = _explore(knowledge)

    if action["type"] == "put_down" and action["color"] == target:
        knowledge["dropped"] = (knowledge["pos"], knowledge["step"])
        knowledge["holding_since"] = None
    knowledge["last_action"] = action
    return action


# ---------------------------------------------------------------------------
# Robot agents
# ---------------------------------------------------------------------------
class RobotAgent(Agent):
    """Common loop for every robot. Subclasses only set their parameters."""

    robot_type = None
    target_color = None  # colour of the waste it collects
    transform_to = None  # colour produced by a transformation (None: no transform)
    deliver_color = None  # colour of the waste it carries east
    capacity = 2  # number of target wastes it can hold
    max_zone = 1  # easternmost zone it may enter
    delivery = "border"  # "border" (drop at the zone border) or "disposal"

    def __init__(self, model, patience=30):
        super().__init__(model)
        self.inventory = []  # WasteAgent objects; managed by the model only
        self.knowledge = {
            "id": self.unique_id,
            "robot_type": self.robot_type,
            "target_color": self.target_color,
            "transform_to": self.transform_to,
            "deliver_color": self.deliver_color,
            "capacity": self.capacity,
            "max_zone": self.max_zone,
            "delivery": self.delivery,
            "width": model.grid.width,
            "height": model.grid.height,
            "step": 0,
            "pos": None,
            "inventory": [],
            "map": {},
            "east_limit": model.grid.width - 1,
            "disposal": None,
            "patience": patience,  # steps before dropping a lone waste
            "holding_since": None,
            "dropped": None,
            "last_action": None,
            "last_success": None,
            "history": deque(maxlen=50),
            # Private random generator so that deliberate() stays reproducible
            # without touching the model.
            "rng": random.Random(self.random.random()),
        }
        self.percepts = None

    def step_agent(self):
        update(self.knowledge, self.percepts)
        action = deliberate(self.knowledge)
        self.percepts = self.model.do(self, action)

    def step(self):
        self.step_agent()


class GreenAgent(RobotAgent):
    """Collects 2 green wastes, makes 1 yellow, carries it to the z1/z2 border."""

    robot_type = "green"
    target_color = "green"
    transform_to = "yellow"
    deliver_color = "yellow"
    capacity = 2
    max_zone = 1


class YellowAgent(RobotAgent):
    """Collects 2 yellow wastes, makes 1 red, carries it to the z2/z3 border."""

    robot_type = "yellow"
    target_color = "yellow"
    transform_to = "red"
    deliver_color = "red"
    capacity = 2
    max_zone = 2


class RedAgent(RobotAgent):
    """Collects 1 red waste and carries it to the waste disposal zone."""

    robot_type = "red"
    target_color = "red"
    transform_to = None
    deliver_color = "red"
    capacity = 1
    max_zone = 3
    delivery = "disposal"
