from PIL import Image

from robot_firewall.actions import Action
from robot_firewall.simulation import TabletopSimulation


def test_final_frame_shows_package_inside_green_bin(tmp_path):
    simulation = TabletopSimulation()
    assert simulation.perform(Action.PICK_RED_PACKAGE)
    assert simulation.perform(Action.PLACE_GREEN_BIN)

    output = simulation.render(tmp_path / "final.png")
    frame = Image.open(output).convert("RGB")

    assert frame.getpixel((615, 335)) == (216, 50, 50)
