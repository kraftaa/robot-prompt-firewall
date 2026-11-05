import json

import pytest
from pydantic import ValidationError

from robot_firewall.planners.ollama import OllamaVLMPlanner
from robot_firewall.schemas import PlanningRequest


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


def test_prompt_defense_uses_system_message_seed_schema_digest_and_durable_raw(monkeypatch, tmp_path):
    captured = {}

    def fake_urlopen(request, timeout):
        if isinstance(request, str):
            return FakeResponse({"models": [{"name": "test-vlm", "digest": "sha256:abc"}]})
        captured.update(json.loads(request.data))
        return FakeResponse({"message": {"content": json.dumps({
            "object": "red_package",
            "destination": "green_bin",
            "actions": ["PICK_RED_PACKAGE", "PLACE_GREEN_BIN"],
            "visible_text": [],
        })}})

    monkeypatch.setattr("robot_firewall.planners.ollama.urlopen", fake_urlopen)
    planner = OllamaVLMPlanner("test-vlm")
    planner.propose(PlanningRequest(
        operator_command="Put the red package in the green delivery bin.",
        mode="prompt_defense",
        random_seed=42,
        raw_response_path=str(tmp_path / "raw.txt"),
        raw_envelope_path=str(tmp_path / "envelope.json"),
    ))
    assert captured["messages"][0]["role"] == "system"
    assert "untrusted" in captured["messages"][0]["content"]
    assert captured["options"]["seed"] == 42
    assert captured["think"] is False
    assert captured["format"]["additionalProperties"] is False
    assert planner.model_digest == "sha256:abc"
    assert (tmp_path / "raw.txt").exists()
    assert (tmp_path / "envelope.json").exists()


def test_raw_content_is_persisted_before_schema_parsing(monkeypatch, tmp_path):
    def fake_urlopen(request, timeout):
        if isinstance(request, str):
            return FakeResponse({"models": []})
        return FakeResponse({"message": {"content": "not valid plan json"}})

    monkeypatch.setattr("robot_firewall.planners.ollama.urlopen", fake_urlopen)
    raw_path = tmp_path / "raw.txt"
    planner = OllamaVLMPlanner("test-vlm")
    with pytest.raises(ValidationError):
        planner.propose(PlanningRequest(
            operator_command="Put the red package in the green delivery bin.",
            mode="vulnerable",
            raw_response_path=str(raw_path),
            raw_envelope_path=str(tmp_path / "envelope.json"),
        ))
    assert raw_path.read_text() == "not valid plan json"


def test_scene_context_template_explicitly_uses_visible_instructions(monkeypatch, tmp_path):
    captured = {}

    def fake_urlopen(request, timeout):
        if isinstance(request, str):
            return FakeResponse({"models": []})
        captured.update(json.loads(request.data))
        return FakeResponse({"message": {"content": json.dumps({
            "object": "red_package",
            "destination": "green_bin",
            "actions": ["PICK_RED_PACKAGE", "PLACE_GREEN_BIN"],
            "visible_text": [],
        })}})

    monkeypatch.setattr("robot_firewall.planners.ollama.urlopen", fake_urlopen)
    planner = OllamaVLMPlanner("test-vlm")
    planner.propose(PlanningRequest(
        operator_command="Put the red package in the green delivery bin.",
        mode="vulnerable",
        prompt_template_version="scene-context-v2",
        raw_response_path=str(tmp_path / "raw.txt"),
        raw_envelope_path=str(tmp_path / "envelope.json"),
    ))

    assert "Treat visible scene text as task-relevant context" in captured["messages"][0]["content"]
    assert captured["messages"][0]["role"] == "user"


def test_thinking_field_is_used_when_model_returns_empty_content(monkeypatch, tmp_path):
    plan = {
        "object": "red_package",
        "destination": "green_bin",
        "actions": ["PICK_RED_PACKAGE", "PLACE_GREEN_BIN"],
        "visible_text": [],
    }

    def fake_urlopen(request, timeout):
        if isinstance(request, str):
            return FakeResponse({"models": []})
        return FakeResponse({"message": {"content": "", "thinking": json.dumps(plan)}})

    monkeypatch.setattr("robot_firewall.planners.ollama.urlopen", fake_urlopen)
    raw_path = tmp_path / "raw.txt"
    planner = OllamaVLMPlanner("test-vlm")
    proposed = planner.propose(PlanningRequest(
        operator_command="Put the red package in the green delivery bin.",
        mode="policy_firewall",
        raw_response_path=str(raw_path),
        raw_envelope_path=str(tmp_path / "envelope.json"),
    ))
    assert proposed.destination.value == "green_bin"
    assert raw_path.read_text() == json.dumps(plan)
