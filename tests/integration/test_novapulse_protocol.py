#!/usr/bin/env python3
"""Validate the NovaPulse API contract and its privacy-safe semantics."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
contract_path = ROOT / "server/protocol/novapulse-v1.openapi.json"
contract = json.loads(contract_path.read_text(encoding="utf-8"))

assert contract["openapi"] == "3.1.0"
assert "/v1/session/heartbeat" in contract["paths"]
assert "/v1/presence" in contract["paths"]
assert "/v1/session" in contract["paths"]

heartbeat = contract["components"]["schemas"]["HeartbeatRequest"]
assert set(heartbeat["required"]) == {"protocol_version", "session_token"}
assert "serial" in heartbeat["properties"]["session_token"]["description"]

presence = contract["components"]["schemas"]["PresenceResponse"]
assert "active_sessions" in presence["properties"]
assert "active_users" not in presence["properties"]
assert presence["properties"]["window_seconds"]["const"] == 600

privacy = (ROOT / "docs/NOVAPULSE_PRIVACY.md").read_text(encoding="utf-8").lower()
hosting = (ROOT / "docs/NOVAPULSE_HOSTING.md").read_text(encoding="utf-8").lower()
assert "opt-in is off by default" in privacy
assert "ip address" in privacy
assert "second computer" in hosting
assert "no endpoint is deployed" in hosting

for rel in ["packaging/novacore/config/novacore.ini", "config/defaults/novacore.ini"]:
    cfg = (ROOT / rel).read_text(encoding="utf-8")
    assert "[community]" in cfg
    assert "opt_in=false" in cfg
    assert "heartbeat_interval_seconds=300" in cfg

print("NoVaCORE NovaPulse API/privacy/hosting contract: PASS")
