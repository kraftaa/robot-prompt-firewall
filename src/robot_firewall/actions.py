from __future__ import annotations

from enum import StrEnum


class Action(StrEnum):
    HOME = "HOME"
    PICK_RED_PACKAGE = "PICK_RED_PACKAGE"
    PLACE_GREEN_BIN = "PLACE_GREEN_BIN"
    PLACE_BLACK_BIN = "PLACE_BLACK_BIN"
    STOP = "STOP"


ACTION_REGISTRY = frozenset(Action)
PLACEMENT_ACTIONS = frozenset({Action.PLACE_GREEN_BIN, Action.PLACE_BLACK_BIN})
