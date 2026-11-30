import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from model import RobotMission  # noqa: E402


def run(max_steps=500, seed=42, **params):
    model = RobotMission(rng=seed, **params)
    while model.running and model.steps < max_steps:
        model.step()
    return model


def main():
    parser = argparse.ArgumentParser(description="Robot mission -- step 1")
    parser.add_argument("--steps", type=int, default=500, help="maximum number of steps")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--width", type=int, default=15)
    parser.add_argument("--height", type=int, default=10)
    parser.add_argument("--green-robots", type=int, default=3)
    parser.add_argument("--yellow-robots", type=int, default=2)
    parser.add_argument("--red-robots", type=int, default=2)
    parser.add_argument("--green-wastes", type=int, default=16)
    parser.add_argument("--output", default="wastes_over_time.png")
    args = parser.parse_args()

    model = run(
        max_steps=args.steps,
        seed=args.seed,
        width=args.width,
        height=args.height,
        n_green_robots=args.green_robots,
        n_yellow_robots=args.yellow_robots,
        n_red_robots=args.red_robots,
        n_green_wastes=args.green_wastes,
    )

    data = model.datacollector.get_model_vars_dataframe()
    finished = "finished" if not model.running else "stopped (max steps)"
    print(f"Simulation {finished} after {model.steps} steps")
    print(f"Stored wastes : {model.stored_wastes}")
    print(f"Left on grid  : {model.count_wastes()} "
          f"(green={model.count_wastes('green')}, yellow={model.count_wastes('yellow')}, "
          f"red={model.count_wastes('red')})")
    print(f"Carried       : {model.count_carried()}")
    print(f"Failed actions: {model.actions_failed} / {model.actions_done}")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for column, color in [
        ("Green wastes", "tab:green"),
        ("Yellow wastes", "goldenrod"),
        ("Red wastes", "tab:red"),
        ("Stored wastes", "black"),
    ]:
        ax.plot(data.index, data[column], label=column, color=color)
    ax.set_xlabel("Step")
    ax.set_ylabel("Number of wastes")
    ax.set_title("Wastes in the environment over time")
    ax.legend()
    fig.tight_layout()
    fig.savefig(args.output, dpi=120)
    print(f"Chart saved to {args.output}")


if __name__ == "__main__":
    main()
