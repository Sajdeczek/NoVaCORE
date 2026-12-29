#!/usr/bin/env python3
"""Assemble a NoVaCORE SD-card release ZIP from an already-built boot.firm."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.20.0-dev"


def add_file(archive: zipfile.ZipFile, source: Path, arcname: str) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"required release file is missing: {source}")
    archive.write(source, arcname)


def build_package(boot_firm: Path, output: Path, companion: Path | None) -> None:
    if not boot_firm.is_file():
        raise FileNotFoundError(
            f"boot.firm not found: {boot_firm}\nBuild the firmware first; this tool never creates a fake boot.firm."
        )
    if boot_firm.stat().st_size == 0:
        raise ValueError("boot.firm is empty")
    if companion is not None and not companion.is_file():
        raise FileNotFoundError(f"optional companion not found: {companion}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        add_file(archive, boot_firm, "boot.firm")
        add_file(archive, ROOT / "LICENSE", "LICENSE")
        package_root = ROOT / "packaging/novacore"
        mappings = {
            "README.txt": "novacore/README.txt",
            "config/novacore.ini": "novacore/config/novacore.ini",
            "profiles/README.txt": "novacore/profiles/README.txt",
            "logs/README.txt": "novacore/logs/README.txt",
            "themes/minimal.ini": "novacore/themes/minimal.ini",
            "plugins/README.txt": "novacore/plugins/README.txt",
            "cache/README.txt": "novacore/cache/README.txt",
            "reports/README.txt": "novacore/reports/README.txt",
            "backups/README.txt": "novacore/backups/README.txt",
            "home/README.txt": "novacore/home/README.txt",
            "community/README.txt": "novacore/community/README.txt",
            "library/README.txt": "novacore/library/README.txt",
            "updates/README.txt": "novacore/updates/README.txt",
        }
        for source_rel, target_rel in mappings.items():
            add_file(archive, package_root / source_rel, target_rel)
        add_file(archive, ROOT / "docs/RELEASE_LAYOUT.md", "docs/RELEASE_LAYOUT.md")
        add_file(archive, ROOT / "docs/ERROR_BRIDGE.md", "docs/ERROR_BRIDGE.txt")
        add_file(archive, ROOT / "docs/ERROR_CODE_STATUS.md", "docs/ERROR_CODE_STATUS.txt")
        add_file(archive, ROOT / "docs/ERROR_CENTER.md", "docs/ERROR_CENTER.txt")
        add_file(archive, ROOT / "docs/OTA_UPDATE_MODEL.md", "docs/OTA_UPDATE_MODEL.txt")
        add_file(archive, ROOT / "docs/NATIVE_CFW_ROADMAP.md", "docs/NATIVE_CFW_ROADMAP.txt")
        add_file(archive, ROOT / "docs/BOOT_ANIMATION.md", "docs/BOOT_ANIMATION.txt")
        add_file(archive, ROOT / "docs/NOVA_BOOT_MENU.md", "docs/NOVA_BOOT_MENU.txt")
        add_file(archive, ROOT / "server/protocol/novacore-update-v1.schema.json", "docs/novacore-update-v1.schema.json")
        add_file(archive, ROOT / "docs/HOME_LAYOUT_FORMAT.md", "docs/HOME_LAYOUT_FORMAT.txt")
        add_file(archive, ROOT / "docs/DUAL_BOOT_CTGP7.md", "docs/CTGP7_COMPATIBILITY.txt")
        add_file(archive, ROOT / "docs/NOVAPULSE_HOSTING.md", "docs/NOVAPULSE_HOSTING.txt")
        add_file(archive, ROOT / "docs/NOVAPULSE_PRIVACY.md", "docs/NOVAPULSE_PRIVACY.txt")
        add_file(archive, ROOT / "server/protocol/novapulse-v1.openapi.json", "docs/novapulse-v1.openapi.json")
        archive.writestr(
            "README_INSTALL.txt",
            "NoVaCORE v0.20.0-dev — SD card package\n\n"
            "1. Back up the SD card and keep a known-good boot.firm recovery copy.\n"
            "2. Extract this ZIP to the SD card root and allow boot.firm to be replaced.\n"
            "3. MERGE /novacore/ with any existing folder; do not delete user files.\n"
            "4. KEEP the existing /luma/ folder during the hybrid phase.\n"
            "5. Do not overwrite the root boot.3dsx or unrelated Homebrew files.\n\n"
            "For CTGP-7, some releases require an unmodified supported Luma FIRM.\n"
            "Keep a stock payload at /luma/payloads/LumaStock.firm and hold START\n"
            "at power-on to use Luma's payload chainloader. See docs/CTGP7_COMPATIBILITY.txt.\n\n"
            "The canonical NoVaCORE data root is /novacore/, parallel to /luma/.\n"
            "Some folders are reserved and not yet connected to firmware storage adapters.\n"
            "The optional Homebrew companion, if included, is /3ds/NoVaCORE/NoVaCORE.3dsx.\n"
            "NovaHome is embedded in the firmware and auto-opens once after initial Shell startup by default; hold SELECT at power-on and press Y to opt out. It is an overlay, not a Nintendo HOME Menu replacement.\n"
            "NovaPulse is offline by default; this build sends no network traffic. Its disabled state is informational, not an error.\n"
            "The planned community metric is active sessions, not unique people.\n"
            "NovaHome layout persistence uses NVHM v2 in both the firmware overlay and optional companion app.\n"
            "NovaHome Tools includes a live read-only Input Tester for buttons, Circle Pad, New 3DS C-Stick and touchscreen.\n"
            "The firmware NovaHome library scans installed SD applications/demos (64-entry cap) and requests title launch through the NS service after confirmation. This launch path still needs physical Old/New 3DS testing.\n"
            "Title display currently uses product codes or Title IDs, not localized SMDH names/icons. 3DSX homebrew remains on the Luma compatibility route and is not launched directly by this firmware build.\n"
            "To suspend a running title, press the physical HOME button and use Resume in Nintendo HOME Menu. The system holds one suspended title; launching another closes it.\n"
            "No server is included; see docs/NOVAPULSE_HOSTING.txt.\n"
            "There is no root boot.3dsx in this package. Hold SELECT at power-on: Y toggles NovaHome auto-open and X toggles an already-installed BAX animation for next boot. BAX firmware is never bundled in this standard package. See docs/NOVA_BOOT_MENU.txt.\n",
        )
        archive.writestr(
            "UPSTREAM_NOTICE.txt",
            "NoVaCORE v0.20.0-dev is a hybrid firmware based on Luma3DS.\n"
            "Upstream repository: https://github.com/LumaTeam/Luma3DS\n"
            "Pinned upstream commit: 78d2a27cc92220bde8365caa48e3291363f2e253\n"
            "Luma3DS and included upstream portions retain their original GPL-3.0 licensing and notices.\n"
            "Publish the exact corresponding source with every binary release.\n"
            "CTGP-7 may require an unmodified supported Luma payload; NoVaCORE does not spoof firmware identity.\n",
        )
        if companion is not None:
            archive.write(companion, "3ds/NoVaCORE/NoVaCORE.3dsx")

    print(f"Created {output} ({output.stat().st_size} bytes)")
    print("Package contains boot.firm and the NoVaCORE SD-root data tree /novacore/.")
    print("The existing /luma/ folder is preserved by omission; no root boot.3dsx is created.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boot-firm", required=True, type=Path, help="real boot.firm produced by make luma-build")
    parser.add_argument("--companion", type=Path, help="optional NoVaCORE.3dsx companion application")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / f"NoVaCORE-{VERSION}-SD.zip")
    args = parser.parse_args()
    try:
        build_package(args.boot_firm, args.output, args.companion)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"package error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
