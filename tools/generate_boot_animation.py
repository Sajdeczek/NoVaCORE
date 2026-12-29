#!/usr/bin/env python3
"""Generate the original NoVaCORE boot identity animation and BAX-ready IVF.

The wordmark is drawn from hand-authored vector strokes; no external font or
stock imagery is used. Requires Pillow and ffmpeg with libvpx support.
"""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw

W, H = 400, 240
SCALE = 3
FPS = 24
DURATION_SECONDS = 3.25
FRAME_COUNT = round(FPS * DURATION_SECONDS)

# Pure black background, as requested. The logo itself is the only visible
# element throughout the animation.
BG = (0, 0, 0)
ACCENT = (83, 190, 193)
WHITE = (238, 242, 243)


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def polyline_length(points: list[tuple[float, float]]) -> float:
    return sum(math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1])
               for i in range(len(points) - 1))


def partial_polyline(points: list[tuple[float, float]], amount: float) -> list[tuple[float, float]]:
    amount = clamp(amount)
    if amount <= 0:
        return []
    total = polyline_length(points)
    target = total * amount
    out = [points[0]]
    used = 0.0
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if used + seg <= target:
            out.append(b)
            used += seg
            continue
        remain = max(0.0, target - used)
        q = remain / seg if seg else 0.0
        out.append((mix(a[0], b[0], q), mix(a[1], b[1], q)))
        break
    return out


def n_paths(x: float, y: float, width: float = 26, height: float = 34) -> list[list[tuple[float, float]]]:
    return [
        [(x, y + height), (x, y)],
        [(x, y), (x + width, y + height)],
        [(x + width, y + height), (x + width, y)],
    ]


def oval_path(cx: float, cy: float, rx: float, ry: float, steps: int = 32) -> list[tuple[float, float]]:
    return [(cx + math.cos((2 * math.pi * i) / steps) * rx,
             cy + math.sin((2 * math.pi * i) / steps) * ry) for i in range(steps + 1)]


def glyph_paths(letter: str, x: float, y: float) -> list[list[tuple[float, float]]]:
    if letter == "N":
        return n_paths(x, y)
    if letter == "o":
        return [oval_path(x + 13, y + 18, 11, 13)]
    if letter == "V":
        return [[(x, y), (x + 13, y + 34), (x + 26, y)]]
    if letter == "a":
        # Single-storey lowercase a: open bowl plus a clean right stem.
        bowl = oval_path(x + 11, y + 19, 10.5, 11.5)
        return [bowl, [(x + 21.5, y + 8), (x + 21.5, y + 34)]]
    raise ValueError(letter)


def draw_paths(draw: ImageDraw.ImageDraw,
               paths: Iterable[list[tuple[float, float]]],
               amount: float, color: tuple[int, int, int], width: int) -> None:
    paths = list(paths)
    if not paths or amount <= 0:
        return
    lengths = [polyline_length(p) for p in paths]
    total = sum(lengths)
    remaining = total * clamp(amount)
    for path, length in zip(paths, lengths):
        if remaining <= 0:
            break
        part = min(1.0, remaining / length) if length else 0
        points = partial_polyline(path, part)
        if len(points) >= 2:
            xy = [(round(px * SCALE), round(py * SCALE)) for px, py in points]
            draw.line(xy, fill=color, width=width, joint="curve")
            radius = width // 2
            for px, py in (xy[0], xy[-1]):
                draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)
        remaining -= min(remaining, length)


