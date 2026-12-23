"""Packs the parts of a TrueType font the panel needs into Blood source.

  uv run --with fonttools --with uharfbuzz tools/font/pack.py OUT.blood NAME=FILE.ttf...

A whole font file carries hinting, substitutions and thousands of glyphs nobody will see here. What comes out is
only advances, kerning between common characters and outlines, in the order canvas/font.blood reads them:

  u16 units per em, u16 glyphs, u16 kerning pairs
  per glyph, by code point:  u16 code point, u16 advance, u32 where its outline starts
  per pair, by glyph index:  u16 left, u16 right, i16 adjustment
  outlines:                  u8 what (0 end, 1 move, 2 line, 3 curve), then i16 coordinates
"""

import struct, sys
import uharfbuzz as hb
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

CHARS = sorted({*range(0x20, 0x7F), *range(0xA0, 0x180), *map(ord, "–—‘’“”•…€−→←↗✓")})
KERNED = sorted({*range(0x20, 0x7F), *map(ord, "áéíóúüñÁÉÍÓÚÜÑ¿¡·…–")})


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    out = b""
    for what, points in pen.value:
        if what == "moveTo":
            out += struct.pack("<B2h", 1, *map(round, points[0]))
        elif what == "lineTo":
            out += struct.pack("<B2h", 2, *map(round, points[0]))
        elif what == "qCurveTo":
            assert points[-1] is not None, "a contour without on-curve points"
            for control, end in decomposeQuadraticSegment(points):
                out += struct.pack("<B4h", 3, *map(round, (*control, *end)))
    return out + b"\0"


def pack(path):
    font = TTFont(path)
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    chars = [c for c in CHARS if c in cmap]
    index = {c: i for i, c in enumerate(chars)}
    shaper = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def advance(text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(
            shaper, buffer, {"kern": True, "liga": False, "calt": False, "ccmp": False}
        )
        return sum(p.x_advance for p in buffer.glyph_positions)

    alone = {c: advance(chr(c)) for c in chars}
    pairs = []
    for a in KERNED:
        for b in KERNED:
            kern = advance(chr(a) + chr(b)) - alone[a] - alone[b]
            if abs(kern) >= 12:
                pairs.append(struct.pack("<HHh", index[a], index[b], kern))
    table, outlines = b"", b""
    for c in chars:
        table += struct.pack("<HHI", c, alone[c], len(outlines))
        outlines += outline(glyphs, cmap[c])
    return (
        struct.pack("<HHH", font["head"].unitsPerEm, len(chars), len(pairs))
        + table
        + b"".join(pairs)
        + outlines
    )


def main():
    out = [
        "// Made by tools/font/pack.py from Inter 4.1 (SIL Open Font License 1.1). Do not edit.",
        "namespace canvas",
        "",
    ]
    for arg in sys.argv[2:]:
        name, path = arg.split("=")
        data = pack(path)
        text = "".join(
            chr(b) if 0x20 <= b < 0x7F and chr(b) not in '"\\$' else "\\x%02x" % b
            for b in data
        )
        out.append('pub const %s: [u8; %d] = b"%s"' % (name, len(data), text))
        print(name, len(data), "bytes")
    with open(sys.argv[1], "w") as f:
        f.write("\n".join(out) + "\n")


main()
