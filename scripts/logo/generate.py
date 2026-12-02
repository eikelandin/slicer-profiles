# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools==4.60.1", "uharfbuzz==0.51.1"]
# ///
"""Builds the Filamend logo files in brand/ from the Figtree font.

    uv run scripts/logo/generate.py [output folder]     (default: brand/)

The wordmark is "fila" in ink and "mend" in violet sharing one stem, cut on a diagonal like a filament splice;
the mark is the f alone, spliced the same way under its bar. Needs rsvg-convert (librsvg) on PATH for the PNG files.
The contrast checks run first and stop the build on a failure.
"""

from __future__ import annotations

import math
import pathlib
import subprocess
import sys
from typing import TYPE_CHECKING

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

if TYPE_CHECKING:
    from collections.abc import Sequence

    from fontTools.ttLib.ttGlyphSet import _TTGlyphSet

HERE = pathlib.Path(__file__).resolve().parent
FONT = HERE / "Figtree[wght].ttf"
WEIGHT = 720
NAME = "Filamend"
TAGLINE = "Slicer presets for third-party filaments, generated from a few tables"

# role -> (on light, on dark); letters need 4.5:1 on their ground (WCAG 2.2, 1.4.3)
COLORS = {"fila": ("#1B1726", "#F4F1F7"), "mend": ("#6A3BE4", "#A98BFF")}
GROUND = {"light": "#FFFFFF", "dark": "#0D1117"}  # GitHub's light and dark page grounds
TILE = "#F1ECFF"  # the icon tile, the same on light and dark pages; the f on it in the light colors
TEXT_CONTRAST = 4.5
CUT_GAP = 0.12  # one-color versions: the splice as a gap, in stem widths
GITHUB_LIMIT = 1_000_000  # bytes; GitHub refuses larger avatars and social previews

Box = tuple[float, float, float, float]  # x0, y0, x1, y1


# --- color


def _channel(c: int) -> float:
    s = c / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4  # noqa: PLR2004 (sRGB transfer function)


