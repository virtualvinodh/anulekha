"""cffsubr in a browser: the real one runs a program (tx) to subroutinize CFF fonts, which a browser can't. Anulekha
compiles UFOs to TrueType (units.compile_ufo), which never calls it; this only lets ufo2ft import."""


def subroutinize(*a, **kw):
    raise RuntimeError("cffsubr is not available in the browser (CFF subroutinizing)")


def desubroutinize(*a, **kw):
    raise RuntimeError("cffsubr is not available in the browser (CFF desubroutinizing)")
