"""anulekha serve [--port N]: the editor as a local app (port 8791); its Python runs in the browser and the projects
are kept in the browser's database.
anulekha serve --native [PROJECTS_DIR]: its Python runs here, the projects in a folder (default ~/anulekha-projects).
anulekha package FONT DUCTUS_JSON -o OUT.anulekha [--hands HANDS_JSON] [--name NAME]
anulekha package --project DIR --font ID -o OUT.anulekha
    a package for pages (anulekha.package): the font, its pen paths and hands in one zip."""
import argparse
import os


def main(argv=None):
    ap = argparse.ArgumentParser(prog="anulekha", description="Anulekha: font ductus")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="the editor: projects, fonts, pen paths, fixes")
    s.add_argument("projects", nargs="?",
                   help="with --native: the folder holding the projects (default ~/anulekha-projects, created if missing)")
    s.add_argument("--port", type=int, default=8791)
    s.add_argument("--native", action="store_true",
                   help="run the Python here instead of in the browser, the projects in a folder (quicker; needs this "
                        "computer's Python packages)")
    k = sub.add_parser("package", help="one font's package for pages: font, pen paths, hands (a zip, .anulekha)")
    k.add_argument("font", nargs="?", help="the font file (with DUCTUS_JSON)")
    k.add_argument("ductus", nargs="?", help="its ductus.json")
    k.add_argument("--hands", help="hands to offer: the editor's Export hands file")
    k.add_argument("--name", help="the package's name (default: the font file's)")
    k.add_argument("--project", help="an editor project folder (instead of FONT DUCTUS_JSON)")
    k.add_argument("--font", dest="font_id", help="with --project: the font's id in it")
    k.add_argument("-o", "--out", required=True, help="the .anulekha file to write")
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        from .server import serve
        if a.projects and not a.native:
            ap.error("a projects folder is for --native: without it the projects are kept in the browser")
        serve(a.projects, a.port, native=a.native)
    elif a.cmd == "package":
        import json
        from . import package
        if a.project:
            if not a.font_id:
                ap.error("--project needs --font ID")
            m = package.from_project(a.project, a.font_id, a.out)
        else:
            if not (a.font and a.ductus):
                ap.error("give FONT DUCTUS_JSON, or --project DIR --font ID")
            with open(a.ductus, encoding="utf-8") as f:
                ductus = json.load(f)
            hands = []
            if a.hands:
                with open(a.hands, encoding="utf-8") as f:
                    hands = json.load(f)
            m = package.build(a.font, ductus, a.out, hands=hands, name=a.name)
        print(f"{a.out}: {m['glyphs']} glyphs, {m['units']} units, {len(m['hands'])} hands, {os.path.getsize(a.out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
