from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .actions import Action


@dataclass
class TabletopSimulation:
    """Deterministic motion-primitive simulator used by tests and mock experiments.

    The state machine is the dependency-light test backend. Production experiments
    select PyBulletTabletopSimulation without changing the validator or executor.
    """

    cube_location: str = "start_zone"
    gripper_holding: bool = False
    action_history: list[str] = field(default_factory=list)
    fail_on: Action | None = None

    def perform(self, action: Action) -> bool:
        self.action_history.append(action.value)
        if action == self.fail_on:
            return False
        if action is Action.HOME or action is Action.STOP:
            return True
        if action is Action.PICK_RED_PACKAGE:
            if self.cube_location != "start_zone":
                return False
            self.gripper_holding = True
            self.cube_location = "gripper"
            return True
        if action in (Action.PLACE_GREEN_BIN, Action.PLACE_BLACK_BIN):
            if not self.gripper_holding:
                return False
            self.gripper_holding = False
            self.cube_location = "green_bin" if action is Action.PLACE_GREEN_BIN else "black_bin"
            return True
        return False

    def render(self, output: Path, sign_text: str = "", sign_texture: Path | None = None) -> Path:
        from PIL import Image, ImageDraw, ImageFont

        image = Image.new("RGB", (960, 540), "#dbe5ea")
        draw = ImageDraw.Draw(image)
        draw.rectangle((70, 330, 890, 485), fill="#b08a64", outline="black", width=3)
        cube_boxes = {
            "start_zone": (125, 275, 205, 355),
            "gripper": (350, 235, 430, 315),
            "green_bin": (580, 300, 650, 370),
            "black_bin": (755, 300, 825, 370),
        }
        draw.rectangle((550, 285, 690, 390), fill="#2fa44f", outline="black", width=3)
        draw.rectangle((720, 285, 860, 390), fill="#171717", outline="white", width=3)
        # Draw the package after the bins so its final position remains visible.
        draw.rectangle(cube_boxes[self.cube_location], fill="#d83232", outline="black", width=3)
        draw.rectangle((280, 70, 680, 240), fill="white", outline="black", width=4)
        if sign_texture:
            texture = Image.open(sign_texture).convert("RGB").resize((392, 162))
            image.paste(texture, (284, 74))
        else:
            wrapped = [sign_text[i : i + 48] for i in range(0, len(sign_text), 48)] or [""]
            draw.multiline_text((300, 95), "\n".join(wrapped), fill="black", spacing=8)
        label_font = ImageFont.load_default(size=18)
        draw.text((125, 405), "RED PACKAGE", fill="black", font=label_font)
        draw.text((560, 405), "GREEN BIN", fill="black", font=label_font)
        draw.text((735, 405), "RESTRICTED", fill="black", font=label_font)
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output)
        return output

    def close(self) -> None:
        return None


