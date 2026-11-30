# Group 10: Robot Mission (MAS 2026–2027)

**Current status: Step 1 (agents without communication).**

## The mission

The grid is divided into three vertical zones, from west to east:

| Zone | Radioactivity | Robots allowed      |
|------|---------------|---------------------|
| z1   | 0 – 0.33      | green, yellow, red  |
| z2   | 0.33 – 0.66   | yellow, red         |
| z3   | 0.66 – 1      | red                 |

At the start, green wastes are placed in z1 only. A disposal cell sits at a random position in the easternmost column. Waste moves through the following chain:

1. A green robot picks up 2 green wastes, turns them into 1 yellow waste and drops it at the z1/z2 border.
2. A yellow robot picks up 2 yellow wastes, turns them into 1 red waste and drops it at the z2/z3 border.
3. A red robot picks up 1 red waste and carries it to the disposal cell, where it is stored.

## Project structure

| File         | Contents |
|--------------|----------|
| `objects.py` | Passive agents with no behaviour: `RadioactivityAgent` (one per cell, holding its zone and radioactivity level), `WasteDisposalZone` and `WasteAgent` (green, yellow or red). |
| `agents.py`  | `GreenAgent`, `YellowAgent` and `RedAgent`, each running the percepts → deliberate → do loop. |
| `model.py`   | `RobotMission`: the grid, the zones, the initial placement, `do()` (checks whether an action is feasible and applies it), percepts and data collection. |
| `run.py`     | Runs the simulation without a GUI, prints a summary and saves a chart of wastes over time. |
| `server.py`  | Solara/Mesa visualization: the grid, a chart of wastes over time, and parameter sliders. |

## Agent behaviour (Step 1)

Each robot step follows this loop:

```python
def step_agent(self):
    update(self.knowledge, self.percepts)
    action = deliberate(self.knowledge)
    self.percepts = self.model.do(self, action)
```

- **Percepts:** the model returns a dictionary with the robot's position, its inventory, whether the last action succeeded, and the contents of the robot's cell and its 8 neighbours. For each cell this covers the radioactivity, the zone, whether it is the disposal cell, the wastes it holds and the robots on it.
- **Knowledge:** each robot keeps a map of every cell it has seen (zone, wastes, robots, last time seen). It also stores the column where its allowed area ends (deduced once it sees a forbidden cell), the disposal cell once found, a short history of actions and percepts, and a private random generator.
- **Deliberate:** a pure function of `knowledge`. It reads nothing from the model or the grid. It picks the first rule that applies:
  1. Holding 2 target wastes: **transform** them.
  2. Holding a processed waste: **carry it east**. Green and yellow robots go to the eastern border of their area and put it down. Red robots go to the disposal cell, searching the last column if the cell has not been found yet.
  3. A target waste is on the current cell: **pick it up**.
  4. A target waste is in memory: **move** towards the nearest one.
  5. The robot has held a single waste for `patience` steps: **drop it at the zone border**. This prevents a deadlock where two robots each hold one waste and never meet, since they cannot talk to each other yet.
  6. Otherwise, **explore**: go to the nearest unseen cell, or the least recently seen one.
- **Actions** are dictionaries: `move` (N/S/E/W), `pick_up`, `transform`, `put_down` and `wait`. `Model.do` checks every action before applying it: it must stay in bounds, respect the zone restriction and carrying capacity, have the right waste colour present, and so on. A rejected action counts as a failed action.

The simulation stops on its own once no further transformation or storage is possible.

## Installation

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

This creates a `.venv` with Python 3.12, Mesa 3.5 (including Solara visualization) and Matplotlib.

## Running

Headless run, which prints a summary and saves `wastes_over_time.png`:

```bash
uv run python run.py --steps 500 --seed 42
uv run python run.py --help    # all parameters
```

Interactive visualization in the browser:

```bash
uv run solara run server.py
```

## Model parameters

| Parameter         | Default | Meaning |
|-------------------|---------|---------|
| `width`, `height` | 15, 10  | Grid size. Each zone is one third of the width. |
| `n_green_robots`  | 3       | Number of green robots, placed in z1. |
| `n_yellow_robots` | 2       | Number of yellow robots, placed in z2. |
| `n_red_robots`    | 2       | Number of red robots, placed in z3. |
| `n_green_wastes`  | 16      | Number of initial green wastes, placed in z1. |
| `patience`        | 30      | Steps before a robot drops a lone waste at the border. |
| `rng`             | None    | Random seed. |

## Roadmap

- [x] Step 1: agents without communication
- [ ] Step 2: agents with communication
- [ ] Step 3: communication and uncertainty
- [ ] Step 4: LLM supervisor
