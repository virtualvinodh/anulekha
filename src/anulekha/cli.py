"""anulekha serve [PROJECTS_DIR] [--port N]: the editor as a local app (default projects
folder: ~/anulekha-projects, port 8791)."""
import argparse
import os


def main(argv=None):
    ap = argparse.ArgumentParser(prog="anulekha", description="Anulekha: font ductus")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="the editor: projects, fonts, pen paths, fixes")
    s.add_argument("projects", nargs="?", default=os.path.expanduser("~/anulekha-projects"),
                   help="folder holding the projects (created if missing)")
    s.add_argument("--port", type=int, default=8791)
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        from .server import serve
        serve(a.projects, a.port)


if __name__ == "__main__":
    main()
