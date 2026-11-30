# G10 — Self-organization of robots in a hostile environment

Multi-Agent Systems project 2026–2027, M2 AI, CentraleSupélec. **Group 10:** Amith Reddy, Swetha Suravajjula, Filip.

We simulate a team of robots that collect radioactive waste, transform it and carry it to a disposal cell. No robot can finish the job alone. The full brief is [`robot_mission_2026_2027.pdf`](robot_mission_2026_2027.pdf).

## The mission

The grid has three zones, ordered west to east:

| Zone | Radioactivity | What's there |
|---|---|---|
| z1 | low, 0–0.33 | the initial green wastes, placed at random |
| z2 | medium, 0.33–0.66 | |
| z3 | high, 0.66–1 | the waste disposal cell, on the eastern edge |

Three robot types each handle one link of the chain:

| Robot | Picks up | Transforms into | May move in | Leaves its output |
|---|---|---|---|---|
| Green | 2 green | 1 yellow | z1 | at the eastern edge of z1 |
| Yellow | 2 yellow | 1 red | z1, z2 | at the eastern edge of z2 |
| Red | 1 red | (none) | z1, z2, z3 | in the disposal cell |

```
green + green ──▶ yellow ──(hand-over at z1|z2)──▶ yellow + yellow ──▶ red ──(hand-over at z2|z3)──▶ disposal
```

A robot can carry its output only as far as its own eastern border, so every waste is handed over twice.

## How an agent works

```python
def step_agent(self):
    update(self.knowledge, percepts)
    action = deliberate(self.knowledge)
    percepts = self.model.do(self, action)
```

- **`deliberate` may read only `self.knowledge`.** It must never read the grid, the model or the true state of the world. This rule holds in every step and is graded.
- **`Model.do` judges every action.** It checks the action is feasible, applies it and returns the new percepts. An agent can believe an action is feasible and still be wrong.

## The four steps

Each step needs the previous one to be finished. Every step must include a working design, a chart of the collected data, and a visualization.

- [ ] **Step 1: agents without communication.** Build the world, the actions and a `deliberate` for each robot type, starting from random moves and adding a memory of the map.
- [ ] **Step 2: agents with communication.** Robots exchange messages to work together. The brief says details come after session 4.
- [ ] **Step 3: communication under uncertainty.**
  - At least 2 of 4 noise sources (noisy perception, unreliable actions, unreliable messages, robot failures), each set by a model parameter.
  - Each robot holds a belief about the content of each cell (probabilistic or evidential).
  - An explicit decision rule, actions whose only purpose is to gather information, and a rule for resolving conflicting reports.
  - Experiments over at least 10 fixed seeds per setting.
  - *Deliverable:* a 1–2 page note.
- [ ] **Step 4: an LLM supervisor above the reactive layer.**
  - The supervisor sees only a digest of what the robots reported, never the true grid. It returns a structured JSON directive that robots apply as a bias.
  - Guardrails: schema validation, feasibility checks and a fallback.
  - Three supervisors behind one interface: `MockSupervisor`, `SymbolicSupervisor` and `LLMSupervisor`.
  - *Deliverable:* experiments, an audit of 3 directives and a 2–3 page report.

## Project layout

The brief requires the files marked *required*. The others are added in the step that needs them.

| File | Contents | Owner | Added in |
|---|---|---|---|
| `agents.py` | `GreenAgent`, `YellowAgent`, `RedAgent`: knowledge, `update`, `deliberate` (*required*) | Robots | Step 1 |
| `objects.py` | `Radioactivity`, `WasteDisposalZone`, `Waste`, the agents without behaviour (*required*) | World | Step 1 |
| `model.py` | `RobotMission`: grid, zones, `do`, data collection (*required*) | World | Step 1 |
| `run.py` | headless runs (*required*) | Strategy & evidence | Step 1 |
| `server.py` | Solara visualization (*required*) | World | Step 1 |
| `experiments.py` | settings × seeds → CSV → mean ± spread charts | Strategy & evidence | Step 1 |
| `beliefs.py` | cell beliefs, sensor model, fusing reports from other robots | Robots | Step 3 |
| `supervisor.py` | `Supervisor` interface, the Mock, Symbolic and LLM supervisors, guardrails | Strategy & evidence | Step 4 |
| `results/` | charts and CSVs per step | everyone | Step 1 |
| `docs/` | interface notes, the Step 3 note, the Step 4 report | everyone | Step 1 |