def luminance(color: str) -> float:
    """Relative luminance of a #RRGGBB color (WCAG 2.2)."""
    r, g, b = (_channel(int(color[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG 2.2 contrast ratio of two #RRGGBB colors."""
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def check_contrast() -> list[tuple[str, str, str, float]]:
    """Every letter color on its ground and on the tile; raises on a ratio below 4.5:1."""
    pairs = [
        (role, scheme, pair[scheme == "dark"], GROUND[scheme]) for role, pair in COLORS.items() for scheme in GROUND
    ]
    pairs += [(role, "tile", pair[0], TILE) for role, pair in COLORS.items()]
    rows = []
    for role, where, color, ground in pairs:
        ratio = contrast(color, ground)
        if ratio < TEXT_CONTRAST:
            msg = f"{role} {color} on {where} {ground}: {ratio:.2f} < {TEXT_CONTRAST}"
            raise ValueError(msg)
        rows.append((role, where, color, ratio))
    return rows


def colors(scheme: str) -> dict[str, str]:
    """Role -> color for "light" or "dark"; "mono" draws every role in currentColor."""
    if scheme == "mono":
        return dict.fromkeys(COLORS, "currentColor")
    return {role: pair[scheme == "dark"] for role, pair in COLORS.items()}


# --- lettering: HarfBuzz shapes the text, fontTools gives the outlines, so the SVGs carry paths, not fonts


class Line:
    """One shaped line of Figtree: glyph ids with pen positions, in font units."""

    _font: TTFont | None = None

    def __init__(self, text: str) -> None:
        """Shape text with kerning and no ligatures."""
        font = hb.Font(hb.Face(hb.Blob.from_file_path(str(FONT))))
        font.set_variations({"wght": WEIGHT})
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {"liga": False, "kern": True})
        if Line._font is None:
            Line._font = instantiateVariableFont(TTFont(FONT), {"wght": WEIGHT})
        self.font = Line._font
        self.glyphs: list[tuple[int, int]] = []
        x = 0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            self.glyphs.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance
        self.advance = x

    def _glyph(self, index: int) -> tuple[_TTGlyphSet, str, int]:
        gs = self.font.getGlyphSet()
        gid, gx = self.glyphs[index]
        return gs, self.font.getGlyphName(gid), gx

    def path(self, index: int, x: float = 0, y: float = 0) -> str:
        """SVG path data of glyph index with its origin moved by (x, y); y points down."""
        gs, name, gx = self._glyph(index)
        pen = SVGPathPen(gs)
        gs[name].draw(TransformPen(pen, (1, 0, 0, -1, x + gx, y)))
        return pen.getCommands()

    def bounds(self, index: int) -> Box:
        """Ink box of glyph index, y down."""
        gs, name, gx = self._glyph(index)
        pen = BoundsPen(gs)
        gs[name].draw(pen)
        if pen.bounds is None:
            msg = f"glyph {name} has no outline"
            raise ValueError(msg)
        x0, y0, x1, y1 = pen.bounds
        return gx + x0, -y1, gx + x1, -y0

    def x_height(self) -> int:
        """OS/2 x-height in font units."""
        return self.font["OS/2"].sxHeight

    def stem(self, index: int, at_y: float, which: int = 0) -> tuple[float, float]:
        """X interval of one vertical stroke of glyph index at height at_y (y up): 0 leftmost, -1 rightmost."""
        gs, name, _ = self._glyph(index)
        pen = _Flatten(gs)
        gs[name].draw(pen)
        return spans(pen.polys, at_y)[which]


class _Flatten(BasePen):
    """Records each contour as a polygon, curves sampled."""

    def __init__(self, glyphset: _TTGlyphSet) -> None:
        super().__init__(glyphset)
        self.polys: list[list[tuple[float, float]]] = []

    def _moveTo(self, pt: tuple[float, float]) -> None:  # noqa: N802 (fontTools pen protocol)
        self.polys.append([pt])

    def _lineTo(self, pt: tuple[float, float]) -> None:  # noqa: N802
        self.polys[-1].append(pt)

    def _curveToOne(self, pt1: tuple[float, float], pt2: tuple[float, float], pt3: tuple[float, float]) -> None:  # noqa: N802
        p0 = self.polys[-1][-1]
        for i in range(1, 13):
            t = i / 12
            m = 1 - t
            self.polys[-1].append(
                (
                    m**3 * p0[0] + 3 * m * m * t * pt1[0] + 3 * m * t * t * pt2[0] + t**3 * pt3[0],
                    m**3 * p0[1] + 3 * m * m * t * pt1[1] + 3 * m * t * t * pt2[1] + t**3 * pt3[1],
                )
            )

    def _qCurveToOne(self, pt1: tuple[float, float], pt2: tuple[float, float]) -> None:  # noqa: N802
        p0 = self.polys[-1][-1]
        for i in range(1, 9):
            t = i / 8
            m = 1 - t
            self.polys[-1].append(
                (
                    m * m * p0[0] + 2 * m * t * pt1[0] + t * t * pt2[0],
                    m * m * p0[1] + 2 * m * t * pt1[1] + t * t * pt2[1],
                )
            )


def spans(polys: Sequence[Sequence[tuple[float, float]]], y: float) -> list[tuple[float, float]]:
    """Return the filled x intervals of an outline on the horizontal line y (nonzero winding)."""
    hits = []
    for poly in polys:
        for (x0, y0), (x1, y1) in zip(poly, [*poly[1:], poly[0]], strict=True):
            if y0 <= y < y1 or y1 <= y < y0:
                hits.append((x0 + (y - y0) * (x1 - x0) / (y1 - y0), 1 if y1 > y0 else -1))
    hits.sort()
    out, wind, start = [], 0, 0.0
    for x, d in hits:
        before, wind = wind, wind + d
        if before == 0:
            start = x
        elif wind == 0:
            out.append((start, x))
    return out


# --- the splice: a boundary that crosses a stem on a diagonal, from its right edge down to its left edge


def _splice_clips(uid: str, stem: tuple[float, float], at_y: float, gap: float, *, across: bool = False) -> str:
    """Two clip paths, {uid}a before the cut and {uid}b after it (y down, font units).

    Off the stem the boundary runs vertically along the stem's edges (a left, b right), or with across horizontally
    (a above, b below).
    """
    left, right = stem
    h = 0.6 * (right - left)
    a_top, a_bot, b_top, b_bot = at_y - h - gap, at_y + h - gap, at_y - h + gap, at_y + h + gap
    if across:
        a = f"M-9000 -9000H20000V{a_top:.1f}H{right:.1f}L{left:.1f} {a_bot:.1f}H-9000Z"
        b = f"M-9000 9000H20000V{b_top:.1f}H{right:.1f}L{left:.1f} {b_bot:.1f}H-9000Z"
    else:
        a = f"M-9000 -9000H{right:.1f}V{a_top:.1f}L{left:.1f} {a_bot:.1f}V9000H-9000Z"
        b = f"M{right:.1f} -9000H20000V9000H{left:.1f}V{b_bot:.1f}L{right:.1f} {b_top:.1f}Z"
    return f'<clipPath id="{uid}a"><path d="{a}"/></clipPath><clipPath id="{uid}b"><path d="{b}"/></clipPath>'


def wordmark_body(scheme: str, uid: str) -> tuple[str, Box]:
    """Draw "fila" and "mend" sharing one stem, the a's last and the m's first; (body, ink box) in font units."""
    ln, c = Line("filamend"), colors(scheme)
    a_stem, m_stem = ln.stem(3, 150, -1), ln.stem(4, 150, 0)
    ax = ln.glyphs[3][1] + (a_stem[0] + a_stem[1]) / 2
    shift = ln.glyphs[4][1] + (m_stem[0] + m_stem[1]) / 2 - ax  # pull "mend" left onto the a's stem
    w = a_stem[1] - a_stem[0]
    gap = CUT_GAP * w if scheme == "mono" else 0
    fila = " ".join(ln.path(i) for i in range(4))
    mend = " ".join(ln.path(i, -shift) for i in range(4, 8))
    body = (
        _splice_clips(uid, (ax - w / 2, ax + w / 2), -ln.x_height() * 0.5, gap)
        + f'<g clip-path="url(#{uid}a)"><path fill="{c["fila"]}" d="{fila}"/></g>'
        + f'<g clip-path="url(#{uid}b)"><path fill="{c["mend"]}" d="{mend}"/></g>'
    )
    top = min(ln.bounds(i)[1] for i in (0, 2, 7))
    return body, (ln.bounds(0)[0], top, ln.bounds(7)[2] - shift, 0)


def mark_body(scheme: str, uid: str) -> tuple[str, Box]:
    """Draw the f alone, spliced under its bar: ink above the cut, violet below; (body, ink box) in font units."""
    ln, c = Line("f"), colors(scheme)
    stem = ln.stem(0, 100)
    gap = CUT_GAP * (stem[1] - stem[0]) if scheme == "mono" else 0
    f = ln.path(0)
    body = (
        _splice_clips(uid, stem, -ln.x_height() * 0.42, gap, across=True)
        + f'<g clip-path="url(#{uid}a)"><path fill="{c["fila"]}" d="{f}"/></g>'
        + f'<g clip-path="url(#{uid}b)"><path fill="{c["mend"]}" d="{f}"/></g>'
    )
    return body, ln.bounds(0)


def _doc(view: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" aria-label="{NAME}">'
        f"<title>{NAME}</title>{body}</svg>\n"
    )


def _view(box: Box, pad: float) -> str:
    x0, y0, x1, y1 = box
    return f"{x0 - pad:.1f} {y0 - pad:.1f} {x1 - x0 + 2 * pad:.1f} {y1 - y0 + 2 * pad:.1f}"


def _color_attr(scheme: str) -> str:
    """One-color files set black once on the outer group; change it to recolor the whole logo."""
    return ' color="#000000"' if scheme == "mono" else ""


PAD = 60  # font units of clear space around a mark or wordmark


def mark(scheme: str) -> str:
    """Return the mark file: the spliced f on no ground."""
    body, box = mark_body(scheme, f"mark-{scheme}-")
    return _doc(_view(box, PAD), f"<g{_color_attr(scheme)}>{body}</g>")


def wordmark(scheme: str) -> str:
    """Return the wordmark file: the spliced word on no ground."""
    body, box = wordmark_body(scheme, f"wordmark-{scheme}-")
    return _doc(_view(box, PAD), f"<g{_color_attr(scheme)}>{body}</g>")


# --- the icon: the f on its tile, fitted to the pixel grid


def _icon(px: int, radius: float, scheme: str = "light", *, fill: float = 0.78, hint: bool = True) -> str:
    """Draw the f on a px x px tile, its height fill of the tile. mono: the f cut out of a currentColor tile.

    hint: fit to the pixel grid for small sizes. The stem rounds up to whole pixels (bolder, a little wider); the
    height is scaled so the baseline and the bar's lower edge land on pixel lines.
    """
    ln = Line("f")
    x0, y0, x1, y1 = ln.bounds(0)
    stem = ln.stem(0, 100)
    w, bar_bottom = stem[1] - stem[0], ln.x_height() - spans_bar_height(ln)  # bar_bottom: its height above the baseline
    sx = sy = px * fill / (y1 - y0)
    if hint:
        sx, sy = math.ceil(w * sx) / w, round(bar_bottom * sy) / bar_bottom
    tx = px / 2 - (x0 + x1) / 2 * sx
    ty = px / 2 - (y0 + y1) / 2 * sy
    if hint:
        tx = round(tx + stem[0] * sx) - stem[0] * sx
        ty = round(ty)  # the baseline and, by the scale above, the bar's lower edge on pixel lines
    uid = f"icon{px}-{radius:g}-{scheme}-"  # one icon per file, so unique per file
    body, _ = mark_body("light" if scheme != "mono" else "mono", uid)
    f = f'<g transform="translate({tx:.4f} {ty:.4f}) scale({sx:.6f} {sy:.6f})">{body}</g>'
    rect = f'<rect width="{px}" height="{px}" rx="{radius:g}"'
    if scheme == "mono":
        cut = f.replace("currentColor", "#000")
        mask = (
            f'<mask id="{uid}m" maskUnits="userSpaceOnUse" x="0" y="0" width="{px}" height="{px}">'
            f'{rect} fill="#FFF"/>{cut}</mask>'
        )
        return mask + f'<g color="#000000">{rect} fill="currentColor" mask="url(#{uid}m)"/></g>'
    return f'{rect} fill="{TILE}"/>{f}'


def spans_bar_height(ln: Line) -> float:
    """Height of the f's crossbar in font units: the run of rows at the x-height wider than two stems."""
    gs, name, _ = ln._glyph(0)  # noqa: SLF001 (same module)
    pen = _Flatten(gs)
    gs[name].draw(pen)
    stem = ln.stem(0, 100)
    w = stem[1] - stem[0]
    rows = [y for y in range(0, ln.x_height() + 1, 2) if (s := spans(pen.polys, y)) and s[-1][1] - s[0][0] > 2 * w]
    return ln.x_height() - rows[0]


def icon(px: int, scheme: str = "light") -> str:
    """Return the tile icon file at px pixels, rounded like a browser favicon."""
    return _doc(f"0 0 {px} {px}", _icon(px, px * 3 / 16, scheme))


def avatar() -> str:
    """Return the square avatar file: a full tile, since GitHub rounds or circles it itself."""
    return _doc("0 0 256 256", _icon(256, 0, fill=0.6, hint=False))


# --- lockup and social preview


def _lockup(scheme: str) -> tuple[str, Box]:
    """Draw the icon beside the wordmark, as tall as the f's ascender down to the baseline; (body, ink box)."""
    body, (x0, y0, x1, y1) = wordmark_body(scheme, f"lockup-{scheme}-")
    side = y1 - y0
    x = x0 - 1.3 * side  # the gap is 0.3 of the icon
    icon_body = _icon(64, 12, scheme, hint=False)
    placed = f'<g transform="translate({x:.1f} {y0:.1f}) scale({side / 64:.4f})">{icon_body}</g>'
    return f"<g{_color_attr(scheme)}>{placed}{body}</g>", (x, y0, x1, y1)


def lockup(scheme: str) -> str:
    """Return the lockup file on no ground."""
    body, box = _lockup(scheme)
    return _doc(_view(box, PAD), body)


def social() -> str:
    """Return the 1280 x 640 repository social preview: the lockup with the tagline under it, on white."""
    body, (x0, y0, x1, y1) = _lockup("light")
    k = 860 / (x1 - x0)
    top = 320 - 50 - k * (y1 - y0) / 2
    logo = f'<g transform="translate({640 - k * (x0 + x1) / 2:.2f} {top - k * y0:.2f}) scale({k:.5f})">{body}</g>'
    tag = Line(TAGLINE)
    size = 34 / tag.font["head"].unitsPerEm  # 34 px letters
    path = " ".join(tag.path(i) for i in range(len(tag.glyphs)))
    place = f"translate({640 - tag.advance * size / 2:.1f} {top + k * (y1 - y0) + 70:.1f}) scale({size:.5f})"
    text = f'<path fill="{COLORS["fila"][0]}" transform="{place}" d="{path}"/>'
    return _doc("0 0 1280 640", f'<rect width="1280" height="640" fill="{GROUND["light"]}"/>{logo}{text}')


# --- output


def raster(svg: str, px_w: int, px_h: int) -> bytes:
    """Return a PNG of svg at px_w x px_h, drawn by rsvg-convert."""
    args = ["rsvg-convert", "-w", str(px_w), "-h", str(px_h)]
    return subprocess.run(args, input=svg.encode(), capture_output=True, check=True).stdout  # noqa: S603 (rsvg-convert from PATH, fixed arguments)


def build(out: pathlib.Path) -> None:
    """Write every logo file into out."""
    for row in check_contrast():
        print(f"{row[0]} on {row[1]}: {row[2]} {row[3]:.2f}:1")
    out.mkdir(parents=True, exist_ok=True)
    files: dict[str, str | bytes] = {}
    for scheme in ("light", "dark", "mono"):
        files[f"mark-{scheme}.svg"] = mark(scheme)
        files[f"wordmark-{scheme}.svg"] = wordmark(scheme)
        files[f"lockup-{scheme}.svg"] = lockup(scheme)
    files["favicon.svg"] = icon(16)
    for px in (16, 32, 48):
        files[f"favicon-{px}.png"] = raster(icon(px), px, px)
    files["avatar-1024.png"] = raster(avatar(), 1024, 1024)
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
