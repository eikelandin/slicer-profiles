# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools==4.60.1", "uharfbuzz==0.51.1"]
# ///
"""Builds the Filamend logo files in brand/: the Splice logo, set in Figtree.

    uv run scripts/logo/generate.py [output folder]     (default: brand/)

"fila" in ink and "mend" in violet share one stem, the a's and the m's, cut on the diagonal where two filaments
are spliced. The mark is the f alone, spliced under its bar; the lockup stacks "fila" over "mend", the f's stem
running on into the m's. Needs rsvg-convert (librsvg) on PATH for the PNG files. The contrast checks run first and
stop the build on a failure.
"""

from __future__ import annotations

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

HERE = pathlib.Path(__file__).resolve().parent
LOGO_FONT = ("Figtree[wght].ttf", {"wght": 720})
TAGLINE_FONT = ("InstrumentSans.ttf", {"wght": 500})  # the variable font; width stays at its default, 100
NAME = "Filamend"
TAGLINE = "Slicer presets for third-party filaments, generated from a few tables"

# role -> (on light, on dark). The dark pair is lighter than WCAG needs, so "mend" reads as clearly as "fila".
PALETTE = {"fila": ("#1B1726", "#FFFFFF"), "mend": ("#6A3BE4", "#C4B2FF")}
GROUND = {"light": "#FFFFFF", "dark": "#0D1117"}  # GitHub's light and dark page grounds
TILE = "#F1ECFF"  # the favicon, avatar and social preview ground; the logo on it in the light colors
TEXT_CONTRAST = 4.5  # WCAG 2.2, 1.4.3, for letters
CUT_GAP = 0.12  # one-color versions: the splice as a gap, in stem widths
PAD = 60  # font units of clear space around the mark and the wordmark
GITHUB_LIMIT = 1_000_000  # bytes; GitHub refuses larger avatars and social previews

Box = tuple[float, float, float, float]  # x0, y0, x1, y1, y down
Point = tuple[float, float]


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
    """Check every letter color on its ground and on the tile; raise on a ratio below 4.5:1."""
    pairs = [(role, s, pair[s == "dark"], GROUND[s]) for role, pair in PALETTE.items() for s in GROUND]
    pairs += [(role, "tile", pair[0], TILE) for role, pair in PALETTE.items()]
    rows = []
    for role, where, color, ground in pairs:
        ratio = contrast(color, ground)
        if ratio < TEXT_CONTRAST:
            msg = f"{role} {color} on {where} {ground}: {ratio:.2f} < {TEXT_CONTRAST}"
            raise ValueError(msg)
        rows.append((role, where, color, ratio))
    return rows


def colors(scheme: str) -> dict[str, str]:
    """Return role -> color for "light" or "dark"; "mono" draws every role in currentColor."""
    if scheme == "mono":
        return dict.fromkeys(PALETTE, "currentColor")
    return {role: pair[scheme == "dark"] for role, pair in PALETTE.items()}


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

    def glyph_path(self, index: int, x: float, y: float) -> str:
        """Return the outline of glyph index with its origin at (x, y) on the baseline, as SVG path data."""
        gs = self.font.getGlyphSet()
        gid, gx = self.glyphs[index]
        pen = SVGPathPen(gs)
        gs[self.font.getGlyphName(gid)].draw(TransformPen(pen, (1, 0, 0, -1, x + gx, y)))
        return pen.getCommands()

    def glyph_bounds(self, index: int) -> Box:
        """Return the ink box of glyph index."""
        gs = self.font.getGlyphSet()
        gid, gx = self.glyphs[index]
        pen = BoundsPen(gs)
        gs[self.font.getGlyphName(gid)].draw(pen)
        if pen.bounds is None:
            msg = f"glyph {gid} has no outline"
            raise ValueError(msg)
        x0, y0, x1, y1 = pen.bounds
        return gx + x0, -y1, gx + x1, -y0

    def path(self, x: float, y: float) -> str:
        """Return the outlines of the whole line, origin at (x, y)."""
        return " ".join(self.glyph_path(i, x, y) for i in range(len(self.glyphs)))

    def metric(self, name: str) -> int:
        """Return an OS/2 height (sxHeight, sCapHeight) in font units."""
        return getattr(self.font["OS/2"], name)

    def polygons(self, index: int) -> list[list[Point]]:
        """Return the contours of glyph index as polygons, origin at the glyph's own origin, y up."""
        gs = self.font.getGlyphSet()
        pen = _Flatten(gs)
        gs[self.font.getGlyphName(self.glyphs[index][0])].draw(pen)
        return pen.polys


