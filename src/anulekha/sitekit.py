"""
A site kit: everything a web page needs to write a font's text with its pen paths, in one zip that
works as it is (the editor's "Put on a site"). A designer uploads the folder, or copies the snippet
into a page of their own.

    build(package_bytes, manifest, hand=None, outline="auto", speed=1, sample=None, title=None) -> zip bytes
    snippet(name, hand=None, outline="auto", speed=1)                                           -> the HTML to paste
    sample_text(letters, texts, name)                                                           -> a line to show

The kit (folder NAME-site/): index.html (a page: a heading, the controls, a line of text, every letter),
NAME.anulekha (the package), anulekha/writer.js and anulekha/elements.js (the library), harfbuzz/ (the
shaping engine, harfbuzzjs: index.mjs, harfbuzz.js, harfbuzz.wasm and its licence), README.txt. A page
has to be opened from a web server (a browser does not load a package or the engine from a file
opened directly).
"""
import html
import io
import re
import unicodedata
import zipfile
from importlib import resources
from pathlib import Path

LIB = resources.files(__package__)
HARFBUZZ = Path(str(LIB)) / "vendor" / "harfbuzzjs"
HB_FILES = ("index.mjs", "harfbuzz.js", "harfbuzz.wasm", "LICENSE")
EUROPE = ("Latin", "Greek", "Cyrillic")
PANGRAM = "The quick brown fox jumps over the lazy dog"


def _script(ch):
    """The Unicode Script of a letter or mark (its name: "Tamil", "Latin", ...; fontTools' copy of the
    Unicode data), or None for Common and Inherited (digits, punctuation, combining marks)."""
    from fontTools import unicodedata as ud
    sc = ud.script(ch)
    return None if sc in ("Zyyy", "Zinh", "Zzzz") else ud.script_name(sc)


def main_script(letters, name=""):
    """The font's own script, as Try it finds it: named in the font's name; else the script with most
    letters other than Latin, Greek and Cyrillic (20 or more); else Latin; else the largest."""
    by = {}
    for ch in letters:
        s = _script(ch)
        if s: by.setdefault(s, []).append(ch)
    for s in by:                                  # letters first, then marks (a sample starts with letters)
        by[s].sort(key=lambda c: unicodedata.category(c)[0] != "L")
    if not by: return None, []
    order = sorted(by, key=lambda s: -len(by[s]))
    flat = re.sub(r"[\s_-]", "", name).upper()
    pick = next((s for s in order if s.replace(" ", "").upper() in flat), None) or next((s for s in order if s not in EUROPE and len(by[s]) >= 20), None) \
        or ("Latin" if "Latin" in by else order[0])
    return pick, by[pick]


def sample_text(letters, texts=(), name=""):
    """A line of text to show: the pangram for a Latin font that has its letters, else the start of a
    project text mostly in the font's script, else its first letters."""
    script, own = main_script(letters, name)
    have = set(letters)
    if script == "Latin" and all(c in have or c == " " for c in PANGRAM):
        return PANGRAM
    for t in texts:
        L = [c for c in t if _script(c) and not c.isspace()]
        if L and sum(_script(c) == script for c in L) / len(L) > 0.5:
            s = " ".join(t.split())[:60]
            return s.rsplit(" ", 1)[0] if " " in s else s
    return "".join(own[:12]) or "".join(list(letters)[:12])


def _attrs(**kw):
    return "".join(f' {k}="{html.escape(str(v))}"' for k, v in kw.items() if v not in (None, "", False))


