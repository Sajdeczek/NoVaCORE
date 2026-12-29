#!/usr/bin/env python3
"""Sanity-check retained, dormant NoVa wordmark artwork assets."""
from __future__ import annotations

import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BOOT = ROOT / "assets/boot"


def main() -> None:
    required = [
        "novacore_intro_preview.gif",
        "novacore_intro.mp4",
        "novacore_intro.ivf",
        "novacore_splash_reference.png",
        "novacore_wordmark.svg",
    ]
    for name in required:
        path = BOOT / name
        assert path.is_file() and path.stat().st_size > 100, f"missing/empty: {name}"

    with Image.open(BOOT / "novacore_splash_reference.png") as image:
        assert image.size == (400, 240), f"unexpected splash reference size: {image.size}"
        assert image.convert("RGB").getpixel((0, 0)) == (0, 0, 0), "splash background is not pure black"

    with Image.open(BOOT / "novacore_intro_preview.gif") as image:
        assert image.size == (400, 240), f"unexpected GIF size: {image.size}"
        assert getattr(image, "n_frames", 1) > 5, "preview GIF does not contain enough frames"
        image.seek(image.n_frames - 1)
        assert image.convert("RGB").getpixel((0, 0)) == (0, 0, 0), "GIF background is not pure black"

    ivf = (BOOT / "novacore_intro.ivf").read_bytes()
    assert ivf[:4] == b"DKIF", "not an IVF container"
    assert ivf[8:12] == b"VP80", "expected VP8 IVF for broad BAX converter support"
    width, height = struct.unpack_from("<HH", ivf, 12)
    assert (width, height) == (400, 240), f"unexpected IVF dimensions: {width}x{height}"

    svg = (BOOT / "novacore_wordmark.svg").read_text(encoding="utf-8")
    assert "<svg" in svg and "<title>NoVa</title>" in svg
    assert '#000000' in svg
    assert "CUSTOM FIRMWARE" not in svg
    assert "NINTENDO 3DS" not in svg

    # Boot artwork is intentionally dormant: the default firmware target must
    # not invoke animation generation or a separate BAX stage.
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    firmware = (ROOT / "firmware/luma/patches/0001-add-novacore-rosalina-submenu.patch").read_text(encoding="utf-8")
    assert "all: firmware" in makefile
    default_build = makefile.split("firmware:", 1)[1].split("luma-fetch:", 1)[0]
    assert "boot-animation" not in default_build
    assert "bax-animation" not in default_build
    assert "novacore_intro" not in firmware
    assert ".bax" not in firmware

    print("Dormant NoVa artwork asset sanity tests: PASS")


if __name__ == "__main__":
    main()
