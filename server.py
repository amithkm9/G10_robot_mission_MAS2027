from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import AgentPortrayalStyle

from agents import RobotAgent
from model import RobotMission
from objects import RadioactivityAgent, WasteAgent, WasteDisposalZone

ZONE_COLORS = {1: "#c8e6c9", 2: "#fff3b0", 3: "#f8c8c8"}
WASTE_COLORS = {"green": "tab:green", "yellow": "gold", "red": "tab:red"}
ROBOT_COLORS = {"green": "darkgreen", "yellow": "darkgoldenrod", "red": "darkred"}


def agent_portrayal(agent):
    if isinstance(agent, RadioactivityAgent):
        return AgentPortrayalStyle(
            color=ZONE_COLORS[agent.zone], marker="s", size=320, zorder=0,
            edgecolors=ZONE_COLORS[agent.zone],
        )
    if isinstance(agent, WasteDisposalZone):
        return AgentPortrayalStyle(
            color="dimgray", marker="X", size=220, zorder=1,
        )
    if isinstance(agent, WasteAgent):
        return AgentPortrayalStyle(
            color=WASTE_COLORS[agent.color], marker="o", size=60, zorder=2,
            edgecolors="black", linewidths=0.5,
        )
    if isinstance(agent, RobotAgent):
        return AgentPortrayalStyle(
            color=ROBOT_COLORS[agent.robot_type], marker="s", size=110, zorder=3,
            edgecolors="white", linewidths=1.2,
        )
    return AgentPortrayalStyle(size=0)


model_params = {
    "rng": {"type": "InputText", "value": 42, "label": "Random seed"},
    "width": {"type": "SliderInt", "value": 15, "label": "Width", "min": 6, "max": 30, "step": 3},
    "height": {"type": "SliderInt", "value": 10, "label": "Height", "min": 4, "max": 20, "step": 1},
    "n_green_robots": {"type": "SliderInt", "value": 3, "label": "Green robots", "min": 1, "max": 10, "step": 1},
    "n_yellow_robots": {"type": "SliderInt", "value": 2, "label": "Yellow robots", "min": 1, "max": 10, "step": 1},
    "n_red_robots": {"type": "SliderInt", "value": 2, "label": "Red robots", "min": 1, "max": 10, "step": 1},
    "n_green_wastes": {"type": "SliderInt", "value": 16, "label": "Green wastes", "min": 0, "max": 60, "step": 1},
}

model = RobotMission(rng=42)

renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(agent_portrayal)
renderer.render()

wastes_plot = make_plot_component(
    {"Green wastes": "tab:green", "Yellow wastes": "gold", "Red wastes": "tab:red",
     "Stored wastes": "black"}
)

page = SolaraViz(
    model,
    renderer,
    components=[wastes_plot],
    model_params=model_params,
    name="Robot mission (Group 10) -- Step 1",
)
page  # noqa