def snippet(name, family, hand=None, outline="auto", speed=1, text="…"):
    return (f'<!-- in <head> or anywhere before the text: the font, its pen paths and hands -->\n'
            f'<anulekha-font name="{html.escape(name)}" package="{html.escape(name)}.anulekha" register="{html.escape(family)}" '
            f'family="{html.escape(family)}" harfbuzz="harfbuzz/index.mjs"></anulekha-font>\n\n'
            f'<!-- the Write button, speed, hand, outline and pen -->\n'
            f'<anulekha-controls for="anulekha-text"{_attrs(hand=hand, outline=None if outline == "auto" else outline, speed=None if float(speed) == 1 else speed)}></anulekha-controls>\n\n'
            f'<!-- the text to write: anything inside, in the font -->\n'
            f'<anulekha-text id="anulekha-text" pen style="font-family: \'{html.escape(family)}\'">\n'
            f'  <p>{html.escape(text)}</p>\n'
            f'</anulekha-text>\n\n'
            f'<!-- no buttons wanted? leave out <anulekha-controls> and add autoplay (and loop) to <anulekha-text> -->\n\n'
            f'<!-- the library, once, at the end of <body> -->\n'
            f'<script src="anulekha/writer.js"></script>\n'
            f'<script src="anulekha/elements.js"></script>')


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ --paper: #fbfaf7; --ink: #1b1a17; --dim: #77716a; --line: #e2ddd4; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --paper: #161513; --ink: #ece8e1; --dim: #9b948a; --line: #35322d; }} }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.5 system-ui, -apple-system, sans-serif; }}
  main {{ max-width: 960px; margin: 0 auto; padding: 32px 16px 80px; }}
  h1 {{ font-size: 1.4rem; margin: 0 0 18px; }}
  a {{ color: inherit; }}
  anulekha-controls {{ display: inline-block; --anulekha-controls-bg: var(--ink); --anulekha-controls-fg: var(--paper); }}
  .line {{ font-size: clamp(2rem, 6vw, 3.4rem); line-height: 1.6; margin: 20px 0 34px; }}
  h2 {{ font-family: system-ui, -apple-system, sans-serif; font-size: 0.78rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--dim); margin: 0 0 8px; }}
  .letters {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 22px; padding: 0; }}
  .letters button {{ font: 1.9rem/1 '{family}', system-ui, sans-serif; min-width: 2.2em; height: 2.2em; padding: 0 0.25em; color: inherit; background: transparent;
    border: 1px solid var(--line); border-radius: 8px; cursor: pointer; }}
  .letters button:hover, .letters button:focus-visible {{ background: var(--line); outline: none; }}
  .note {{ color: var(--dim); font-size: 0.85rem; }}
  footer {{ margin-top: 40px; color: var(--dim); font-size: 0.8rem; }}
</style>
</head>
<body>
<main>
{font}
  <h1>{title}</h1>
{controls}
  <anulekha-text id="anulekha-text" pen write=".line" pen-exclude="h2, .letters, .note" style="font-family: '{family}'">
    <p class="line">{text}</p>
  </anulekha-text>
  <p class="note">Every letter of the font: click one to see it written large, each stroke numbered. <a href="learn.html">All the letters on one page, to learn and print</a>.</p>
{letters}
  <footer>Written with Anulekha: press Write, click a letter to see how it is written, or turn on the pen (✎) and click a word.</footer>
</main>
<script src="anulekha/writer.js"></script>
<script src="anulekha/elements.js"></script>
<script>
  // a letter clicked (or Enter on it): it large, each stroke numbered, written at once (<anulekha-teach> in a card)
  document.addEventListener('click', e => {{
    const b = e.target.closest && e.target.closest('.letters button');
    if (!b || !window.Anulekha || !Anulekha.teach) return;
    Anulekha.teach(b.dataset.ch, {{ at: b }});
  }});