class _Flatten(BasePen):
    """Records each contour of a glyph as a polygon, curves sampled, in font units."""

    def __init__(self, glyphset: object) -> None:
        super().__init__(glyphset)
        self.polys: list[list[Point]] = []

    def _moveTo(self, pt: Point) -> None:  # noqa: N802 (fontTools pen protocol)
        self.polys.append([pt])

    def _lineTo(self, pt: Point) -> None:  # noqa: N802
        self.polys[-1].append(pt)

    def _qCurveToOne(self, pt1: Point, pt2: Point) -> None:  # noqa: N802
        p0 = self.polys[-1][-1]
        for i in range(1, 9):
            t = i / 8
            self.polys[-1].append(
                (
                    (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * pt1[0] + t * t * pt2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * pt1[1] + t * t * pt2[1],
                )
            )

    def _curveToOne(self, pt1: Point, pt2: Point, pt3: Point) -> None:  # noqa: N802
        p0 = self.polys[-1][-1]
        for i in range(1, 13):
            t, m = i / 12, 1 - i / 12
            self.polys[-1].append(
                (
                    m**3 * p0[0] + 3 * m * m * t * pt1[0] + 3 * m * t * t * pt2[0] + t**3 * pt3[0],
                    m**3 * p0[1] + 3 * m * m * t * pt1[1] + 3 * m * t * t * pt2[1] + t**3 * pt3[1],
                )
            )


def spans(polys: Sequence[Sequence[Point]], y: float) -> list[tuple[float, float]]:
    """Return the filled x intervals of an outline on the horizontal line y (font units, nonzero winding)."""
    hits = []
    for poly in polys:
        for (x0, y0), (x1, y1) in zip(poly, [*poly[1:], poly[0]], strict=True):
            if (y0 <= y < y1) or (y1 <= y < y0):
                hits.append((x0 + (y - y0) * (x1 - x0) / (y1 - y0), 1 if y1 > y0 else -1))
    hits.sort()
    out, wind, start = [], 0, 0.0
    for x, d in hits:
        before = wind
        wind += d
        if before == 0 and wind != 0:
            start = x
        elif before != 0 and wind == 0:
            out.append((start, x))
    return out


def _stem(ln: Line, i: int, at_y: float, which: int = 0) -> tuple[float, float]:
    """Return the x interval of one vertical stroke of glyph i at height at_y (y up): 0 leftmost, -1 rightmost."""
    return spans(ln.polygons(i), at_y)[which]


def _ymax(ln: Line, i: int) -> float:
    return max(p[1] for poly in ln.polygons(i) for p in poly)


def _stem_top(ln: Line, i: int, x: float) -> int:
    """Return the height (y up) where glyph i stops covering x, scanning down from above the x-height."""
    polys = ln.polygons(i)
    y = ln.metric("sxHeight") + 60
    while not any(a <= x <= b for a, b in spans(polys, y)):
        y -= 1
    return y


# --- the three drawings, in font units with y down and the baseline at 0; each returns (body, bounds)


def splice_word(c: dict[str, str], uid: str, cut_gap: float = 0.0) -> tuple[str, Box]:
    """Draw "fila" and "mend" sharing one stem, the a's and the m's, cut on the diagonal where the color changes."""
    ln = Line("filamend", LOGO_FONT)
    a_stem = _stem(ln, 3, 150, -1)
    m_stem = _stem(ln, 4, 150, 0)
    w = a_stem[1] - a_stem[0]
    ax = ln.glyphs[3][1] + (a_stem[0] + a_stem[1]) / 2
    mx = ln.glyphs[4][1] + (m_stem[0] + m_stem[1]) / 2
    shift = mx - ax  # pull "mend" left onto the a's stem
    xh = ln.metric("sxHeight")
    # the boundary runs down the stem's right edge, crosses the stem on a diagonal at mid x-height, then runs
    # down its left edge: the stem is the a's above the cut and the m's below it
    r, left, ys, h, g = ax + w / 2, ax - w / 2, -xh * 0.5, w * 0.6, cut_gap * w
    clip_l = (
        f'<clipPath id="{uid}l"><path d="M-2000 -2000H{r}V{ys - h - g}L{left} {ys + h - g}V2000H-2000Z"/></clipPath>'
    )
    clip_r = f'<clipPath id="{uid}r"><path d="M{r} -2000H20000V2000H{left}V{ys + h + g}L{r} {ys - h + g}Z"/></clipPath>'
    fila = "".join(ln.glyph_path(i, 0, 0) for i in range(4))
    mend = "".join(ln.glyph_path(i, -shift, 0) for i in range(4, 8))
    out = (
        clip_l
        + clip_r
        + f'<g clip-path="url(#{uid}l)"><path fill="{c["fila"]}" d="{fila}"/></g>'
        + f'<g clip-path="url(#{uid}r)"><path fill="{c["mend"]}" d="{mend}"/></g>'
    )
    asc = max(_ymax(ln, 0), _ymax(ln, 2), _ymax(ln, 7))
    return out, (0, -asc, ln.advance - shift, 0)


def splice_stack(c: dict[str, str], uid: str, cut_gap: float = 0.0) -> tuple[str, Box]:
    """Draw "fila" over "mend", the f's stem running on into the m's first stem, spliced between the lines."""
    top, bot = Line("fila", LOGO_FONT), Line("mend", LOGO_FONT)
    lead = bot.metric("sxHeight") * 1.62
    f, m = _stem(top, 0, 100), _stem(bot, 0, 100)
    left, r = top.glyphs[0][1] + f[0], top.glyphs[0][1] + f[1]
    dx = left - (bot.glyphs[0][1] + m[0])  # the m's first stem under the f's stem
    w = r - left
    end = lead - _stem_top(bot, 0, (m[0] + m[1]) / 2)  # top of the m's stem, y down
    ys, h, g = end / 2, 0.6 * w, cut_gap * w
    bridge = f'<rect x="{left}" y="-2" width="{w}" height="{end + 4}"/>'
    clips = (
        f'<clipPath id="{uid}a"><path d="M{left} -2000H{r}V{ys - h - g}L{left} {ys + h - g}Z"/></clipPath>'
        f'<clipPath id="{uid}b"><path d="M{left} 4000H{r}V{ys - h + g}L{left} {ys + h + g}Z"/></clipPath>'
    )
    out = (
        clips
        + f'<path fill="{c["fila"]}" d="{top.path(0, 0)}"/>'
        + f'<g clip-path="url(#{uid}a)" fill="{c["fila"]}">{bridge}</g>'
        + f'<g clip-path="url(#{uid}b)" fill="{c["mend"]}">{bridge}</g>'
        + f'<path fill="{c["mend"]}" d="{bot.path(dx, lead)}"/>'
    )
    x0 = min(top.glyph_bounds(0)[0], dx)
    return out, (x0, -_ymax(top, 0), max(top.advance, bot.advance + dx), lead)


def splice_f(c: dict[str, str], uid: str, cut_gap: float = 0.0) -> tuple[str, Box]:
    """Draw the f alone, spliced under its bar: ink above the cut, violet below."""
    ln = Line("f", LOGO_FONT)
    st = _stem(ln, 0, 100)
    w = st[1] - st[0]
    x, ys, h, g = (st[0] + st[1]) / 2, -ln.metric("sxHeight") * 0.42, w * 0.6, cut_gap * w
    r, left = x + w / 2, x - w / 2
    top = f'<clipPath id="{uid}t"><path d="M-2000 -2000H2000V{ys - h - g}H{r}L{left} {ys + h - g}H-2000Z"/></clipPath>'
    bot = f'<clipPath id="{uid}b"><path d="M-2000 2000H2000V{ys - h + g}H{r}L{left} {ys + h + g}H-2000Z"/></clipPath>'
    glyph = ln.glyph_path(0, 0, 0)
    body = (
        top
        + bot
        + f'<g clip-path="url(#{uid}t)"><path fill="{c["fila"]}" d="{glyph}"/></g>'
        + f'<g clip-path="url(#{uid}b)"><path fill="{c["mend"]}" d="{glyph}"/></g>'
    )
    return body, ln.glyph_bounds(0)


# --- the files


def _doc(view: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img" aria-label="{NAME}">'
        f"<title>{NAME}</title>{body}</svg>"
    )


def _fit(body: str, box: Box, side: float, margin: float) -> str:
    """Scale and center a font-unit drawing into a side x side box."""
    x0, y0, x1, y1 = box
    k = (side - 2 * margin) / max(x1 - x0, y1 - y0)
    tx = side / 2 - k * (x0 + x1) / 2
    ty = side / 2 - k * (y0 + y1) / 2
    return f'<g transform="translate({tx:.3f} {ty:.3f}) scale({k:.5f})">{body}</g>'


def _padded(box: Box) -> str:
    x0, y0, x1, y1 = box
    return f"{x0 - PAD:.1f} {y0 - PAD:.1f} {x1 - x0 + 2 * PAD:.1f} {y1 - y0 + 2 * PAD:.1f}"


def _group(scheme: str, body: str) -> str:
    """Wrap body; one-color files set black once here, so one attribute recolors the whole logo."""
    color = ' color="#000000"' if scheme == "mono" else ""
    return f"<g{color}>{body}</g>"


def _gap(scheme: str) -> float:
    return CUT_GAP if scheme == "mono" else 0.0


def mark(scheme: str) -> str:
    """Return the mark file: the spliced f, on no ground."""
    body, box = splice_f(colors(scheme), f"splice-f-{scheme}-", _gap(scheme))
    return _doc(_padded(box), _group(scheme, body))


def wordmark(scheme: str) -> str:
    """Return the wordmark file, on no ground."""
    body, box = splice_word(colors(scheme), f"splice-lockup-{scheme}-", _gap(scheme))
    return _doc(_padded(box), _group(scheme, body))


def lockup(scheme: str) -> str:
    """Return the stacked lockup file, "fila" over "mend", in a 100-unit square, on no ground."""
    body, box = splice_stack(colors(scheme), f"splice-mark-{scheme}-", _gap(scheme))
    return _doc("0 0 100 100", _group(scheme, _fit(body, box, 100, 8)))


def favicon(radius: float = 3) -> str:
    """Return the favicon file: the spliced f on the tile, 16 units square."""
    body, box = splice_f(colors("light"), "splice-fav-")
    return _doc("0 0 16 16", f'<rect width="16" height="16" rx="{radius:g}" fill="{TILE}"/>' + _fit(body, box, 16, 1.6))


def social() -> str:
    """Return the 1280 x 640 repository social preview: the wordmark with the tagline under it, on the tile color."""
    body, box = splice_word(colors("light"), "splice-social-")
    view = _padded(box)
    vw, vh = (float(v) for v in view.split()[2:])
    w, h = 820, round(820 * vh / vw)
    top = (640 - h) // 2 - 44
    logo = f'<svg x="{(1280 - w) // 2}" y="{top}" width="{w}" height="{h}" viewBox="{view}">{body}</svg>'
    tag = Line(TAGLINE, TAGLINE_FONT)
    k = 34 / tag.upm
    hhea = tag.font["hhea"]
    baseline = top + h + 56 + (hhea.ascent + hhea.descent) / 2 * k  # the line's middle 56 px under the logo
    place = f"translate({640 - tag.advance * k / 2:.2f} {baseline:.2f}) scale({k:.5f})"
    text = f'<path fill="{PALETTE["fila"][0]}" transform="{place}" d="{tag.path(0, 0)}"/>'
    return _doc("0 0 1280 640", f'<rect width="1280" height="640" fill="{TILE}"/>{logo}{text}')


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
    files["favicon.svg"] = favicon()
    for px in (16, 32, 48):
        files[f"favicon-{px}.png"] = raster(favicon(), px, px)
    files["avatar-1024.png"] = raster(favicon(radius=0), 1024, 1024)  # square: GitHub rounds it itself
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
