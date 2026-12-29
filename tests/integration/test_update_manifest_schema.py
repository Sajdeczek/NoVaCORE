#!/usr/bin/env python3
"""Validate the NoVaCORE update schema and example without optional packages."""
from __future__ import annotations
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def main() -> None:
    schema = json.loads((ROOT / "server/protocol/novacore-update-v1.schema.json").read_text(encoding="utf-8"))
    example = json.loads((ROOT / "packaging/update/manifest.example.json").read_text(encoding="utf-8"))
    assert schema["$schema"].endswith("2020-12/schema")
    assert schema["additionalProperties"] is False
    assert "signature" in schema["required"]
    assert example["schema"] == 1
    assert example["channel"] in {"stable", "beta", "dev"}
    assert set(example["models"]).issubset({"old3ds", "new3ds"})
    assert example["package"]["kind"] == "complete-sd-zip"
    assert example["package"]["url"].startswith("https://")
    assert re.fullmatch(r"[0-9a-fA-F]{64}", example["package"]["sha256"])
    assert example["signature"]["algorithm"] == "Ed25519"
    assert re.fullmatch(r"[0-9a-fA-F]{128}", example["signature"]["value"])
    assert re.fullmatch(r"[A-Za-z0-9._-]{1,23}", example["signature"]["key_id"])
    assert "example.invalid" in example["package"]["url"]  # placeholder is intentionally not deployable
    print("NoVaCORE update manifest schema/example tests: PASS")

if __name__ == "__main__":
    main()