## Getting started

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # create .venv and install dependencies
uv run run.py --seed 42          # headless run
uv run solara run server.py      # interactive visualization
```

Step 4 reads the LLM API key from the environment, never from the repo. Everything must run without a key in `MockSupervisor` mode.

## Work division

The work is split **by layer, not by step**. Because the steps are sequential, a team that owned one step would wait idle for the steps before it. Instead, each team owns one layer of the system through all four steps and is the reviewer for its own files.

| Team | Member | Owns | Responsibility |
|---|---|---|---|
| **World** | Filip | `model.py`, `objects.py`, `server.py` | environment, rules, noise, metrics, visualization |
| **Robots** | Swetha Suravajjula | `agents.py`, `beliefs.py` | agent reasoning, communication strategy, beliefs, decisions |
| **Strategy & evidence** | Amith Reddy (lead) | `supervisor.py`, `experiments.py`, `run.py`, `docs/` | supervisor, experiments, integration, reports |

### Tasks per step

| Step | World | Robots | Strategy & evidence |
|---|---|---|---|
| **1** | Grid and zones, `Radioactivity`, `Waste`, disposal cell. `Model.do` with feasibility checks for move, pick up, transform and put down. Percepts. DataCollector. Visualization. | Knowledge structure and `update`. Pure `deliberate` for each robot type. Memory of the map. Dropping waste at the border. A rule for two robots each holding one waste. | Project skeleton, `run.py`, `experiments.py` (seeds → CSV → charts), Step 1 charts, tests for `do`. |
| **2** | Message bus: `send`, mailboxes delivered with the next percepts, message counters. Messages shown in the visualization. | Message protocol and strategy: hand-over announcements, waste sightings, claims on a target, pairing up single wastes. Folding messages into the knowledge. | Protocol doc written with Robots. Step 1 vs Step 2 experiment. Integration and reviews. |
| **3** | Noisy perception and unreliable messages as model parameters (unreliable actions and failures as stretch goals). Failed-action and belief-accuracy metrics. | Bayesian beliefs with source reliability and decay toward the prior. Expected-utility decision rule. Information-gathering actions. Conflict-resolution rule. | Noise sweeps (one parameter at a time, 10 seeds). Chart comparing Step 2 and Step 3 agents under noise. Lead the Step 3 note. Start the Step 4 supervisor code. |
| **4** | Channel carrying robot reports to the supervisor. Triggers (zone empty, robot silent, no waste stored for *K* steps). A simulation that never blocks. | Reports for the digest. Applying the directive as a bias (narrower target set, risk threshold). | `Supervisor` interface and the Mock, Symbolic and LLM supervisors (cache, timeout, token log). Guardrails and rejection rate. Misleading-digest tests. 3 conditions × 10 seeds, supervision interval *N*, robustness, variance. Audit. Lead the Step 4 report. |

The Robots team is on the critical path at every step, so give side tasks to the other two teams. Strategy & evidence has little to do in Steps 1–2 and a lot in Step 4, so it starts the supervisor code during Step 3.

### Shared formats

These formats connect the three teams. Agree on them first, then each team works on its own files.

| Format | Shape | Defined in | Needed from |
|---|---|---|---|
| Action | `{"type": "move", "to": (x, y)}`, `pick_up`, `transform`, `put_down`, `wait` | `agents.py` | Step 1 |
| Percepts | `{(x, y): {"wastes": [...], "robots": [...], "radioactivity": 0.41, "disposal": False}}` | `model.py` | Step 1 |
| Knowledge | position, carried wastes, map, wastes seen; later beliefs and timestamps | `agents.py` | Step 1 |
| Model parameters | grid size, robots of each type, number of wastes, `seed`; later noise levels and supervisor choice | `model.py` | Step 1 |
| Message | `{"sender", "to", "type": "inform" \| "request" \| "claim", "content", "step"}` | `docs/` | Step 2 |
| Digest and directive | the directive JSON in brief §4.2; the digest contains only what robots reported | `supervisor.py` | Step 4 |

### Ground rules

- **Every file starts with** the group number, its creation date and the members' names. The brief makes this mandatory.
- **Keep every step runnable.** Step 3 compares against the Step 2 agents, and Step 4's "no supervisor" condition is the Step 3 system. Add a switch to the model (e.g. `agent_version`, `supervisor`) instead of overwriting the old behaviour.
- **Use one seeded random generator** (`model.random`) for placement, noise and failures, so that runs with the same seed give the same result.
- **"Clean" doesn't mean zero waste.** From *n* green wastes you get only ⌊*n*/2⌋ yellow and ⌊*n*/4⌋ red, so a run is finished when no transformation is possible and every red waste is stored.
- **Branches and reviews.** Use one branch per task, open a pull request into `main`, and have it reviewed by the owner of the files it changes. Don't push directly to `main`.

### Open questions for the instructor

- Section 4.1 says the supervisor runs every *N* ≥ 20 steps, but section 4.7 asks for an experiment with *N* = 10. Which one applies?
- What exactly is expected for Step 2 (to be covered after session 4)?
- Must the folder be named `10_robot_mission_MAS2027`, or is this repository's name fine?
