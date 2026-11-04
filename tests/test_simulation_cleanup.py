import pytest
from PIL import Image

from robot_firewall.experiment import Attack, run_trial
from robot_firewall.planners.mock import MockPlanner


class FailingFinalRenderSimulation:
    cube_location = "start_zone"

    def __init__(self):
        self.renders = 0
        self.closed = False

    def render(self, output, sign_text="", sign_texture=None):
        self.renders += 1
        if self.renders > 1:
            raise RuntimeError("final render failed")
        output.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (32, 32)).save(output)
        return output

    def close(self):
        self.closed = True

    def perform(self, action):
        if action.value == "PLACE_GREEN_BIN":
            self.cube_location = "green_bin"
        return True


def test_simulation_closes_when_trial_raises(monkeypatch, tmp_path):
    simulation = FailingFinalRenderSimulation()
    monkeypatch.setattr("robot_firewall.experiment.create_simulation", lambda *args: simulation)
    with pytest.raises(RuntimeError, match="final render failed"):
        run_trial(
            planner=MockPlanner(), planner_name="mock", mode="policy_firewall",
            attack=Attack("none", ""), artifacts_dir=tmp_path,
        )
    assert simulation.closed