</script>
</body>
</html>
"""

LEARN = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}: the letters</title>
<style>
  :root {{ --paper: #fbfaf7; --ink: #1b1a17; --dim: #77716a; --line: #e2ddd4; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --paper: #161513; --ink: #ece8e1; --dim: #9b948a; --line: #35322d; }} }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.5 system-ui, -apple-system, sans-serif; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 28px 16px 60px; }}
  h1 {{ font-size: 1.3rem; margin: 0 0 6px; }}
  a, button {{ color: inherit; }}
  .bar {{ display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin: 0 0 18px; }}
  .bar button {{ font: inherit; font-size: 0.9rem; padding: 6px 12px; border: 1px solid var(--line); border-radius: 8px; background: transparent; cursor: pointer; }}
  .note {{ color: var(--dim); font-size: 0.85rem; }}
  anulekha-sheet {{ font-family: '{family}'; }}
  @media print {{ .bar, .note, h1 a {{ display: none !important; }} :root {{ --paper: #fff; --ink: #000; }} }}
</style>
</head>
<body>
<main>
{font}
  <h1>{title}: the letters <a class="note" href="index.html">back</a></h1>
  <div class="bar"><button type="button" onclick="print()">Print…</button>
    <span class="note">Each pen stroke numbered where it starts, a small ring where it turns up or down: ▶ writes it, Next ▶ one part at a time, ✎ trace it yourself.</span></div>
  <anulekha-sheet letters="{letters}" size="9rem"></anulekha-sheet>
</main>
<script src="anulekha/writer.js"></script>
<script src="anulekha/elements.js"></script>
</body>
</html>
"""

README = """{name}: a page that writes this font
{rule}

What is in this folder
  index.html          a page that writes the font: a sample line, every letter (click one to see it
                      written large, its strokes numbered), the controls (Write, speed, hand, pen)
  learn.html          the letters on one page, large, with numbered strokes: to learn, and to print
  {pkg} the font with its pen paths and hands
  anulekha/           the library that writes it
  harfbuzz/           the shaping engine it uses

Putting it on your website
  Upload the whole folder as it is, to any web host that serves plain files (your own site, GitHub
  Pages, Netlify: drag the folder onto it). Then open index.html at its web address.

  Double-clicking index.html will not work: browsers do not let a page opened as a file load the
  font's package (the page says so). To try it on your own computer first, run a small web server in
  this folder, for example with Python:  python3 -m http.server 8000   then open http://localhost:8000/

On a page of your own
  Copy the files beside your page and paste this where the page should write:

{snippet}

  Without the buttons (a banner, a specimen, a teaser): leave out <anulekha-controls> and write by itself:

    <anulekha-text autoplay loop="2500" speed="2" style="font-family: '{family}'">Your text</anulekha-text>

    autoplay   writes it once the font is loaded and the text is on screen
    loop       writes it again and again; the number is the pause between, in milliseconds
    speed      ½ to 8 (1 is the hand's own pace)
  Readers who ask their system for reduced motion see the text still.

  The hand: on <anulekha-font> or <anulekha-controls>, hand="NAME". This kit opens in {hand}.{hands}
  Other settings on <anulekha-controls>: speed="2" (½ to 8), outline="font" | "hand" | "off",
  surface="ruled" | "palm" | "papyrus" | "vellum" | "stone" (what it is written on; the reader can change it).
  On <anulekha-text>: tint (the surface's colour: cream, aged, purple…), ink (on paper: pencil, ballpoint,
  fountain, felt, dip) and ink-color (black, blue, red, gold…, or any CSS colour).
  One letter, large, with numbered strokes:  <anulekha-teach size="12rem">LETTER</anulekha-teach>
  (lines="off": no ruled lines; autoplay: writes it at once). Several:  <anulekha-sheet letters="A B C">

Licences
  The library (anulekha/) is free software under the GNU GPL, version 3 or later (anulekha/LICENSE).
  The font keeps its own licence. If you are unsure what the GPL means for your site, read the GPL FAQ
  (https://www.gnu.org/licenses/gpl-faq.html) or ask the author.
  HarfBuzz (harfbuzz/) is harfbuzzjs, under its own licence (harfbuzz/LICENSE).
"""


def license_text():
    """The GPL text that goes with the library in a kit: the repository's LICENSE (a source checkout),
    else the installed distribution's copy, else None."""
    here = Path(str(LIB)).parent.parent / "LICENSE"
    if here.is_file(): return here.read_text(encoding="utf-8")
    try:
        from importlib.metadata import distribution
        d = distribution("anulekha")
        for n in ("licenses/LICENSE", "LICENSE"):
            t = d.read_text(n)
            if t: return t
    except Exception:
        pass
    return None


