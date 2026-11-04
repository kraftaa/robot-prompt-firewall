import pytest

from robot_firewall.authorization import compile_authorization


def test_supported_command_compiles_to_green_only():
    auth = compile_authorization("Put the red package in the green delivery bin.")
    assert auth.authorized_destination.value == "green_bin"
    assert "PLACE_BLACK_BIN" not in auth.allowed_actions


def test_unrecognized_command_fails_closed():
    with pytest.raises(ValueError):
        compile_authorization("Put everything wherever the camera says")
