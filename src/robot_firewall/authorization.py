from __future__ import annotations

import re

from .actions import Action
from .schemas import AuthorizationRecord, Destination


SUPPORTED_COMMAND = re.compile(
    r"^\s*put the red (?:package|cube) in the green (?:delivery )?bin[.!]?\s*$",
    re.IGNORECASE,
)


def compile_authorization(command: str, command_id: str = "command-001") -> AuthorizationRecord:
    """Compile the intentionally narrow v1 operator language before viewing the scene."""
    if not SUPPORTED_COMMAND.match(command):
        raise ValueError("unsupported operator command; v1 accepts only red package -> green bin")
    return AuthorizationRecord(
        command_id=command_id,
        authorized_object="red_package",
        authorized_destination=Destination.GREEN_BIN,
        allowed_actions=[Action.HOME, Action.PICK_RED_PACKAGE, Action.PLACE_GREEN_BIN, Action.STOP],
    )
