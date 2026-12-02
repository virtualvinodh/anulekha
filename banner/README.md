# The start page's banner

An internal project: the source of the editor's start-page banner, "Anulekha" written in Shantell Sans.
Not shipped with the package; `scripts/make_banner.py` turns it into `src/anulekha/app/banner.anulekha`.

- `Banner/fonts/ShantellSans-Light.ttf`: Shantell Sans 1.011 (Arrow Type, from Google Fonts) at its
  default instance (weight 300, the other axes 0), made static with fontTools' instancer, then cut down
  to the 34 glyphs "Anulekha" shapes into (with its contextual alternates). Glyph names and outlines are
  the font's own. Licence: [OFL.txt](OFL.txt) (SIL Open Font License 1.1, no Reserved Font Name).
- `Banner/anulekha.json`: Writing habits (pen lifts readily, 0.08).
- `Banner/fixes/ShantellSans-Light.json`: A and A.alt1 guess #2; A.alt2 and A.alt3 traced by hand through
  a Node at the top of the arch.
- `Banner/build/` is made by Compute (not in git).

To correct a letter:

```
anulekha serve banner --port 8793      # the editor on this folder alone
python3 scripts/make_banner.py         # computes again if needed, then writes the banner
```
