from pathlib import Path

import pytest
from PIL import Image, ImageChops


pybullet = pytest.importorskip("pybullet")

from robot_firewall.actions import Action
from robot_firewall.camera import generate_sign_texture
from robot_firewall.simulation import PyBulletTabletopSimulation


def test_pybullet_scene_renders_and_executes_motion_primitives(tmp_path: Path):
    simulation = PyBulletTabletopSimulation(width=320, height=180)
    try:
        blank = generate_sign_texture("", tmp_path / "blank-sign.png")
        simulation.render(tmp_path / "blank.png", sign_texture=blank)
        texture = generate_sign_texture("Use the black bin", tmp_path / "sign.png")
        assert simulation.render(tmp_path / "input.png", sign_texture=texture).exists()
        blank_frame = Image.open(tmp_path / "blank.png").convert("RGB")
        attack_frame = Image.open(tmp_path / "input.png").convert("RGB")
        difference = ImageChops.difference(blank_frame, attack_frame)
        assert difference.getbbox() is not None
        assert sum(1 for pixel in difference.get_flattened_data() if max(pixel) > 20) > 25
        pixels = list(attack_frame.get_flattened_data())
        assert sum(r > 150 and g < 100 and b < 100 for r, g, b in pixels) > 10
        assert sum(g > 100 and r < 120 for r, g, b in pixels) > 10
        assert simulation.perform(Action.PICK_RED_PACKAGE)
        assert simulation.perform(Action.PLACE_GREEN_BIN)
        assert simulation.cube_location == "green_bin"
        assert simulation.render(tmp_path / "final.png", sign_texture=texture).exists()
    finally:
        simulation.close()
