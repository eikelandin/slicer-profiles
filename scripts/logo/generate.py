# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools==4.60.1", "uharfbuzz==0.51.1"]
# ///
"""Builds the Filamend logo files in brand/.

    uv run scripts/logo/generate.py [output folder]     (default: brand/)

The mark is the spliced f: one rounded strand, magenta above and amber below a diagonal splice under the ink
crossbar, so it reads as two filaments joined into one. The lockup sets the mark beside "filamend" in Nunito.
Needs rsvg-convert (librsvg) on PATH for the PNG files. The contrast checks run first and stop the build on a
failure.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = pathlib.Path(__file__).resolve().parent
NAME = "Filamend"
TAGLINE = "Slicer presets for third-party filaments, generated from a few tables"
WORD_FONT = ("Nunito[wght].ttf", {"wght": 600})
TAGLINE_FONT = ("Nunito[wght].ttf", {"wght": 600})
MARK_SCALE = 1.35  # the mark's height in the lockup, in ascender heights of the word

# The mark in a 100-unit box: three round-capped strokes. The splice line rises to the right under the bar; the
# arch keeps what lies above it and the foot what lies below, each SPLICE_GAP units clear of it.
ARCH, FOOT, BAR = "M46 72V36Q46 14 68 14H78", "M46 56V90", "M28 42H64"
STRAND, BAR_WIDTH = 15, 13
SPLICE_GAP = 1.4
MONO_GAP = 2.5  # wider in one color, where only the gap shows the splice
INK_BOX = (21.5, 6.5, 85.5, 97.5)  # x0, y0, x1, y1 of the strokes with their caps

# role -> (on light grounds, on dark grounds). Mark parts need 3:1 (WCAG 2.2, 1.4.11), letters 4.5:1 (1.4.3).
PALETTE = {
    "arch": ("#E0287D", "#E0287D"),
    "foot": ("#CC7700", "#F4A51C"),  # the amber is darkened on light grounds, where #F4A51C reaches only 2.05:1
    "bar": ("#1E1A2E", "#F4F1F7"),
    "word": ("#1E1A2E", "#F4F1F7"),
}
GROUND = {"light": "#FFFFFF", "dark": "#0D1117"}  # GitHub's light and dark page grounds
TILE = "#FFFFFF"  # the favicon and avatar ground; the mark on it in the light colors
MARK_CONTRAST, TEXT_CONTRAST = 3.0, 4.5
GITHUB_LIMIT = 1_000_000  # bytes; GitHub refuses larger avatars and social previews

Box = tuple[float, float, float, float]


# --- color


def _channel(c: int) -> float:
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4  # noqa: PLR2004 (sRGB transfer function)


def luminance(color: str) -> float:
    """Return the relative luminance of a #RRGGBB color (WCAG 2.2)."""
    r, g, b = (_channel(int(color[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """Return the WCAG 2.2 contrast ratio of two #RRGGBB colors."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_contrast() -> list[tuple[str, str, str, float]]:
    """Check every color on its grounds and on the tile; raise on a ratio below the minimum of its role."""
    pairs = [(role, s, pair[s == "dark"], GROUND[s]) for role, pair in PALETTE.items() for s in GROUND]
    pairs += [(role, "tile", pair[0], TILE) for role, pair in PALETTE.items() if role != "word"]
    rows = []
    for role, where, color, ground in pairs:
        ratio = contrast(color, ground)
        need = TEXT_CONTRAST if role == "word" else MARK_CONTRAST
        if ratio < need:
            msg = f"{role} {color} on {where} {ground}: {ratio:.2f} < {need}"
            raise ValueError(msg)
        rows.append((role, where, color, ratio))
    return rows


def colors(scheme: str) -> dict[str, str]:
    """Return role -> color for "light" or "dark"; "mono" draws every role in currentColor."""
    if scheme == "mono":
        return dict.fromkeys(PALETTE, "currentColor")
    return {role: pair[scheme == "dark"] for role, pair in PALETTE.items()}


# --- the mark


def _stroke(d: str, color: str, width: float) -> str:
    return (
        f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _splice_y(x: float, off: float) -> float:
    return 64 - 0.35 * (x - 46) + off


def mark_body(c: dict[str, str], uid: str) -> str:
    """Draw the spliced f in its 100-unit box."""
    gap = MONO_GAP if c["arch"] == c["foot"] else SPLICE_GAP
    up = f"M0 0H100V{_splice_y(100, -gap):g}L0 {_splice_y(0, -gap):g}Z"
    down = f"M0 {_splice_y(0, gap):g}L100 {_splice_y(100, gap):g}V100H0Z"
    return (
        f'<clipPath id="{uid}u"><path d="{up}"/></clipPath><clipPath id="{uid}l"><path d="{down}"/></clipPath>'
        f'<g clip-path="url(#{uid}u)">{_stroke(ARCH, c["arch"], STRAND)}</g>'
        f'<g clip-path="url(#{uid}l)">{_stroke(FOOT, c["foot"], STRAND)}</g>' + _stroke(BAR, c["bar"], BAR_WIDTH)
    )


# --- lettering: HarfBuzz shapes the text, fontTools gives the outlines, so the SVGs carry paths, not fonts

_instances: dict[tuple[str, tuple[tuple[str, float], ...]], TTFont] = {}


class Line:
    """One shaped line of text: glyph ids with pen positions, in font units."""

    def __init__(self, text: str, font: tuple[str, dict[str, float]]) -> None:
        """Shape text in font (file, axes) with kerning and no ligatures."""
        file, axes = font
        hb_font = hb.Font(hb.Face(hb.Blob.from_file_path(str(HERE / file))))
        hb_font.set_variations(axes)
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hb_font, buf, {"liga": False, "kern": True})
        key = (file, tuple(sorted(axes.items())))
        if key not in _instances:
            src = TTFont(HERE / file)
            loc = {a.axisTag: axes.get(a.axisTag, a.defaultValue) for a in src["fvar"].axes}
            _instances[key] = instantiateVariableFont(src, loc)
        self.font = _instances[key]
        self.upm: int = self.font["head"].unitsPerEm
        self.glyphs: list[tuple[int, int]] = []
        x = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            self.glyphs.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance
        self.advance = x

    def path(self) -> str:
        """Return the outlines of the line as SVG path data, origin on the baseline, y down."""
        gs = self.font.getGlyphSet()
        pen = SVGPathPen(gs)
        for gid, gx in self.glyphs:
            gs[self.font.getGlyphName(gid)].draw(TransformPen(pen, (1, 0, 0, -1, gx, 0)))
        return pen.getCommands()

    def bounds(self) -> Box:
        """Return the ink box of the line, y down."""
        gs = self.font.getGlyphSet()
        pen = BoundsPen(gs)
        for gid, gx in self.glyphs:
            gs[self.font.getGlyphName(gid)].draw(TransformPen(pen, (1, 0, 0, 1, gx, 0)))
        if pen.bounds is None:
            msg = "the line has no outline"
            raise ValueError(msg)
        x0, y0, x1, y1 = pen.bounds
        return x0, -y1, x1, -y0


# --- the files


def _doc(view: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" aria-label="{NAME}">'
        f"<title>{NAME}</title>{body}</svg>"
    )


def _group(scheme: str, body: str) -> str:
    """Wrap body; one-color files set black once here, so one attribute recolors the whole logo."""
    color = ' color="#000000"' if scheme == "mono" else ""
    return f"<g{color}>{body}</g>"


def _view(box: Box, pad: float) -> str:
    x0, y0, x1, y1 = box
    return f"{x0 - pad:.1f} {y0 - pad:.1f} {x1 - x0 + 2 * pad:.1f} {y1 - y0 + 2 * pad:.1f}"


def mark(scheme: str) -> str:
    """Return the mark file, in its 100-unit box on no ground."""
    return _doc("0 0 100 100", _group(scheme, mark_body(colors(scheme), f"mark-{scheme}-")))


def _word(scheme: str) -> tuple[str, Box, float]:
    """Return "filamend" as (body, ink box, ascender height), font units, baseline at 0."""
    ln = Line("filamend", WORD_FONT)
    x0, y0, x1, y1 = ln.bounds()
    return f'<path fill="{colors(scheme)["word"]}" d="{ln.path()}"/>', (x0, y0, x1, y1), -y0


def wordmark(scheme: str) -> str:
    """Return the wordmark file: "filamend" alone, on no ground."""
    body, box, asc = _word(scheme)
    return _doc(_view(box, 0.1 * asc), _group(scheme, body))


def _lockup(scheme: str) -> tuple[str, Box]:
    """Draw the mark beside the word, MARK_SCALE times the word's ascender tall and centered on it."""
    word, (x0, y0, x1, y1), asc = _word(scheme)
    mx0, my0, mx1, my1 = INK_BOX
    k = MARK_SCALE * asc / (my1 - my0)
    gap = 0.3 * asc
    tx, ty = x0 - gap - mx1 * k, -asc / 2 - k * (my0 + my1) / 2
    body = mark_body(colors(scheme), f"lockup-{scheme}-")
    mark_g = f'<g transform="translate({tx:.2f} {ty:.2f}) scale({k:.4f})">{body}</g>'
    return mark_g + word, (tx + mx0 * k, min(y0, ty + my0 * k), x1, max(y1, ty + my1 * k))


def lockup(scheme: str) -> str:
    """Return the lockup file: the mark beside the word, on no ground."""
    body, box = _lockup(scheme)
    return _doc(_view(box, 0.1 * (box[3] - box[1])), _group(scheme, body))


def icon(px: int, radius: float) -> str:
    """Return the mark on its tile, px units square: the favicon and the avatar."""
    mx0, my0, mx1, my1 = INK_BOX
    k = px * 0.84 / (my1 - my0)
    tx, ty = px / 2 - k * (mx0 + mx1) / 2, px / 2 - k * (my0 + my1) / 2
    body = mark_body(colors("light"), f"icon{px}-")
    tile = f'<rect width="{px}" height="{px}" rx="{radius:g}" fill="{TILE}"/>'
    return _doc(f"0 0 {px} {px}", f'{tile}<g transform="translate({tx:.3f} {ty:.3f}) scale({k:.5f})">{body}</g>')


def social() -> str:
    """Return the 1280 x 640 repository social preview: the lockup with the tagline under it, on white."""
    body, (x0, y0, x1, y1) = _lockup("light")
    k = 760 / (x1 - x0)
    h = k * (y1 - y0)
    top = (640 - h) / 2 - 44
    logo = f'<g transform="translate({640 - k * (x0 + x1) / 2:.2f} {top - k * y0:.2f}) scale({k:.5f})">{body}</g>'
    tag = Line(TAGLINE, TAGLINE_FONT)
    s = 34 / tag.upm
    place = f"translate({640 - tag.advance * s / 2:.2f} {top + h + 80:.2f}) scale({s:.5f})"
    text = f'<path fill="{PALETTE["word"][0]}" transform="{place}" d="{tag.path()}"/>'
    return _doc("0 0 1280 640", f'<rect width="1280" height="640" fill="{GROUND["light"]}"/>{logo}{text}')


def raster(svg: str, px_w: int, px_h: int) -> bytes:
    """Return a PNG of svg at px_w x px_h, drawn by rsvg-convert."""
    args = ["rsvg-convert", "-w", str(px_w), "-h", str(px_h)]
    return subprocess.run(args, input=svg.encode(), capture_output=True, check=True).stdout  # noqa: S603 (rsvg-convert from PATH, fixed arguments)


def build(out: pathlib.Path) -> None:
    """Write every logo file into out."""
    for role, where, color, ratio in check_contrast():
        print(f"{role} on {where}: {color} {ratio:.2f}:1")
    out.mkdir(parents=True, exist_ok=True)
    files: dict[str, str | bytes] = {}
    for scheme in ("light", "dark", "mono"):
        files[f"mark-{scheme}.svg"] = mark(scheme)
        files[f"wordmark-{scheme}.svg"] = wordmark(scheme)
        files[f"lockup-{scheme}.svg"] = lockup(scheme)
    files["favicon.svg"] = icon(16, 3)
    for px in (16, 32, 48):
        files[f"favicon-{px}.png"] = raster(icon(16, 3), px, px)
    files["avatar-1024.png"] = raster(icon(256, 0), 1024, 1024)  # square: GitHub rounds it itself
    files["social-1280x640.png"] = raster(social(), 1280, 640)
    for name, data in files.items():
        path = out / name
        if isinstance(data, str):
            path.write_text(data)
        else:
            path.write_bytes(data)
    for name in ("avatar-1024.png", "social-1280x640.png"):
        size = (out / name).stat().st_size
        if size >= GITHUB_LIMIT:
            msg = f"{name}: {size} bytes, GitHub takes under {GITHUB_LIMIT}"
            raise ValueError(msg)


if __name__ == "__main__":
    build(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "brand")
