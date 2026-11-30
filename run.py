# Group 10 — created on 2026-11-30
# Members: Amith Reddy, Swetha Suravajjula, Filip
"""Run the simulation headless.

    uv run run.py --seed 42 --steps 500

Owner: Strategy & evidence team.
"""

import argparse

from model import RobotMission


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--steps", type=int, default=500)
    args = parser.parse_args()

    model = RobotMission(seed=args.seed)
    for _ in range(args.steps):
        model.step()


if __name__ == "__main__":
    main()