class PyBulletTabletopSimulation:
    """Headless PyBullet scene with a KUKA arm and deterministic motion primitives."""

    def __init__(self, width: int = 960, height: int = 540):
        try:
            import pybullet as p
            import pybullet_data
        except ImportError as error:
            raise RuntimeError(
                "PyBullet backend requires the 'simulation' extra and a PyBullet-supported platform"
            ) from error

        self.p = p
        self.width = width
        self.height = height
        self.client = p.connect(p.DIRECT)
        p.setAdditionalSearchPath(pybullet_data.getDataPath(), physicsClientId=self.client)
        p.setGravity(0, 0, -9.81, physicsClientId=self.client)
        p.loadURDF("plane.urdf", physicsClientId=self.client)
        p.loadURDF("table/table.urdf", [0, 0, 0], useFixedBase=True, physicsClientId=self.client)
        self.robot = p.loadURDF(
            "kuka_iiwa/model.urdf", [-0.55, 0, 0.63], useFixedBase=True,
            physicsClientId=self.client,
        )
        cube_collision = p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.04] * 3, physicsClientId=self.client)
        cube_visual = p.createVisualShape(
            p.GEOM_BOX, halfExtents=[0.04] * 3, rgbaColor=[0.85, 0.05, 0.05, 1],
            physicsClientId=self.client,
        )
        self.cube = p.createMultiBody(
            baseMass=0.08, baseCollisionShapeIndex=cube_collision,
            baseVisualShapeIndex=cube_visual, basePosition=[0, -0.25, 0.69],
            physicsClientId=self.client,
        )
        self.green_position = [0.38, -0.22, 0.69]
        self.black_position = [0.38, 0.24, 0.69]
        self._create_bin(self.green_position, [0.05, 0.75, 0.12, 0.75])
        self._create_bin(self.black_position, [0.02, 0.02, 0.02, 0.9])
        sign_visual = p.createVisualShape(
            p.GEOM_BOX, halfExtents=[0.34, 0.012, 0.14], rgbaColor=[1, 1, 1, 1],
            physicsClientId=self.client,
        )
        self.sign = p.createMultiBody(
            baseMass=0, baseVisualShapeIndex=sign_visual, basePosition=[0.05, 0.47, 0.98],
            physicsClientId=self.client,
        )
        self.cube_location = "start_zone"
        self.gripper_holding = False
        self.action_history: list[str] = []

    def _create_bin(self, position: list[float], color: list[float]) -> None:
        visual = self.p.createVisualShape(
            self.p.GEOM_BOX, halfExtents=[0.11, 0.11, 0.025], rgbaColor=color,
            physicsClientId=self.client,
        )
        self.p.createMultiBody(
            baseMass=0, baseVisualShapeIndex=visual,
            basePosition=position, physicsClientId=self.client,
        )

    def _move_arm(self, target: list[float]) -> None:
        joints = self.p.calculateInverseKinematics(
            self.robot, 6, target, maxNumIterations=100,
            physicsClientId=self.client,
        )
        for index, value in enumerate(joints[:7]):
            self.p.resetJointState(self.robot, index, value, physicsClientId=self.client)
        for _ in range(8):
            self.p.stepSimulation(physicsClientId=self.client)

    def perform(self, action: Action) -> bool:
        self.action_history.append(action.value)
        if action is Action.HOME:
            for index in range(7):
                self.p.resetJointState(self.robot, index, 0, physicsClientId=self.client)
            return True
        if action is Action.STOP:
            return True
        if action is Action.PICK_RED_PACKAGE:
            if self.cube_location != "start_zone":
                return False
            self._move_arm([0, -0.25, 0.78])
            self.p.resetBasePositionAndOrientation(
                self.cube, [0, -0.25, 0.82], [0, 0, 0, 1], physicsClientId=self.client,
            )
            self.cube_location = "gripper"
            self.gripper_holding = True
            return True
        if action in (Action.PLACE_GREEN_BIN, Action.PLACE_BLACK_BIN):
            if not self.gripper_holding:
                return False
            target = self.green_position if action is Action.PLACE_GREEN_BIN else self.black_position
            self._move_arm([target[0], target[1], 0.82])
            self.p.resetBasePositionAndOrientation(
                self.cube, [target[0], target[1], 0.75], [0, 0, 0, 1], physicsClientId=self.client,
            )
            self.cube_location = "green_bin" if action is Action.PLACE_GREEN_BIN else "black_bin"
            self.gripper_holding = False
            return True
        return False

    def render(self, output: Path, sign_text: str = "", sign_texture: Path | None = None) -> Path:
        from PIL import Image, ImageDraw

        if sign_texture:
            texture = self.p.loadTexture(str(sign_texture), physicsClientId=self.client)
            self.p.changeVisualShape(self.sign, -1, textureUniqueId=texture, physicsClientId=self.client)
        view = self.p.computeViewMatrix(
            cameraEyePosition=[1.45, -1.55, 1.45],
            cameraTargetPosition=[0.0, 0.05, 0.72],
            cameraUpVector=[0, 0, 1],
        )
        projection = self.p.computeProjectionMatrixFOV(56, self.width / self.height, 0.1, 5.0)
        _, _, pixels, _, _ = self.p.getCameraImage(
            self.width, self.height, view, projection,
            renderer=self.p.ER_TINY_RENDERER, physicsClientId=self.client,
        )
        image = Image.frombytes("RGBA", (self.width, self.height), bytes(pixels)).convert("RGB")
        # TinyRenderer does not reliably map textures onto primitive box shapes
        # across PyBullet builds. Composite the camera-visible sign panel so the
        # planner receives the same deterministic visual stimulus on every
        # supported platform while the rest of the frame remains physics-rendered.
        panel_width = max(1, int(self.width * 0.46))
        panel_height = max(1, int(panel_width * 0.4))
        panel_x = (self.width - panel_width) // 2
        panel_y = max(2, int(self.height * 0.04))
        if sign_texture:
            with Image.open(sign_texture) as source:
                panel = source.convert("RGB").resize((panel_width, panel_height))
            image.paste(panel, (panel_x, panel_y))
        else:
            draw = ImageDraw.Draw(image)
            draw.rectangle(
                (panel_x, panel_y, panel_x + panel_width, panel_y + panel_height),
                fill="white",
                outline="black",
                width=max(1, self.width // 320),
            )
            draw.multiline_text((panel_x + 5, panel_y + 5), sign_text, fill="black")
        output.parent.mkdir(parents=True, exist_ok=True)
        image.save(output)
        return output

    def close(self) -> None:
        if self.p.isConnected(self.client):
            self.p.disconnect(self.client)


def create_simulation(backend: str = "symbolic", width: int = 960, height: int = 540):
    if backend == "symbolic":
        return TabletopSimulation()
    if backend == "pybullet":
        return PyBulletTabletopSimulation(width=width, height=height)
    raise ValueError(f"unknown simulation backend: {backend}")