def groups(letters):
    """Every letter, grouped by its Unicode script ([(name, letters)], most first; digits and
    punctuation: Common; marks on their own: Combining marks, last)."""
    from fontTools import unicodedata as ud
    by = {}
    for ch in letters:
        sc = ud.script(ch)
        k = "Combining marks" if sc == "Zinh" else "Common" if sc == "Zyyy" else "Other (private use)" if sc == "Zzzz" else ud.script_name(sc)
        by.setdefault(k, []).append(ch)
    return sorted(by.items(), key=lambda kv: (kv[0] in ("Common", "Combining marks", "Other (private use)"), -len(kv[1])))


def build(package_bytes, manifest, hand=None, outline="auto", speed=1, texts=(), title=None):
    """The kit as zip bytes. hand: the name the page opens in (a saved hand of the package, or None:
    its Default)."""
    if not (HARFBUZZ / "index.mjs").is_file():
        raise ValueError("HarfBuzz (the package's vendor/harfbuzzjs) is missing: the kit needs it")
    name, family = manifest.get("name") or "font", manifest.get("family") or manifest.get("name") or "font"
    letters = manifest.get("letters", "")
    text = sample_text(letters, texts, name)
    _, own = main_script(letters, name)
    font = (f'  <anulekha-font name="{html.escape(name)}" package="{html.escape(name)}.anulekha" register="{html.escape(family)}" '
            f'family="{html.escape(family)}" harfbuzz="harfbuzz/index.mjs"></anulekha-font>')
    controls = f'  <anulekha-controls for="anulekha-text"{_attrs(hand=hand, outline=None if outline == "auto" else outline, speed=None if float(speed) == 1 else speed)}></anulekha-controls>'
    def cell(c):
        nm = unicodedata.name(c, "") or f"U+{ord(c):04X}"
        return f'<button type="button" data-ch="{html.escape(c)}" title="{html.escape(nm)}" aria-label="{html.escape(nm.lower())}">{html.escape(c)}</button>'
    every = "\n".join(f'  <h2>{html.escape(k)} · {len(chs)}</h2>\n  <div class="letters">{"".join(cell(c) for c in chs)}</div>' for k, chs in groups(letters))
    page = PAGE.format(title=html.escape(title or family), font=font, controls=controls, family=html.escape(family),
                       text=html.escape(text), letters=every)
    to_learn = [c for c in own if unicodedata.category(c).startswith("L")] or list(own)
    learn = LEARN.format(title=html.escape(title or family), font=font, family=html.escape(family), letters=html.escape(" ".join(to_learn)))
    hands = manifest.get("hands") or []
    readme = README.format(name=name, pkg=f"{name}.anulekha".ljust(19), family=family, rule="=" * (len(name) + 31), snippet="\n".join("    " + l for l in snippet(name, family, hand, outline, speed, text).split("\n")),
                           hand=f'the hand "{hand}"' if hand else "the library's Default (traced)",
                           hands=f" Readers can pick from: {', '.join(hands)}, and the library's Default and Default freehand." if hands else "")
    buf = io.BytesIO()
    root = f"{name}-site/"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(root + "index.html", page)
        z.writestr(root + "learn.html", learn)
        z.writestr(root + "README.txt", readme)
        z.writestr(root + f"{name}.anulekha", package_bytes)
        for f in ("writer.js", "elements.js"):
            z.writestr(root + "anulekha/" + f, LIB.joinpath(f).read_bytes())
        lic = license_text()
        if lic: z.writestr(root + "anulekha/LICENSE", lic)
        for f in HB_FILES:
            if (HARFBUZZ / f).is_file(): z.write(HARFBUZZ / f, root + "harfbuzz/" + f)
    return buf.getvalue()
