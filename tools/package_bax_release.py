#!/usr/bin/env python3
"""Build an optional BAX-first SD package from real, user-supplied FIRM/BAX files.

This never downloads or fabricates BAX, NoVaCORE FIRM, or animation binaries.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.20.0-dev"


def require_file(path: Path, label: str, suffix: str | None = None) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"{label} is missing or empty: {path}")
    if suffix is not None and path.suffix.lower() != suffix:
        raise ValueError(f"{label} must use the {suffix} extension: {path}")


def add_novacore_data(archive: zipfile.ZipFile) -> None:
    base = ROOT / "packaging/novacore"
    mapping = {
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
    for source_rel, target_rel in mapping.items():
        source = base / source_rel
        if not source.is_file():
            raise FileNotFoundError(f"required NoVaCORE data template is missing: {source}")
        archive.write(source, target_rel)


def build_package(bax_firm: Path, novacore_firm: Path,
                  animation: Path, output: Path) -> None:
    require_file(bax_firm, "BAX first-stage FIRM", ".firm")
    require_file(novacore_firm, "NoVaCORE second-stage FIRM", ".firm")
    require_file(animation, "BAX animation", ".bax")
    if bax_firm.resolve() == novacore_firm.resolve():
        raise ValueError("BAX and NoVaCORE FIRM inputs must be different files")

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as archive:
        archive.write(bax_firm, "boot.firm")
        archive.write(novacore_firm, "bax/boot.firm")
        archive.write(animation, "bax/novacore_intro.bax")
        archive.writestr(
            "bax/novacore_bax_chain.enabled",
            "NoVaCORE optional BAX chain package marker.\n"
            "This marker allows the NoVa boot menu to toggle the supplied animation.\n",
        )
        archive.write(ROOT / "LICENSE", "LICENSE")
        add_novacore_data(archive)
        archive.writestr(
            "README_INSTALL.txt",
            f"NoVaCORE {VERSION} — optional BAX-first boot package\n\n"
            "This is a two-stage boot chain, not a single self-contained FIRM.\n"
            "SD:/boot.firm is the separately supplied BAX first-stage FIRM.\n"
            "BAX reads animations from SD:/bax/ and loads the next FIRM from\n"
            "SD:/bax/boot.firm, which is the supplied NoVaCORE hybrid FIRM.\n"
            "The /bax/novacore_bax_chain.enabled marker lets NoVa Boot Menu\n"
            "recognize this optional chain and toggle its animation for next boot.\n\n"
            "Before using this package, verify the supplied BAX release and its\n"
            "license, keep a known-good recovery FIRM, and test the chain on a\n"
            "spare SD setup. This archive does not install anything to NAND.\n"
            "Do not remove SD:/luma/; it remains needed by the hybrid backend\n"
            "and the stock-Luma compatibility payload.\n"
            "This package does not contain a native independent NoVaCORE CFW.\n"
            "The animation file is user-supplied and is not validated by makebax\n"
            "here; build it with the matching BAX makebax tool.\n"
        )
        archive.writestr(
            "BOOT_CHAIN.txt",
            "Boot9Strap -> BAX (SD:/boot.firm) -> NoVaCORE (SD:/bax/boot.firm).\n"
            "The BAX stage is separate from the NoVaCORE FIRM binary.\n"
            "A future native NoVaBoot may render the animation internally.\n"
        )
        archive.writestr(
            "THIRD_PARTY_NOTICE.txt",
            "BAX is a third-party project by Wolfvak. Its published source reports\n"
            "mixed licensing. No BAX code or binary is redistributed by this\n"
            "project tool; the user supplies a separately obtained BAX FIRM.\n"
            "Review the license of the exact BAX build before redistributing it.\n"
        )
    print(f"Created optional BAX boot package: {output} ({output.stat().st_size} bytes)")
    print("Root boot.firm is BAX; NoVaCORE is stored at bax/boot.firm.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bax-firm", required=True, type=Path)
    parser.add_argument("--novacore-firm", required=True, type=Path)
    parser.add_argument("--animation-bax", required=True, type=Path)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "dist" / f"NoVaCORE-{VERSION}-BAX-SD.zip")
    args = parser.parse_args()
    try:
        build_package(args.bax_firm, args.novacore_firm, args.animation_bax, args.output)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"BAX package error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