def alpha_color(color: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    return tuple(round(c * clamp(alpha)) for c in color)


def draw_frame(frame_index: int) -> Image.Image:
    """Render a single 400x240 frame: only the NoVa wordmark on pure black."""
    t = frame_index / max(1, FRAME_COUNT - 1)
    img = Image.new("RGB", (W * SCALE, H * SCALE), BG)
    d = ImageDraw.Draw(img)

    # The N appears alone, then eases into the first letter position as the
    # custom lowercase glyphs are drawn in sequence. No subtitle, rules, dots,
    # border, or other end-card decoration is rendered.
    reveal_n = ease((t - 0.07) / 0.23)
    move_n = ease((t - 0.43) / 0.18)
    center_x = mix(187.0, 130.0, move_n)
    word_y = 91.0
    n_col = alpha_color(ACCENT, 1.0 if t > 0.1 else (t / 0.1))
    draw_paths(d, n_paths(center_x, word_y), reveal_n, n_col, 4 * SCALE)

    glyphs = [
        ("o", 166.0, 0.58, 0.75),
        ("V", 202.0, 0.66, 0.83),
        ("a", 238.0, 0.74, 0.91),
    ]
    for letter, x, start, finish in glyphs:
        amount = ease((t - start) / max(0.001, finish - start))
        draw_paths(d, glyph_paths(letter, x, word_y), amount,
                   alpha_color(WHITE, amount), 3 * SCALE)

    return img.resize((W, H), Image.Resampling.LANCZOS)


def write_svg(path: Path) -> None:
    """Write the editable NoVa wordmark on a pure black background."""
    svg = """<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"400\" height=\"240\" viewBox=\"0 0 400 240\">
<title>NoVa</title>
<rect width=\"400\" height=\"240\" fill=\"#000000\"/>
<g fill=\"none\" stroke-linecap=\"round\" stroke-linejoin=\"round\">
  <path d=\"M130 125V91L156 125V91\" stroke=\"#53bec1\" stroke-width=\"4\"/>
  <rect x=\"155.5\" y=\"98\" width=\"22\" height=\"26\" rx=\"11\" stroke=\"#eef2f3\" stroke-width=\"3\"/>
  <path d=\"M202 91L215 125L228 91\" stroke=\"#eef2f3\" stroke-width=\"3\"/>
  <path d=\"M249 99C235 99 235 123 249 123C256 123 259 117 259 111V99M259 99V125\" stroke=\"#eef2f3\" stroke-width=\"3\"/>
</g>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("assets/boot"))
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()

    ffmpeg = shutil.which(args.ffmpeg)
    if not ffmpeg:
        print(f"ffmpeg not found: {args.ffmpeg}", file=sys.stderr)
        return 2
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    frames = [draw_frame(i) for i in range(FRAME_COUNT)]
    # A lightweight GIF is included for a quick visual review, not for the console.
    gif_frames = [f.convert("P", palette=Image.Palette.ADAPTIVE, colors=96) for f in frames[::2]]
    gif_frames[0].save(out / "novacore_intro_preview.gif", save_all=True,
                       append_images=gif_frames[1:], duration=1000 * 2 / FPS,
                       loop=0, optimize=True, disposal=2)
    frames[-1].save(out / "novacore_splash_reference.png", optimize=True)
    write_svg(out / "novacore_wordmark.svg")

    raw = out / "novacore_intro.rgb"
    with raw.open("wb") as handle:
        for frame in frames:
            handle.write(frame.tobytes())

    mp4 = out / "novacore_intro.mp4"
    command_mp4 = [ffmpeg, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", str(raw), "-an",
                   "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)]
    subprocess.run(command_mp4, check=True)

    ivf = out / "novacore_intro.ivf"
    command_ivf = [ffmpeg, "-y", "-v", "error", "-i", str(mp4), "-an",
                   "-c:v", "libvpx", "-deadline", "good", "-cpu-used", "2",
                   "-b:v", "420k", "-f", "ivf", str(ivf)]
    subprocess.run(command_ivf, check=True)
    raw.unlink(missing_ok=True)

    print(f"Generated {FRAME_COUNT} frames at {W}x{H}, {FPS} fps ({DURATION_SECONDS:.2f}s)")
    for name in ("novacore_intro_preview.gif", "novacore_intro.mp4", "novacore_intro.ivf",
                 "novacore_splash_reference.png", "novacore_wordmark.svg"):
        print(f"  {name}: {(out / name).stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
