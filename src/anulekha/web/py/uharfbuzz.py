"""
uharfbuzz in a browser: the part of its API Anulekha uses (units.py, pairing.py), on harfbuzzjs (vendor/harfbuzzjs,
loaded by web/server.js as self.anulekhaHB). Only on the browser's Python path; natively the real uharfbuzz is used.
"""
from types import SimpleNamespace

import js
from pyodide.ffi import to_js

try:
    HB = js.anulekhaHB
except AttributeError:          # (a pool worker: no HarfBuzz there, as if not installed)
    raise ImportError("uharfbuzz: HarfBuzz is not loaded in this worker")


class Blob:
    def __init__(self, data=b""):
        self._js = HB.Blob.new(to_js(bytes(data)))


class Face:
    def __init__(self, blob, index=0):
        self._js = HB.Face.new(blob._js, index)


class Font:
    def __init__(self, face):
        self.face = face
        self._js = HB.Font.new(face._js)


class Buffer:
    def __init__(self):
        self._js = HB.Buffer.new()

    def add_str(self, text, item_offset=0, item_length=-1):
        self._js.addText(text)

    def add_codepoints(self, codepoints, item_offset=0, item_length=-1):
        self._js.addCodePoints(to_js(list(codepoints)))

    def guess_segment_properties(self):
        self._js.guessSegmentProperties()

    @property
    def glyph_infos(self):
        return [SimpleNamespace(codepoint=i["codepoint"], cluster=i["cluster"], flags=i["flags"])
                for i in self._js.getGlyphInfos().to_py()]

    @property
    def glyph_positions(self):
        return [SimpleNamespace(x_advance=p["xAdvance"], y_advance=p["yAdvance"], x_offset=p["xOffset"], y_offset=p["yOffset"])
                for p in self._js.getGlyphPositions().to_py()]


def shape(font, buffer, features=None, shapers=None):
    feats = [HB.Feature.new(tag, int(v)) for tag, v in (features or {}).items()]
    HB.shape(font._js, buffer._js, to_js(feats) if feats else None)
