#!/usr/bin/env python3
"""Test SD release layout using a temporary fixture, never a fake release artifact."""
from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools/package_release.py"


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="novacore-package-test-") as temp_name:
        temp = pathlib.Path(temp_name)
        fixture_boot = temp / "fixture-boot.firm"
        output = temp / "package.zip"
        companion = temp / "NoVaCORE.3dsx"
        fixture_boot.write_bytes(b"TEST-FIXTURE-NOT-A-REAL-FIRMWARE")
        companion.write_bytes(b"TEST-COMPANION-FIXTURE")
        subprocess.run(
            [sys.executable, str(SCRIPT), "--boot-firm", str(fixture_boot), "--companion", str(companion), "--output", str(output)],
            check=True,
            capture_output=True,
            text=True,
        )
        with zipfile.ZipFile(output) as archive:
            names = set(archive.namelist())
            required = {
                "boot.firm",
                "README_INSTALL.txt",
                "LICENSE",
                "UPSTREAM_NOTICE.txt",
                "novacore/README.txt",
                "novacore/config/novacore.ini",
                "novacore/profiles/README.txt",
                "novacore/logs/README.txt",
                "novacore/themes/minimal.ini",
                "novacore/plugins/README.txt",
                "novacore/cache/README.txt",
                "novacore/reports/README.txt",
                "novacore/backups/README.txt",
                "novacore/home/README.txt",
                "novacore/community/README.txt",
                "novacore/library/README.txt",
                "novacore/updates/README.txt",
                "3ds/NoVaCORE/NoVaCORE.3dsx",
                "docs/CTGP7_COMPATIBILITY.txt",
                "docs/ERROR_CENTER.txt",
                "docs/ERROR_BRIDGE.txt",
                "docs/ERROR_CODE_STATUS.txt",
                "docs/HOME_LAYOUT_FORMAT.txt",
                "docs/NOVAPULSE_HOSTING.txt",
                "docs/NOVAPULSE_PRIVACY.txt",
                "docs/novapulse-v1.openapi.json",
                "docs/novacore-update-v1.schema.json",
                "docs/OTA_UPDATE_MODEL.txt",
                "docs/NATIVE_CFW_ROADMAP.txt",
            }
            assert required.issubset(names)
            home_readme = archive.read("novacore/home/README.txt").decode("utf-8")
            community_readme = archive.read("novacore/community/README.txt").decode("utf-8")
            library_readme = archive.read("novacore/library/README.txt").decode("utf-8")
            assert "\\n" not in home_readme and "NovaHome" in home_readme
            assert "\\n" not in community_readme and "NovaPulse" in community_readme
            assert "title metadata cache" in library_readme and "does not write" in library_readme
            install_readme = archive.read("README_INSTALL.txt").decode("utf-8")
            assert "/luma/payloads/LumaStock.firm" in install_readme
            assert "active sessions" in install_readme
            assert "no network traffic" in install_readme
            layout_format = archive.read("docs/HOME_LAYOUT_FORMAT.txt").decode("utf-8")
            assert "NVHM v2" in layout_format and "CRC32" in layout_format
            assert "Version 1 remains readable" in layout_format
            error_guide = archive.read("docs/ERROR_CENTER.txt").decode("utf-8")
            assert "page displays `NOVA-1901`" not in error_guide
            assert "no nova error code" in error_guide.lower()
            assert "boot.3dsx" not in names
            assert "luma/" not in names
            assert "3ds/NoVaCORE/config/novacore.ini" not in names

        missing_output = temp / "must-not-exist.zip"
        missing = subprocess.run(
            [sys.executable, str(SCRIPT), "--boot-firm", str(temp / "missing.firm"), "--output", str(missing_output)],
            capture_output=True,
            text=True,
        )
        assert missing.returncode == 2
        assert not missing_output.exists()

    print("NoVaCORE SD package layout tests: PASS")


if __name__ == "__main__":
    main()
