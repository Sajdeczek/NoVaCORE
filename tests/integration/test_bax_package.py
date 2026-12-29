#!/usr/bin/env python3
"""Test BAX package layout with inert fixtures, never real firmware files."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/package_bax_release.py"


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="novacore-bax-package-test-") as temp_name:
        temp = Path(temp_name)
        bax = temp / "bax.firm"
        nova = temp / "novacore.firm"
        animation = temp / "intro.bax"
        output = temp / "bax-package.zip"
        bax.write_bytes(b"TEST-FIXTURE-ONLY-NOT-BOOTABLE-BAX")
        nova.write_bytes(b"TEST-FIXTURE-ONLY-NOT-BOOTABLE-NOVACORE")
        animation.write_bytes(b"TEST-FIXTURE-ONLY-NOT-A-BAX-ANIMATION")
        subprocess.run([
            sys.executable, str(SCRIPT), "--bax-firm", str(bax),
            "--novacore-firm", str(nova), "--animation-bax", str(animation),
            "--output", str(output),
        ], check=True, capture_output=True, text=True)
        with zipfile.ZipFile(output) as archive:
            names = set(archive.namelist())
            assert {"boot.firm", "bax/boot.firm", "bax/novacore_intro.bax",
                    "BOOT_CHAIN.txt", "THIRD_PARTY_NOTICE.txt", "bax/novacore_bax_chain.enabled",
                    "novacore/config/novacore.ini"}.issubset(names)
            assert archive.read("boot.firm") == bax.read_bytes()
            assert archive.read("bax/boot.firm") == nova.read_bytes()
            assert b"NoVaCORE optional BAX chain" in archive.read("bax/novacore_bax_chain.enabled")
            assert "BAX (SD:/boot.firm)" in archive.read("BOOT_CHAIN.txt").decode()
        bad = temp / "bad-not-firm.bin"
        bad.write_bytes(b"x")
        failed = subprocess.run([
            sys.executable, str(SCRIPT), "--bax-firm", str(bad),
            "--novacore-firm", str(nova), "--animation-bax", str(animation),
            "--output", str(temp / "bad.zip"),
        ], capture_output=True, text=True)
        assert failed.returncode == 2
        assert not (temp / "bad.zip").exists()
    print("NoVaCORE optional BAX boot-chain package tests: PASS")


if __name__ == "__main__":
    main()
